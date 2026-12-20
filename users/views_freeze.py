from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from .models import SubscriptionFreeze, SubscriptionExtension, DigitalMembershipCard
from .models import Subscription
from accounts.models import User
from dalal_project.inputs import clean_date, clean_int, first_error


@login_required
def request_freeze(request, subscription_id):
    """طلب تجميد الاشتراك"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    subscription = get_object_or_404(Subscription, id=subscription_id, trainee=request.user)
    
    if request.method == 'POST':
        days, days_error = clean_int(request.POST.get('days'), 'عدد الأيام', minimum=1, maximum=30)
        reason = request.POST.get('reason', '')
        reason_details = request.POST.get('reason_details', '')
        start, start_error = clean_date(request.POST.get('start_date'), 'تاريخ البدء')

        error = first_error(days_error, start_error)
        if error:
            messages.error(request, error)
        else:
            SubscriptionFreeze.objects.create(
                subscription=subscription,
                trainee=request.user,
                days=days,
                reason=' | '.join([part for part in (reason, reason_details) if part]),
                start_date=start,
                end_date=start + timedelta(days=days)
            )
            messages.success(request, f'تم تقديم طلب التجميد لـ {days} أيام. سيتم مراجعته من قبل المدرب.')
            return redirect('users:subscriptions')
    
    remaining = (subscription.end_date - timezone.now().date()).days if subscription.end_date else 30
    context = {
        'subscription': subscription,
        'max_days': max(1, min(30, remaining))
    }
    return render(request, 'users/request_freeze.html', context)


def _linked_trainee_ids(trainer):
    """معرّفات المتدربين المرتبطين بالمدرب"""
    return trainer.linked_trainees.values_list('trainee_id', flat=True)


@login_required
def manage_freeze_requests(request):
    """إدارة طلبات التجميد (للمدرب)"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    freeze_requests = SubscriptionFreeze.objects.filter(
        trainee__id__in=_linked_trainee_ids(request.user)
    ).select_related('trainee', 'subscription').order_by('-created_at')
    
    pending_count = freeze_requests.filter(status='pending').count()
    approved_count = freeze_requests.filter(status='approved').count()
    
    context = {
        'freeze_requests': freeze_requests,
        'pending_count': pending_count,
        'approved_count': approved_count,
    }
    return render(request, 'users/manage_freeze_requests.html', context)


@login_required
def approve_freeze(request, freeze_id):
    """قبول طلب التجميد"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    freeze = get_object_or_404(SubscriptionFreeze, id=freeze_id)
    
    # التحقق من أن المتدرب مرتبط بالمدرب
    if not request.user.linked_trainees.filter(trainee_id=freeze.trainee_id).exists():
        messages.error(request, 'غير مصرح لك بإدارة هذا الطلب')
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        freeze.status = 'approved'
        freeze.save()
        messages.success(request, f'تم قبول طلب التجميد لـ {freeze.trainee.full_name}')
        return redirect('users:manage_freeze_requests')
    
    context = {'freeze': freeze}
    return render(request, 'users/approve_freeze.html', context)


@login_required
def reject_freeze(request, freeze_id):
    """رفض طلب التجميد"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    freeze = get_object_or_404(SubscriptionFreeze, id=freeze_id)
    
    if not request.user.linked_trainees.filter(trainee_id=freeze.trainee_id).exists():
        messages.error(request, 'غير مصرح لك بإدارة هذا الطلب')
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        reason = request.POST.get('rejection_reason', '')
        freeze.status = 'rejected'
        if reason:
            freeze.reason = f'{freeze.reason or ""}\nسبب الرفض: {reason}'.strip()
        freeze.save()
        messages.success(request, f'تم رفض طلب التجميد لـ {freeze.trainee.full_name}')
        return redirect('users:manage_freeze_requests')
    
    context = {'freeze': freeze}
    return render(request, 'users/reject_freeze.html', context)


@login_required
def extend_subscription(request, subscription_id):
    """تمديد اشتراك"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    subscription = get_object_or_404(Subscription, id=subscription_id)
    
    # التحقق من أن المتدرب مرتبط بالمدرب
    if not request.user.linked_trainees.filter(trainee_id=subscription.trainee_id).exists():
        messages.error(request, 'غير مصرح لك بتمديد هذا الاشتراك')
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        try:
            days = int(request.POST.get('days', 0) or 0)
        except ValueError:
            days = 0
        reason = request.POST.get('reason', '')
        reason_details = request.POST.get('reason_details', '')
        
        if days < 1:
            messages.error(request, 'عدد الأيام يجب أن يكون أكبر من 0')
            return redirect('users:extend_subscription', subscription_id=subscription_id)
        
        try:
            with transaction.atomic():
                previous_end = subscription.end_date or timezone.now().date()
                new_end = previous_end + timezone.timedelta(days=days)
                
                # إنشاء سجل التمديد
                SubscriptionExtension.objects.create(
                    subscription=subscription,
                    trainee=subscription.trainee,
                    days=days,
                    reason=' | '.join([part for part in (reason, reason_details) if part]),
                    created_by=request.user
                )
                
                # تحديث الاشتراك
                subscription.end_date = new_end
                subscription.save()
                
                messages.success(request, f'تم تمديد الاشتراك لـ {days} أيام بنجاح')
                return redirect('users:subscription_details', subscription_id=subscription_id)
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    context = {'subscription': subscription}
    return render(request, 'users/extend_subscription.html', context)


@login_required
def my_digital_card(request):
    """عرض البطاقة الرقمية"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    card, created = DigitalMembershipCard.objects.get_or_create(
        trainee=request.user,
        defaults={'expiry_date': timezone.now().date() + timezone.timedelta(days=365)}
    )
    
    if created or not card.card_number:
        card.generate_card_number()
        card.save()
    
    if created or not card.qr_code:
        try:
            card.generate_qr()
            card.save()
        except:
            pass
    
    context = {'card': card}
    return render(request, 'users/my_digital_card.html', context)


@login_required
def scan_card(request):
    """مسح البطاقة (للمدرب)"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        card_number = request.POST.get('card_number')
        
        try:
            card = DigitalMembershipCard.objects.get(card_number=card_number, is_active=True)
            
            # التحقق من صلاحية الاشتراك
            active_subscription = Subscription.objects.filter(
                trainee=card.trainee,
                is_active=True,
                end_date__gte=timezone.now().date()
            ).exists()
            
            if not active_subscription:
                return JsonResponse({
                    'success': False,
                    'message': 'الاشتراك غير نشط أو منتهي'
                })
            
            # تسجيل الاستخدام
            card.mark_usage()
            
            return JsonResponse({
                'success': True,
                'trainee': {
                    'name': card.trainee.full_name or card.trainee.username,
                    'photo': card.trainee.profile_photo.url if hasattr(card.trainee, 'profile_photo') and card.trainee.profile_photo else None
                },
                'card_number': card.card_number,
                'usage_count': card.usage_count
            })
        except DigitalMembershipCard.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'البطاقة غير موجودة أو غير نشطة'
            })
    
    return render(request, 'users/scan_card.html')
