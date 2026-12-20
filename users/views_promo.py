from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
from .models import PromoCode, PromoCodeUsage
from .models import Subscription
from .validators import validate_promo_code as check_promo_code_format
from dalal_project.inputs import clean_int, clean_datetime, clean_money, first_error


@login_required
def promo_codes_list(request):
    """قائمة أكواد الخصم"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول')
        return redirect('users:dashboard')
    
    promos = PromoCode.objects.filter(created_by=request.user).order_by('-created_at')
    
    context = {
        'promos': promos,
        'active_count': promos.filter(is_active=True).count(),
    }
    return render(request, 'users/promo_codes_list.html', context)


@login_required
def create_promo_code(request):
    """إنشاء كود خصم جديد"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول')
        return redirect('users:dashboard')

    if request.method == 'POST':
        code = (request.POST.get('code') or '').strip().upper()
        description = (request.POST.get('description') or '').strip()
        percent, percent_error = clean_int(request.POST.get('discount_value'), 'نسبة الخصم', minimum=1, maximum=99)
        # النموذج يرسل 0 افتراضياً ويعني "بلا حد" — نفس السلوك القديم.
        max_uses, max_uses_error = clean_int(request.POST.get('max_uses'), 'عدد الاستخدامات', allow_empty=True, minimum=0)
        if max_uses == 0:
            max_uses = None
        valid_from, start_error = clean_datetime(request.POST.get('start_date'), 'تاريخ البداية')
        valid_until, end_error = clean_datetime(request.POST.get('end_date'), 'تاريخ النهاية', as_end_of_day=True)

        error = first_error(
            'كود الخصم مطلوب' if not code else None,
            percent_error,
            max_uses_error,
            start_error,
            end_error,
            'تاريخ النهاية يجب أن يكون بعد تاريخ البداية' if (
                valid_from and valid_until and valid_until <= valid_from) else None,
        )
        if error is None:
            try:
                check_promo_code_format(code)
            except ValidationError as e:
                error = e.messages[0]

        if error:
            messages.error(request, error)
            return render(request, 'users/create_promo_code.html')

        if PromoCode.objects.filter(code__iexact=code).exists():
            messages.error(request, 'هذا الكود مستخدم مسبقاً')
            return render(request, 'users/create_promo_code.html')

        PromoCode.objects.create(
            code=code,
            description=description,
            discount_percent=percent,
            valid_from=valid_from,
            valid_until=valid_until,
            max_uses=max_uses,
            created_by=request.user
        )
        messages.success(request, 'تم إنشاء كود الخصم بنجاح')
        return redirect('users:promo_codes_list')

    return render(request, 'users/create_promo_code.html')


@login_required
def validate_promo_code(request):
    """التحقق من كود خصم (AJAX)"""
    if request.method == 'POST':
        code = (request.POST.get('code') or '').strip().upper()
        plan_type = request.POST.get('plan_type')
        subscription_value, value_error = clean_money(request.POST.get('subscription_value'), 'قيمة الاشتراك', allow_empty=True)
        if value_error:
            return JsonResponse({'valid': False, 'message': value_error})
        subscription_value = subscription_value or Decimal('0')

        if not code:
            return JsonResponse({'valid': False, 'message': 'الكود مطلوب'})
        try:
            promo = PromoCode.objects.get(code=code, is_active=True)
        except PromoCode.DoesNotExist:
            return JsonResponse({'valid': False, 'message': 'الكود غير موجود'})

        is_valid, message = promo.is_valid(
            user=request.user,
            plan_type=plan_type,
            subscription_value=subscription_value
        )
        if not is_valid:
            return JsonResponse({'valid': False, 'message': message})

        discount = promo.calculate_discount(subscription_value)
        return JsonResponse({
            'valid': True,
            'discount': float(discount),
            'final_price': float(subscription_value - discount),
            'message': 'الكود صالح'
        })

    return JsonResponse({'valid': False, 'message': 'طلب غير صالح'})


@login_required
def workout_log_list(request):
    """سجل التمارين"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    from .models import WorkoutLog
    logs = WorkoutLog.objects.filter(trainee=request.user).order_by('-date')
    
    # إحصائيات
    total_workouts = logs.count()
    total_duration = sum(log.duration_minutes for log in logs)
    total_calories = sum(log.calories_burned or 0 for log in logs)
    
    context = {
        'logs': logs,
        'total_workouts': total_workouts,
        'total_duration': total_duration,
        'total_calories': total_calories,
    }
    return render(request, 'users/workout_log_list.html', context)


@login_required
def add_workout_log(request):
    """إضافة تمرين جديد"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    from .models import WorkoutLog
    
    if request.method == 'POST':
        workout_type = request.POST.get('workout_type')
        duration = request.POST.get('duration')
        exercises = request.POST.get('exercises')
        calories = request.POST.get('calories')
        notes = request.POST.get('notes')
        feeling = request.POST.get('feeling')
        
        try:
            WorkoutLog.objects.create(
                trainee=request.user,
                workout_type=workout_type,
                duration_minutes=duration,
                exercises=exercises,
                calories_burned=calories or None,
                notes=notes,
                feeling_rating=feeling or None
            )
            messages.success(request, 'تم تسجيل التمرين بنجاح')
            return redirect('users:workout_log_list')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'users/add_workout_log.html')


@login_required
def trainer_statistics(request):
    """إحصائيات المدرب المتقدمة"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك')
        return redirect('users:dashboard')
    
    from coaches.models import TrainerStatistics
    
    today = timezone.now().date()
    
    # الحصول على إحصائيات اليوم أو إنشاؤها
    stats, created = TrainerStatistics.objects.get_or_create(
        trainer=request.user,
        date=today,
        defaults={
            'total_trainees': request.user.linked_trainees.count(),
        }
    )
    
    # إحصائيات آخر 7 أيام
    week_stats = TrainerStatistics.objects.filter(
        trainer=request.user,
        date__gte=today - timezone.timedelta(days=7)
    ).order_by('-date')
    
    context = {
        'today_stats': stats,
        'week_stats': week_stats,
    }
    return render(request, 'users/trainer_statistics.html', context)
