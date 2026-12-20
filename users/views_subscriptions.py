from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from datetime import timedelta
from decimal import Decimal
from .models import Subscription, Payment, Notification
from .utils import linked_trainee_ids
from accounts.models import User
from dalal_project.inputs import clean_choice, clean_date, clean_int, clean_money, first_error


@login_required
def subscription_management(request):
    """لوحة إدارة الاشتراكات"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # الحصول على جميع الاشتراكات - خاصة متدربي هذا المدرب فقط
    subscriptions = Subscription.objects.filter(
        trainee_id__in=linked_trainee_ids(request.user)
    ).select_related('trainee').order_by('-created_at')
    
    # إحصائيات الاشتراكات باستعلام واحد
    stats = subscriptions.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(is_active=True, is_paid=True)),
        expired=Count('id', filter=Q(is_active=False)),
        unpaid=Count('id', filter=Q(is_paid=False)),
    )
    
    # الاشتراكات التي ستنتهي قريباً (خلال 7 أيام) —فلترة في قاعدة البيانات بدل الحلقة
    today = timezone.now().date()
    soon_to_expire = subscriptions.filter(
        is_active=True,
        end_date__isnull=False,
        end_date__gt=today,
        end_date__lte=today + timedelta(days=7),
    )
    
    context = {
        'subscriptions': subscriptions,
        'total_subscriptions': stats['total'],
        'active_subscriptions': stats['active'],
        'expired_subscriptions': stats['expired'],
        'unpaid_subscriptions': stats['unpaid'],
        'soon_to_expire': soon_to_expire,
    }
    
    return render(request, 'users/subscription_management.html', context)


@login_required
def create_subscription(request):
    """إنشاء اشتراك جديد"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        trainee_id, trainee_error = clean_int(request.POST.get('trainee'), 'المتدرب')
        plan_type, plan_error = clean_choice(request.POST.get('plan_type'), Subscription.PLAN_CHOICES, 'نوع الباقة')
        start_date, start_error = clean_date(request.POST.get('start_date'), 'تاريخ البدء')
        end_date, end_error = clean_date(request.POST.get('end_date'), 'تاريخ الانتهاء', allow_empty=True)

        error = first_error(
            trainee_error,
            plan_error,
            start_error,
            end_error,
        )
        if error is None and end_date is None:
            # تاريخ الانتهاء محسوب تلقائياً من مدة الباقة
            end_date = start_date + timedelta(days=Subscription.PLAN_DAYS.get(plan_type, 30))
        if error is None and end_date <= start_date:
            error = 'تاريخ الانتهاء يجب أن يكون بعد تاريخ البدء'

        if error:
            messages.error(request, error)
        else:
            try:
                with transaction.atomic():
                    trainee = get_object_or_404(User, id=trainee_id, account_type='trainee')
                    if trainee.id not in linked_trainee_ids(request.user):
                        messages.error(request, 'هذا المتدرب غير مرتبط بك')
                        return redirect('users:create_subscription')

                    # إنشاء اشتراك جديد
                    subscription = Subscription.objects.create(
                        trainee=trainee,
                        plan_type=plan_type,
                        start_date=start_date,
                        end_date=end_date,
                    )

                    # إرسال إشعار للمتدرب
                    Notification.objects.create(
                        trainee=trainee,
                        title='اشتراك جديد',
                        message=f'تم إنشاء اشتراك جديد: {subscription.get_plan_type_display()} '
                                f'حتى {subscription.end_date}',
                        notification_type='system'
                    )

                    messages.success(request, 'تم إنشاء الاشتراك بنجاح')
                    return redirect('users:subscription_management')

            except Exception as e:
                messages.error(request, f'حدث خطأ: {str(e)}')

    # الحصول على قائمة المتدربين المرتبطين بهذا المدرب فقط
    trainees = User.objects.filter(account_type='trainee', is_active=True,
                                   id__in=linked_trainee_ids(request.user))
    requested_trainee = request.POST.get('trainee') or request.GET.get('trainee') or ''

    context = {
        'trainees': trainees,
        'plan_choices': Subscription.PLAN_CHOICES,
        'selected_trainee_id': requested_trainee,
        'selected_plan_type': request.POST.get('plan_type', ''),
        'start_date': request.POST.get('start_date', timezone.now().date().isoformat()),
        'end_date': request.POST.get('end_date', ''),
    }

    return render(request, 'users/create_subscription.html', context)


