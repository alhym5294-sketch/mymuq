from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from django.views.decorators.http import require_POST
from accounts.models import User
from coaches.models import TraineeLink, TrainingProgram, DietPlan, Schedule
from .models import TraineeProfile, Attendance, Progress, Subscription, AssignedProgram, Payment, Notification, DigitalMembershipCard
from .utils import create_notification


@login_required
def dashboard(request):
    """لوحة تحكم المتدرب"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('coaches:dashboard')
    
    # الحصول على المدربين المرتبطين
    linked_trainers = TraineeLink.objects.filter(
        trainee=request.user,
        is_active=True
    ).select_related('trainer')
    
    # الإحصائيات
    trainers_count = linked_trainers.count()
    programs_count = AssignedProgram.objects.filter(
        trainee=request.user,
        is_active=True
    ).count()
    
    # آخر حضور
    last_attendance = Attendance.objects.filter(
        trainee=request.user
    ).first()
    
    # آخر تقدم
    last_progress = Progress.objects.filter(
        trainee=request.user
    ).first()
    
    # البرامج المخصصة
    assigned_programs = AssignedProgram.objects.filter(
        trainee=request.user,
        is_active=True
    ).select_related('program', 'trainer')
    
    # الخطط الغذائية
    diet_plans = DietPlan.objects.filter(
        trainee=request.user
    ).select_related('trainer')
    
    # إشعار تلقائي عند اقتراب انتهاء الاشتراك النشط
    active_sub = Subscription.objects.filter(
        trainee=request.user, is_active=True
    ).first()
    if active_sub:
        days_left = active_sub.get_days_remaining()
        if days_left is not None and days_left <= 7:
            ntype = 'subscription_expired' if days_left <= 0 else 'subscription_expiring'
            create_notification(
                request.user,
                'تنبيه الاشتراك',
                f'اشتراكك {"قد انتهى" if days_left <= 0 else f"سينتهي خلال {days_left} أيام"} — يرجى التجديد',
                ntype,
            )

    context = {
        'trainers_count': trainers_count,
        'programs_count': programs_count,
        'linked_trainers': linked_trainers,
        'last_attendance': last_attendance,
        'last_progress': last_progress,
        'assigned_programs': assigned_programs,
        'diet_plans': diet_plans,
        'attendance_count': Attendance.objects.filter(trainee=request.user).count(),
        'subscriptions': Subscription.objects.filter(trainee=request.user),
    }
    return render(request, 'users/trainee_dashboard_new.html', context)


@login_required
def profile(request):
    """ملف المتدرب الشخصي"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    try:
        profile = request.user.trainee_profile
    except TraineeProfile.DoesNotExist:
        profile = TraineeProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        def _clean_number(value, as_int=False):
            value = (value or '').strip()
            if not value:
                return None
            try:
                return int(value) if as_int else float(value)
            except ValueError:
                return None

        profile.height = _clean_number(request.POST.get('height'))
        profile.weight = _clean_number(request.POST.get('weight'))
        profile.age = _clean_number(request.POST.get('age'), as_int=True)
        profile.goal = request.POST.get('goal', '')
        profile.health_notes = request.POST.get('health_notes', '')
        profile.save()
        messages.success(request, 'تم تحديث الملف الشخصي بنجاح')
        return redirect('users:profile')
    
    context = {
        'profile': profile,
    }

    # حساب مؤشر كتلة الجسم BMI
    if profile.height and profile.weight:
        try:
            height_m = float(profile.height) / 100
            if height_m > 0:
                bmi = round(float(profile.weight) / (height_m ** 2), 1)
                context['bmi'] = bmi
                if bmi < 18.5:
                    context['bmi_category'] = 'نقص الوزن'
                elif bmi < 25:
                    context['bmi_category'] = 'وزن طبيعي'
                elif bmi < 30:
                    context['bmi_category'] = 'زيادة في الوزن'
                else:
                    context['bmi_category'] = 'سمنة'
        except (TypeError, ValueError):
            pass

    return render(request, 'trainee/profile.html', context)


@login_required
def mark_attendance(request):
    """تسجيل الحضور"""
    if request.user.account_type != 'trainee':
        return JsonResponse({'success': False})
    
    if request.method == 'POST':
        # التحقق من عدم تسجيل الحضور مسبقاً اليوم
        from django.utils import timezone
        today = timezone.now().date()
        
        if Attendance.objects.filter(trainee=request.user, date=today).exists():
            return JsonResponse({'success': False, 'message': 'تم تسجيل الحضور مسبقاً اليوم'})
        
        Attendance.objects.create(
            trainee=request.user,
            status='present'
        )
        return JsonResponse({'success': True, 'message': 'تم تسجيل الحضور بنجاح'})
    
    return JsonResponse({'success': False})


