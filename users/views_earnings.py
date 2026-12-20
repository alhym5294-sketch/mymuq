from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Sum
from decimal import Decimal
from .models import Subscription, TrainerEarning
from .models_earnings import EarningWithdrawal, TrainerCommission
from .earnings_service import available_for_withdrawal
from .utils import format_money
from dalal_project.inputs import clean_money


def _trainer_earnings(trainer):
    return TrainerEarning.objects.filter(trainer=trainer)


def _sum(queryset):
    return queryset.aggregate(total=Sum('amount'))['total'] or 0


def _month_index(dt):
    """ترتيب الشهر مطلقاً لسهولة العدّاد إلى الأشهر السابقة"""
    return dt.year * 12 + dt.month - 1


@login_required
def trainer_earnings_dashboard(request):
    """لوحة تحكم الأرباح للمدرب"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')

    now = timezone.now()
    earnings = _trainer_earnings(request.user)

    monthly_summaries = []
    chart_paid = []
    chart_pending = []
    for i in range(6):
        index = _month_index(now) - i
        year, month = divmod(index, 12)
        month_earnings = earnings.filter(created_at__year=year, created_at__month=month + 1)
        monthly_summaries.append({
            'month': f'{year}-{month + 1:02d}',
            'earnings': _sum(month_earnings),
            'subscriptions': month_earnings.filter(earning_type='subscription').count(),
        })
        chart_paid.append(float(_sum(month_earnings.filter(is_paid=True))))
        chart_pending.append(float(_sum(month_earnings.filter(is_paid=False))))

    import json
    chart_data = {
        'labels': [s['month'] for s in reversed(monthly_summaries)],
        'paid': list(reversed(chart_paid)),
        'pending': list(reversed(chart_pending)),
    }

    context = {
        'total_earnings': _sum(earnings),
        'this_month_earnings': _sum(earnings.filter(
            created_at__year=now.year, created_at__month=now.month
        )),
        'pending_commissions': _sum(earnings.filter(is_paid=False)),
        'monthly_summaries': monthly_summaries,
        'earnings_chart_json': json.dumps(chart_data),
        'recent_earnings': earnings.select_related('subscription__trainee').order_by('-created_at')[:10],
    }

    return render(request, 'users/trainer_earnings_dashboard.html', context)


@login_required
def trainer_earnings_details(request):
    """تفاصيل الأرباح للمدرب"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')

    status_filter = request.GET.get('status', 'all')
    earnings = _trainer_earnings(request.user).select_related('subscription__trainee')

    if status_filter == 'paid':
        earnings = earnings.filter(is_paid=True)
    elif status_filter == 'pending':
        earnings = earnings.filter(is_paid=False)

    month_filter = request.GET.get('month')
    year_filter = request.GET.get('year')
    if month_filter:
        earnings = earnings.filter(created_at__month=month_filter)
    if year_filter:
        earnings = earnings.filter(created_at__year=year_filter)

    context = {
        'earnings': earnings.order_by('-created_at'),
        'filtered_total': _sum(earnings),
        'status_filter': status_filter,
        'month_filter': month_filter,
        'year_filter': year_filter,
    }

    return render(request, 'users/trainer_earnings_details.html', context)