@login_required
def renew_subscription(request, subscription_id):
    """تجديد الاشتراك"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    subscription = get_object_or_404(Subscription, id=subscription_id,
                                   trainee_id__in=linked_trainee_ids(request.user))
    
    if request.method == 'POST':
        plan_type, plan_error = clean_choice(request.POST.get('plan_type'), Subscription.PLAN_CHOICES, 'نوع الباقة')
        start_date, start_error = clean_date(request.POST.get('start_date'), 'تاريخ البدء')
        duration_months, duration_error = clean_int(
            request.POST.get('duration_months') or 1, 'مدة التجديد بالأشهر', minimum=1, maximum=60)

        error = first_error(plan_error, start_error, duration_error)
        if error:
            messages.error(request, error)
        else:
            try:
                with transaction.atomic():
                    end_date = start_date + timedelta(days=30 * duration_months)

                    # إنشاء اشتراك جديد
                    new_subscription = Subscription.objects.create(
                        trainee=subscription.trainee,
                        plan_type=plan_type,
                        start_date=start_date,
                        end_date=end_date,
                    )

                    # إلغاء الاشتراك القديم
                    subscription.is_active = False
                    subscription.save(update_fields=['is_active'])

                    # إرسال إشعار للمتدرب
                    Notification.objects.create(
                        trainee=subscription.trainee,
                        title='تجديد الاشتراك',
                        message=f'تم تجديد اشتراكك: {new_subscription.get_plan_type_display()}',
                        notification_type='system'
                    )

                    messages.success(request, 'تم تجديد الاشتراك بنجاح')
                    return redirect('users:subscription_management')

            except Exception as e:
                messages.error(request, f'حدث خطأ: {str(e)}')
    
    context = {
        'subscription': subscription,
        'plan_choices': Subscription.PLAN_CHOICES,
    }
    
    return render(request, 'users/renew_subscription.html', context)


@login_required
def cancel_subscription(request, subscription_id):
    """إلغاء الاشتراك"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    subscription = get_object_or_404(Subscription, id=subscription_id,
                                   trainee_id__in=linked_trainee_ids(request.user))
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                subscription.is_active = False
                subscription.save(update_fields=['is_active'])
                
                # إرسال إشعار للمتدرب
                Notification.objects.create(
                    trainee=subscription.trainee,
                    title='إلغاء الاشتراك',
                    message='تم إلغاء اشتراكك. يرجى التواصل مع الإدارة.',
                    notification_type='system'
                )
                
                messages.success(request, 'تم إلغاء الاشتراك بنجاح')
                return redirect('users:subscription_management')
                
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    context = {
        'subscription': subscription,
    }
    
    return render(request, 'users/cancel_subscription.html', context)


