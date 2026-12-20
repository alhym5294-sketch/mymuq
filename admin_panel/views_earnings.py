"""لوحة إدارة أرباح المدربين: نسب العمولة، طلبات السحب، وتسجيل الأرباح المدفوعة"""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from dalal_project.inputs import clean_choice, clean_money
from users.models import Subscription, TrainerEarning
from users.models_earnings import EarningWithdrawal, TrainerCommission


def is_superuser(user):
    """التحقق من أن المستخدم سوبر أدمن"""
    return user.is_superuser


def _totals(queryset):
    return queryset.aggregate(total=Sum('amount'))['total'] or 0


@login_required
@user_passes_test(is_superuser)
def commission_rates(request):
    """نسب عمولة الاشتراك لكل نوع — بدون نسبة مفعّلة لا تتولد أي أرباح"""
    if request.method == 'POST':
        subscription_type, error = clean_choice(
            request.POST.get('subscription_type'), Subscription.PLAN_CHOICES, 'نوع الاشتراك')
        rate, rate_error = clean_money(
            request.POST.get('commission_rate'), 'نسبة العمولة',
            minimum=Decimal('0.01'), maximum=Decimal('100'))
        is_active = request.POST.get('is_active', 'on') == 'on'
        error = error or rate_error

        if error:
            messages.error(request, error)
        else:
            existing = TrainerCommission.objects.filter(
                subscription_type=subscription_type).first()
            if existing:
                existing.commission_rate = rate
                existing.is_active = is_active
                existing.save()
                messages.success(request,
                                 f'تم تحديث نسبة {existing.get_subscription_type_display()} إلى {rate}%')
            else:
                TrainerCommission.objects.create(
                    subscription_type=subscription_type, commission_rate=rate, is_active=is_active)
                messages.success(request, f'تمت إضافة نسبة {rate}% لـ {subscription_type}')
        return redirect('admin_panel:earnings_commission_rates')

    rates = TrainerCommission.objects.all().order_by('subscription_type')
    context = {
        'rates': rates,
        'plan_choices': Subscription.PLAN_CHOICES,
        'missing_plans': [(value, label) for value, label in Subscription.PLAN_CHOICES
                          if not rates.filter(subscription_type=value, is_active=True).exists()],
    }
    return render(request, 'admin_panel/earnings_commission_rates.html', context)


@login_required
@user_passes_test(is_superuser)
def withdrawal_requests(request):
    """طلبات سحب الأرباح: موافقة / رفض / إتمام الدفع"""
    status_filter = request.GET.get('status', '')
    withdrawals = EarningWithdrawal.objects.select_related('trainer', 'processed_by')
    if status_filter in dict(EarningWithdrawal.STATUS_CHOICES):
        withdrawals = withdrawals.filter(status=status_filter)

    context = {
        'withdrawals': withdrawals.order_by('-created_at'),
        'statuses': EarningWithdrawal.STATUS_CHOICES,
        'status_filter': status_filter,
        'pending_total': _totals(
            EarningWithdrawal.objects.filter(status='pending')),
        'pending_count': EarningWithdrawal.objects.filter(status='pending').count(),
    }
    return render(request, 'admin_panel/earnings_withdrawals.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def review_withdrawal(request, withdrawal_id):
    """تنفيذ إجراء على طلب سحب واحد"""
    withdrawal = get_object_or_404(EarningWithdrawal, id=withdrawal_id)
    action = request.POST.get('action', '')
    note = request.POST.get('note', '').strip()
    back = redirect('admin_panel:earnings_withdrawals')

    if action == 'approve':
        if withdrawal.status != 'pending':
            messages.error(request, 'الموافقة تكون على الطلبات المعلّقة فقط')
        else:
            withdrawal.status = 'approved'
            withdrawal.processed_by = request.user
            withdrawal.processed_at = timezone.now()
            withdrawal.notes = note or withdrawal.notes
            withdrawal.save()
            messages.success(request, f'تمت الموافقة على سحب {withdrawal.trainer.username}')
    elif action == 'reject':
        if withdrawal.status != 'pending':
            messages.error(request, 'الرفض يكون على الطلبات المعلّقة فقط')
        elif not note:
            messages.error(request, 'سبب الرفض مطلوب')
        else:
            withdrawal.status = 'rejected'
            withdrawal.rejection_reason = note
            withdrawal.processed_by = request.user
            withdrawal.processed_at = timezone.now()
            withdrawal.save()
            messages.success(request, f'تم رفض طلب سحب {withdrawal.trainer.username}')
    elif action == 'complete':
        if withdrawal.status != 'approved':
            messages.error(request, 'الإتمام يكون بعد الموافقة على الطلب')
        else:
            withdrawal.status = 'completed'
            withdrawal.processed_by = request.user
            withdrawal.processed_at = timezone.now()
            withdrawal.save()
            messages.success(request, f'تم تسليم {withdrawal.amount} د.ع إلى {withdrawal.trainer.username}')
    else:
        messages.error(request, 'إجراء غير معروف')
    return back


@login_required
@user_passes_test(is_superuser)
def earnings_records(request):
    """سجل أرباح المدربين مع إمكانية تعليم ربح كمدفوع"""
    trainer_id = request.GET.get('trainer', '')
    paid_filter = request.GET.get('paid', '')
    earnings = TrainerEarning.objects.select_related('trainer', 'subscription', 'payment')
    trainers = (TrainerEarning.objects.exclude(trainer__isnull=True)
                .values_list('trainer_id', 'trainer__username')
                .distinct().order_by('trainer__username'))

    if trainer_id.isdigit():
        earnings = earnings.filter(trainer_id=int(trainer_id))
    if paid_filter == 'paid':
        earnings = earnings.filter(is_paid=True)
    elif paid_filter == 'pending':
        earnings = earnings.filter(is_paid=False)

    context = {
        'earnings': earnings.order_by('-created_at')[:200],
        'trainers': trainers,
        'selected_trainer': trainer_id,
        'paid_filter': paid_filter,
        'total_all': _totals(TrainerEarning.objects.all()),
        'total_unpaid': _totals(TrainerEarning.objects.filter(is_paid=False)),
    }
    return render(request, 'admin_panel/earnings_records.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def toggle_earning_paid(request, earning_id):
    """تعليم ربح كمدفوع أو إرجاعه غير مدفوع — يغيّر المتاح للسحب"""
    earning = get_object_or_404(TrainerEarning, id=earning_id)
    earning.is_paid = not earning.is_paid
    earning.paid_at = timezone.now() if earning.is_paid else None
    earning.save(update_fields=['is_paid', 'paid_at'])
    messages.success(request, (
        f'تم تعليم ربح {earning.amount} د.ع كمدفوع' if earning.is_paid
        else f'تم إرجاع ربح {earning.amount} د.ع إلى غير مدفوع'))
    return redirect('admin_panel:earnings_records')