@login_required
@require_POST
def mark_checkout(request):
    """تسجيل وقت الخروج من الجيم"""
    if request.user.account_type != 'trainee':
        return JsonResponse({'success': False})

    from django.utils import timezone
    today = timezone.now().date()

    attendance = Attendance.objects.filter(trainee=request.user, date=today).first()
    if attendance is None:
        message = 'لم يتم تسجيل الحضور اليوم'
    elif attendance.check_out_time:
        message = 'تم تسجيل الخروج مسبقاً'
    else:
        attendance.check_out_time = timezone.now().time()
        attendance.save(update_fields=['check_out_time'])
        message = 'تم تسجيل الخروج بنجاح'

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': message == 'تم تسجيل الخروج بنجاح',
            'message': message,
        })
    if message == 'تم تسجيل الخروج بنجاح':
        messages.success(request, message)
    else:
        messages.warning(request, message)
    return redirect('users:attendance_history')


@login_required
def attendance_history(request):
    """سجل الحضور"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    attendances = list(Attendance.objects.filter(trainee=request.user)[:30])
    for a in attendances:
        a.duration = None
        if a.check_out_time:
            start = a.check_in_time or a.time
            if start:
                minutes = (a.check_out_time.hour * 60 + a.check_out_time.minute) - (start.hour * 60 + start.minute)
                if minutes >= 0:
                    a.duration = f'{minutes // 60} س {minutes % 60} د'

    # إحصائيات آخر 6 أشهر للرسم البياني
    from django.utils import timezone
    from datetime import timedelta
    import json

    today = timezone.now().date()
    six_months_ago = today - timedelta(days=183)
    recent = Attendance.objects.filter(
        trainee=request.user, date__gte=six_months_ago
    )

    buckets = {}
    for att in recent:
        key = att.date.strftime('%Y-%m')
        if key not in buckets:
            buckets[key] = {'present': 0, 'absent': 0, 'late': 0}
        if att.status in buckets[key]:
            buckets[key][att.status] += 1

    labels = sorted(buckets.keys())
    chart_data = {
        'labels': labels,
        'present': [buckets[m]['present'] for m in labels],
        'late': [buckets[m]['late'] for m in labels],
        'absent': [buckets[m]['absent'] for m in labels],
    }

    context = {
        'attendances': attendances,
        'today_attendance': Attendance.objects.filter(trainee=request.user, date=today).first(),
        'chart_data_json': json.dumps(chart_data),
        'total_present': recent.filter(status='present').count(),
        'total_late': recent.filter(status='late').count(),
        'total_absent': recent.filter(status='absent').count(),
    }
    return render(request, 'trainee/attendance.html', context)


@login_required
def payment_receipt(request, payment_id):
    """إيصال دفع قابل للطباعة"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')

    payment = get_object_or_404(Payment, id=payment_id, trainee=request.user)

    context = {
        'payment': payment,
    }
    return render(request, 'trainee/receipt.html', context)


@login_required
def account_statement(request):
    """كشف حساب الاشتراكات والدفعات للمتدرب"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')

    from decimal import Decimal

    subscriptions = Subscription.objects.filter(trainee=request.user).order_by('-created_at')
    for subscription in subscriptions:
        subscription.remaining = subscription.price - subscription.paid_amount

    payments = Payment.objects.filter(trainee=request.user).select_related('subscription')
    total_price = sum((s.price for s in subscriptions), Decimal('0'))
    total_paid = sum((p.amount for p in payments), Decimal('0'))

    context = {
        'subscriptions': subscriptions,
        'payments': payments,
        'total_price': total_price,
        'total_paid': total_paid,
        'total_remaining': total_price - total_paid,
    }
    return render(request, 'trainee/statement.html', context)


@login_required
def announcements(request):
    """إعلانات النظام وإعلانات المدربين المرتبطين"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')

    from admin_panel.models import Announcement as SystemAnnouncement
    from coaches.models import Announcement as TrainerAnnouncement

    system_announcements = SystemAnnouncement.objects.filter(
        is_active=True,
        target_audience__in=['all', 'trainees']
    )

    trainer_ids = TraineeLink.objects.filter(
        trainee=request.user, is_active=True
    ).values_list('trainer_id', flat=True)

    trainer_announcements = [
        a for a in TrainerAnnouncement.objects.filter(
            trainer_id__in=list(trainer_ids), is_active=True
        ).select_related('trainer')
        if a.is_currently_active()
    ]

    context = {
        'system_announcements': system_announcements,
        'trainer_announcements': trainer_announcements,
    }
    return render(request, 'users/announcements.html', context)