@login_required
def add_payment(request, subscription_id):
    """إضافة دفعة للاشتراك - للمدرب يستلم الدفعة، للمتدرب يقوم بالدفع"""
    try:
        subscription = get_object_or_404(Subscription, id=subscription_id)
        
        # Check if user is authorized
        if request.user.account_type == 'trainer':
            # المدرب يمكنه إضافة دفعة (استلام) لاشتراكات متدربيه فقط
            if not request.user.can_manage_subscriptions:
                return JsonResponse({'error': 'غير مصرح لك'}, status=403)
            if subscription.trainee_id not in linked_trainee_ids(request.user):
                return JsonResponse({'error': 'غير مصرح لك'}, status=403)
        elif request.user.account_type == 'trainee':
            # المتدرب يمكنه الدفع لاشتراكاته فقط
            if subscription.trainee != request.user:
                return JsonResponse({'error': 'غير مصرح لك'}, status=403)
        else:
            return JsonResponse({'error': 'غير مصرح لك'}, status=403)
        
        if request.method == 'POST':
            notes = request.POST.get('notes', '')
            amount, amount_error = clean_money(request.POST.get('amount'), 'المبلغ', minimum=Decimal('0.01'))
            payment_method, method_error = clean_choice(
                request.POST.get('payment_method'), Payment.PAYMENT_METHODS, 'طريقة الدفع')

            error = first_error(amount_error, method_error)
            if error:
                return JsonResponse({'error': error}, status=400)

            remaining = subscription.get_remaining_amount()
            if amount > remaining:
                return JsonResponse({
                    'error': f'المبلغ أكبر من المتبقي على الاشتراك ({remaining} د.ع)'
                }, status=400)
            
            with transaction.atomic():
                # إنشاء دفعة جديدة (إشعار المتدرب يُرسل تلقائياً من signal الدفعة)
                Payment.objects.create(
                    trainee=subscription.trainee,
                    subscription=subscription,
                    amount=amount,
                    payment_method=payment_method,
                    notes=notes,
                    received_by=request.user
                )
            
            # تحديث حالة الاشتراك
            subscription.refresh_from_db()
            subscription.update_payment_status()
            
            return JsonResponse({
                'success': True,
                'message': 'تم إضافة الدفعة بنجاح',
                'paid_amount': float(subscription.paid_amount),
                'total_amount': float(subscription.price),
                'remaining_amount': float(subscription.get_remaining_amount()),
                'is_paid': subscription.is_paid
            })
        
        # For GET requests, show payment form
        return render(request, 'users/add_payment.html', {
            'subscription': subscription,
            'remaining_amount': subscription.get_remaining_amount()
        })
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def subscription_details(request, subscription_id):
    """تفاصيل الاشتراك"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    subscription = get_object_or_404(Subscription, id=subscription_id,
                                   trainee_id__in=linked_trainee_ids(request.user))
    
    # الحصول على المدفوعات
    payments = Payment.objects.filter(
        subscription=subscription
    ).order_by('-payment_date')
    
    context = {
        'subscription': subscription,
        'payments': payments,
        'total_paid': payments.aggregate(Sum('amount'))['amount__sum'] or 0,
    }
    
    return render(request, 'users/subscription_details.html', context)


@login_required
def expiring_subscriptions(request):
    """الاشتراكات التي ستنتهي قريباً"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # الحصول على الاشتراكات التي ستنتهي خلال 30 يوماً
    thirty_days_from_now = timezone.now().date() + timedelta(days=30)
    
    expiring_soon = Subscription.objects.filter(
        is_active=True,
        end_date__lte=thirty_days_from_now,
        end_date__gte=timezone.now().date(),
        trainee_id__in=linked_trainee_ids(request.user)
    ).select_related('trainee').order_by('end_date')
    
    # تصنيف حسب عدد الأيام المتبقية
    critical = []  # 3 أيام أو أقل
    warning = []   # 7 أيام أو أقل
    soon = []      # 30 يوماً أو أقل
    
    for subscription in expiring_soon:
        days_remaining = subscription.get_days_remaining()
        if days_remaining <= 3:
            critical.append(subscription)
        elif days_remaining <= 7:
            warning.append(subscription)
        else:
            soon.append(subscription)
    
    context = {
        'critical': critical,
        'warning': warning,
        'soon': soon,
        'total_expiring': len(expiring_soon),
    }
    
    return render(request, 'users/expiring_subscriptions.html', context)


@login_required
@require_POST
def send_renewal_reminder(request, subscription_id):
    """إرسال تذكير بالتجديد"""
    if not (request.user.account_type == 'trainer' and request.user.can_manage_subscriptions):
        return JsonResponse({'error': 'غير مصرح لك'}, status=403)
    
    subscription = get_object_or_404(Subscription, id=subscription_id,
                                     trainee_id__in=linked_trainee_ids(request.user))
    try:
        # إنشاء إشعار تذكير
        days_remaining = subscription.get_days_remaining()

        if days_remaining > 0:
            message = (f'سينتهي اشتراكك خلال {days_remaining} أيام. '
                       f'يرجى تجديد الاشتراك لتجنب انقطاع الخدمة.')
        else:
            message = 'انتهى اشتراكك. يرجى تجديد الاشتراك لتجنب انقطاع الخدمة.'

        Notification.objects.create(
            trainee=subscription.trainee,
            title='تذكير بتجديد الاشتراك',
            message=message,
            notification_type='subscription_expiring'
        )
        
        return JsonResponse({
            'success': True,
            'message': 'تم إرسال التذكير بنجاح'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