@login_required
def trainer_withdrawals(request):
    """طلبات سحب الأرباح"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')

    withdrawals = EarningWithdrawal.objects.filter(trainer=request.user).order_by('-created_at')

    context = {
        'withdrawals': withdrawals,
        'withdrawn_amount': _sum(withdrawals.filter(status__in=['approved', 'completed'])),
        'available_for_withdrawal': available_for_withdrawal(request.user),
    }

    return render(request, 'users/trainer_withdrawals.html', context)


@login_required
@require_POST
def create_withdrawal_request(request):
    """إنشاء طلب سحب أرباح — نموذج عادي أو طلب XHR"""
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    def fail(message, status):
        if is_ajax:
            return JsonResponse({'error': message}, status=status)
        messages.error(request, message)
        return redirect('users:trainer_withdrawals')

    if request.user.account_type != 'trainer':
        return fail('غير مصرح لك', 403)

    bank_account = (request.POST.get('bank_account') or '').strip()
    amount, error = clean_money(request.POST.get('amount'), 'المبلغ', minimum=Decimal('0.01'))
    if error:
        return fail(error, 400)
    if not bank_account:
        return fail('يرجى إدخال الحساب البنكي', 400)

    available = available_for_withdrawal(request.user)
    if amount > available:
        return fail(f'المبلغ المطلوب يتجاوز الأرباح المتاحة ({format_money(available)} د.ع)', 400)

    withdrawal = EarningWithdrawal.objects.create(
        trainer=request.user,
        amount=amount,
        bank_account=bank_account,
        notes='طلب سحب من لوحة تحكم المدرب'
    )

    if is_ajax:
        return JsonResponse({
            'success': True,
            'message': 'تم إرسال طلب السحب بنجاح',
            'withdrawal_id': withdrawal.id,
        })
    messages.success(request, f'تم إرسال طلب السحب #{withdrawal.id} بمبلغ {format_money(amount)} د.ع')
    return redirect('users:trainer_withdrawals')


@login_required
def trainer_commission_report(request):
    """تقرير عمولات المدرب"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')

    commissions = _trainer_earnings(request.user).filter(
        earning_type='subscription',
        subscription__isnull=False,
    ).select_related('subscription')

    commission_by_type = {}
    for plan_type, plan_name in Subscription.PLAN_CHOICES:
        total = _sum(commissions.filter(subscription__plan_type=plan_type))
        if total:
            commission_by_type[plan_name] = total

    context = {
        'commissions': commissions.order_by('-created_at'),
        'total_commissions': _sum(commissions),
        'paid_commissions': _sum(commissions.filter(is_paid=True)),
        'pending_commissions': _sum(commissions.filter(is_paid=False)),
        'commission_by_type': commission_by_type,
    }

    return render(request, 'users/trainer_commission_report.html', context)


@login_required
def subscription_commission_details(request):
    """تفاصيل عمولات الاشتراكات"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')

    earnings = _trainer_earnings(request.user).filter(
        earning_type='subscription',
        subscription__isnull=False,
    ).select_related('subscription')

    rates = {
        rate.subscription_type: rate.commission_rate
        for rate in TrainerCommission.objects.filter(is_active=True)
    }

    subscription_stats = []
    for plan_type, plan_name in Subscription.PLAN_CHOICES:
        type_earnings = earnings.filter(subscription__plan_type=plan_type)
        count = type_earnings.values('subscription').distinct().count()
        if not count:
            continue
        subscription_stats.append({
            'plan_type': plan_name,
            'count': count,
            'total': Subscription.objects.filter(
                trainer_earnings__in=type_earnings
            ).distinct().aggregate(total=Sum('price'))['total'] or 0,
            'commission': _sum(type_earnings),
            'commission_rate': rates.get(plan_type, 0),
        })

    context = {
        'earnings': earnings.order_by('-created_at'),
        'subscription_stats': subscription_stats,
        'total_commissions': _sum(earnings),
    }

    return render(request, 'users/subscription_commission_details.html', context)


@login_required
def earnings_chart_data(request):
    """بيانات الأرباح للرسم البياني"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'error': 'غير مصرح لك'}, status=403)

    now = timezone.now()
    earnings = _trainer_earnings(request.user)
    chart_data = []

    for i in range(12):
        index = _month_index(now) - i
        year, month = divmod(index, 12)
        month_earnings = earnings.filter(created_at__year=year, created_at__month=month + 1)
        chart_data.append({
            'month': month + 1,
            'year': year,
            'total': float(_sum(month_earnings)),
            'paid': float(_sum(month_earnings.filter(is_paid=True))),
            'pending': float(_sum(month_earnings.filter(is_paid=False))),
        })

    return JsonResponse({'success': True, 'data': chart_data})