@login_required
def add_progress(request):
    """إضافة قياسات جديدة"""
    if request.user.account_type != 'trainee':
        return JsonResponse({'success': False})

    if request.method == 'POST':
        def _num(field, label):
            raw = (request.POST.get(field) or '').strip()
            if not raw:
                return True, None
            try:
                return True, float(raw)
            except ValueError:
                return False, f'قيمة {label} يجب أن تكون رقمًا'

        ok_w, weight = _num('weight', 'الوزن')
        ok_f, body_fat = _num('body_fat', 'نسبة الدهل')
        ok_m, muscle = _num('muscle_mass', 'كتلة العضل')
        if not (ok_w and ok_f and ok_m):
            errors = [v for ok, v in ((ok_w, weight), (ok_f, body_fat), (ok_m, muscle)) if not ok]
            return JsonResponse({'success': False, 'message': errors[0]})
        if weight is None:
            return JsonResponse({'success': False, 'message': 'الوزن مطلوب'})
        Progress.objects.create(
            trainee=request.user,
            weight=weight,
            body_fat=body_fat,
            muscle_mass=muscle,
            notes=request.POST.get('notes', '')
        )
        return JsonResponse({'success': True, 'message': 'تم إضافة القياسات بنجاح'})

    return JsonResponse({'success': False})


@login_required
def progress_history(request):
    """سجل التقدم — لوحة مع ملخص الفروقات ومخطط BMI"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')

    progress_records = list(Progress.objects.filter(trainee=request.user).order_by('date', 'id')[:20])

    import json
    def _f(v):
        return float(v) if v is not None else None

    profile = TraineeProfile.objects.filter(user=request.user).first()
    height_m = None
    if profile and profile.height:
        try:
            height_m = float(profile.height) / 100.0
        except (TypeError, ValueError):
            height_m = None

    def _bmi(weight):
        if weight is None or not height_m or height_m <= 0:
            return None
        return round(weight / (height_m * height_m), 1)

    weights = [_f(r.weight) for r in progress_records]
    chart_data = {
        'labels': [r.date.strftime('%Y-%m-%d') for r in progress_records],
        'weight': weights,
        'body_fat': [_f(r.body_fat) for r in progress_records],
        'muscle_mass': [_f(r.muscle_mass) for r in progress_records],
        'bmi': [_bmi(w) for w in weights],
    }

    def _first_last(series):
        vals = [v for v in series if v is not None]
        if len(vals) < 2:
            return None
        return round(vals[-1] - vals[0], 1)

    summary = {
        'weight_delta': _first_last(weights),
        'body_fat_delta': _first_last(chart_data['body_fat']),
        'muscle_delta': _first_last(chart_data['muscle_mass']),
        'records_count': len(progress_records),
        'has_history': len(progress_records) >= 2,
    }

    context = {
        'progress_records': progress_records,
        'chart_data_json': json.dumps(chart_data),
        'summary': summary,
        'height_known': height_m is not None,
    }
    return render(request, 'trainee/progress.html', context)


@login_required
def my_programs(request):
    """البرامج التدريبية المخصصة"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    assigned_programs = AssignedProgram.objects.filter(
        trainee=request.user,
        is_active=True
    ).select_related('program', 'trainer')
    
    context = {
        'assigned_programs': assigned_programs,
    }
    return render(request, 'trainee/my_programs.html', context)


@login_required
def program_detail(request, program_id):
    """تفاصيل البرنامج التدريبي"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    assigned_program = get_object_or_404(
        AssignedProgram,
        trainee=request.user,
        program_id=program_id,
        is_active=True
    )
    
    program = assigned_program.program
    exercises = program.exercises.all()
    
    context = {
        'program': program,
        'exercises': exercises,
    }
    return render(request, 'trainee/program_detail.html', context)


@login_required
def my_diet_plans(request):
    """الخطط الغذائية"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    diet_plans = DietPlan.objects.filter(
        trainee=request.user
    ).select_related('trainer')
    
    context = {
        'diet_plans': diet_plans,
    }
    return render(request, 'trainee/diet_plans.html', context)


@login_required
def my_subscriptions(request):
    """الاشتراكات والمدفوعات"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')
    
    from .models import Subscription, Payment
    from django.db.models import Sum
    
    # الاشتراكات الحالية
    subscriptions = Subscription.objects.filter(trainee=request.user).order_by('-created_at')
    
    # إجمالي المدفوعات
    total_paid = Payment.objects.filter(trainee=request.user).aggregate(Sum('amount'))['amount__sum'] or 0
    
    # آخر المدفوعات
    recent_payments = Payment.objects.filter(trainee=request.user).order_by('-payment_date')[:10]
    
    # الاشتراك النشط الحالي
    active_subscription = subscriptions.filter(is_active=True).first()
    
    context = {
        'subscriptions': subscriptions,
        'total_paid': total_paid,
        'recent_payments': recent_payments,
        'active_subscription': active_subscription,
        'prices': Subscription.PRICES,
    }
    return render(request, 'trainee/subscriptions.html', context)


@login_required
def notifications(request):
    """صفحة الإشعارات"""
    notif_type = request.GET.get('type', '')
    unread_only = request.GET.get('unread', '') == '1'

    qs = Notification.objects.filter(trainee=request.user)
    if notif_type:
        qs = qs.filter(notification_type=notif_type)
    if unread_only:
        qs = qs.filter(is_read=False)

    context = {
        'notifications': qs[:100],
        'unread_count': Notification.objects.filter(trainee=request.user, is_read=False).count(),
        'notif_types': Notification.NOTIFICATION_TYPES,
        'current_type': notif_type,
        'unread_only': unread_only,
    }
    return render(request, 'users/notifications.html', context)


@login_required
def unread_count_api(request):
    """عدد الإشعارات غير المقروءة للتحديث التلقائي للجرس"""
    count = Notification.objects.filter(trainee=request.user, is_read=False).count()
    return JsonResponse({'count': count})


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """تعليم إشعار كمقروء"""
    notification = get_object_or_404(
        Notification, id=notification_id, trainee=request.user
    )
    notification.is_read = True
    notification.save(update_fields=['is_read'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    return redirect('users:notifications')


@login_required
@require_POST
def mark_all_notifications_read(request):
    """تعليم كل الإشعارات كمقروءة"""
    count = Notification.objects.filter(
        trainee=request.user, is_read=False
    ).update(is_read=True)
    messages.success(request, f'تم تعليم {count} إشعار كمقروء')
    return redirect('users:notifications')


@login_required
def trainee_app(request):
    """الصفحة الرئيسية لتطبيق المتدرب (PWA) — start_url لمانيفست IRAQ GYM"""
    if request.user.account_type != 'trainee':
        return redirect('coaches:dashboard')

    from django.utils import timezone
    from django.db.models import Sum

    active_sub = Subscription.objects.filter(
        trainee=request.user, is_active=True
    ).order_by('-end_date').first()
    days_left = active_sub.get_days_remaining() if active_sub else None
    if not active_sub:
        sub_state = 'no_sub'
    elif days_left is None:
        sub_state = 'ok'
    elif days_left <= 0:
        sub_state = 'expired'
    elif days_left <= 7:
        sub_state = 'warn'
    else:
        sub_state = 'ok'

    month_start = timezone.now().date().replace(day=1)
    attendances_this_month = Attendance.objects.filter(
        trainee=request.user, date__gte=month_start
    ).count()
    total_attendance = Attendance.objects.filter(trainee=request.user).count()

    progress_records = list(Progress.objects.filter(trainee=request.user).order_by('date'))
    last_progress = progress_records[-1] if progress_records else None
    first_progress = progress_records[0] if len(progress_records) > 1 else None
    weight_delta = None
    if last_progress and first_progress and last_progress.weight and first_progress.weight:
        weight_delta = float(last_progress.weight) - float(first_progress.weight)

    remaining = None
    if active_sub:
        paid = Payment.objects.filter(subscription=active_sub).aggregate(
            s=Sum('amount'))['s'] or 0
        remaining = (active_sub.price or 0) - paid
        if remaining < 0:
            remaining = 0

    card = DigitalMembershipCard.objects.filter(
        trainee=request.user, is_active=True
    ).first()
    unread = Notification.objects.filter(trainee=request.user, is_read=False).count()

    return render(request, 'users/trainee_app.html', {
        'active_sub': active_sub,
        'days_left': days_left,
        'sub_state': sub_state,
        'remaining': remaining,
        'attendances_this_month': attendances_this_month,
        'total_attendance': total_attendance,
        'last_progress': last_progress,
        'weight_delta': weight_delta,
        'card': card,
        'unread': unread,
    })
