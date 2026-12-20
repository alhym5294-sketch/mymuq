from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from accounts.models import User
from dalal_project.inputs import clean_choice, clean_int, clean_money, first_error
from .models import TrainerProfile, TraineeLink, TrainingProgram, Exercise, DietPlan, DietMeal, Schedule


@login_required
def dashboard(request):
    """لوحة تحكم المدرب"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # الحصول على المتدربين المرتبطين
    linked_trainees = TraineeLink.objects.filter( 
        trainer=request.user,
        is_active=True
    ).select_related('trainee')
    
    # الإحصائيات
    trainees_count = linked_trainees.count()
    programs_count = TrainingProgram.objects.filter(trainer=request.user).count()
    diet_plans_count = DietPlan.objects.filter(trainer=request.user).count()
    
    # البرامج التدريبية
    programs = TrainingProgram.objects.filter(trainer=request.user, is_public=True)
    
    context = {
        'trainees_count': trainees_count,
        'programs_count': programs_count,
        'diet_plans_count': diet_plans_count,
        'linked_trainees': linked_trainees,
        'programs': programs,
    }
    return render(request, 'coaches/dashboard.html', context)


@login_required
def add_trainee(request):
    """إضافة متدرب"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            trainee = User.objects.get(username=username, account_type='trainee')
            
            # التحقق من عدم وجود الربط مسبقاً
            if TraineeLink.objects.filter(trainer=request.user, trainee=trainee).exists():
                return JsonResponse({'success': False, 'message': 'المتدرب مضاف مسبقاً'})
            
            # إنشاء الربط
            TraineeLink.objects.create(trainer=request.user, trainee=trainee)
            return JsonResponse({'success': True, 'message': f'تم إضافة المتدرب {username} بنجاح'})
            
        except User.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'اسم المستخدم غير موجود أو ليس متدرباً'})
    
    return JsonResponse({'success': False, 'message': 'طريقة غير صحيحة'})


@login_required
@require_POST
def remove_trainee(request, trainee_id):
    """إزالة متدرب"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    link = get_object_or_404(TraineeLink, trainer=request.user, trainee_id=trainee_id)
    link.delete()
    messages.success(request, 'تم إزالة المتدرب بنجاح')
    return redirect('coaches:dashboard')


@login_required
def trainee_detail(request, trainee_id):
    """تفاصيل المتدرب"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    link = get_object_or_404(TraineeLink, trainer=request.user, trainee_id=trainee_id)
    trainee = link.trainee
    
    # الحصول على البرامج المخصصة للمتدرب
    diet_plans = DietPlan.objects.filter(trainee=trainee, trainer=request.user)

    from users.models import Subscription, Payment, Attendance

    subscriptions = Subscription.objects.filter(trainee=trainee).order_by('-created_at')
    for subscription in subscriptions:
        subscription.remaining = subscription.get_remaining_amount()
    payments = Payment.objects.filter(trainee=trainee).select_related('received_by')[:10]

    context = {
        'trainee': trainee,
        'diet_plans': diet_plans,
        'subscriptions': subscriptions,
        'payments': payments,
        'attendance_count': Attendance.objects.filter(trainee=trainee).count(),
        'payment_methods': Payment.PAYMENT_METHODS,
    }
    return render(request, 'coaches/trainee_detail.html', context)


@login_required
def create_program(request):
    """إنشاء برنامج تدريبي"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        program_type = request.POST.get('program_type')
        description = request.POST.get('description', '')
        
        program = TrainingProgram.objects.create(
            trainer=request.user,
            name=name,
            program_type=program_type,
            description=description
        )
        
        messages.success(request, 'تم إنشاء البرنامج بنجاح')
        return redirect('coaches:program_detail', program_id=program.id)
    
    return render(request, 'coaches/create_program.html')


@login_required
def program_detail(request, program_id):
    """تفاصيل البرنامج التدريبي"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    program = get_object_or_404(TrainingProgram, id=program_id, trainer=request.user)
    exercises = program.exercises.all()
    
    context = {
        'program': program,
        'exercises': exercises,
    }
    return render(request, 'coaches/program_detail.html', context)


@login_required
def add_exercise(request, program_id):
    """إضافة تمرين للبرنامج"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False})
    
    program = get_object_or_404(TrainingProgram, id=program_id, trainer=request.user)
    
    if request.method == 'POST':
        Exercise.objects.create(
            program=program,
            name=request.POST.get('name'),
            sets=request.POST.get('sets', 3),
            reps=request.POST.get('reps', '10-12'),
            weight=request.POST.get('weight', ''),
            rest_time=request.POST.get('rest_time', '60 ثانية'),
            notes=request.POST.get('notes', ''),
            order=program.exercises.count()
        )
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
def schedule(request):
    """جدول المدرب"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    schedules = Schedule.objects.filter(trainer=request.user)
    
    context = {
        'schedules': schedules,
    }
    return render(request, 'coaches/schedule.html', context)


@login_required
def add_schedule(request):
    """إضافة موعد"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False})
    
    if request.method == 'POST':
        Schedule.objects.create(
            trainer=request.user,
            day=request.POST.get('day'),
            start_time=request.POST.get('start_time'),
            end_time=request.POST.get('end_time'),
            activity=request.POST.get('activity'),
            is_available=request.POST.get('is_available') == 'true'
        )
        return JsonResponse({'success': True, 'message': 'تم إضافة الموعد بنجاح'})
    
    return JsonResponse({'success': False})


@login_required
def finances(request):
    """الإدارة المالية - عرض الإيرادات والاشتراكات"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    from users.models import Subscription, Payment
    from django.db.models import Sum, Count
    from django.utils import timezone

    trainee_ids = list(TraineeLink.objects.filter(
        trainer=request.user, is_active=True
    ).values_list('trainee_id', flat=True))

    # الإحصائيات المالية
    subscriptions = Subscription.objects.filter(
        trainee_id__in=trainee_ids
    )

    total_expected = subscriptions.aggregate(Sum('price'))['price__sum'] or 0
    total_paid = subscriptions.aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
    total_remaining = total_expected - total_paid

    # الاشتراكات حسب النوع
    subscriptions_by_type = subscriptions.values('plan_type').annotate(
        count=Count('id'),
        total=Sum('price'),
        paid=Sum('paid_amount')
    )

    # آخر المدفوعات
    recent_payments = Payment.objects.filter(
        subscription__in=subscriptions
    ).order_by('-payment_date')[:10]

    # المتدربون الذين لديهم مبالغ مستحقة
    unpaid_subscriptions = subscriptions.filter(is_paid=False)

    today = timezone.now().date()
    revenue_qs = Payment.objects.filter(trainee_id__in=trainee_ids)
    daily_revenue = revenue_qs.filter(
        payment_date__date=today).aggregate(Sum('amount'))['amount__sum'] or 0
    monthly_revenue = revenue_qs.filter(
        payment_date__year=today.year,
        payment_date__month=today.month).aggregate(Sum('amount'))['amount__sum'] or 0

    context = {
        'total_expected': total_expected,
        'total_paid': total_paid,
        'total_remaining': total_remaining,
        'subscriptions_by_type': subscriptions_by_type,
        'recent_payments': recent_payments,
        'unpaid_subscriptions': unpaid_subscriptions,
        'subscriptions_count': subscriptions.count(),
        'daily_revenue': daily_revenue,
        'monthly_revenue': monthly_revenue,
    }
    return render(request, 'coaches/finances.html', context)


@login_required
def finances_export(request):
    """تصدير CSV لاشتراكات ومدفوعات متدربي المدرب"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')

    import csv
    from django.http import HttpResponse
    from users.models import Subscription

    trainee_ids = TraineeLink.objects.filter(trainer=request.user, is_active=True).values_list(
        'trainee_id', flat=True)
    subscriptions = Subscription.objects.filter(
        trainee_id__in=list(trainee_ids)).select_related('trainee').order_by('trainee__username')

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="trainer_subscriptions.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['المتدرب', 'الاسم الكامل', 'نوع الاشتراك', 'تاريخ البدء', 'تاريخ الانتهاء',
                     'السعر', 'المدفوع', 'المتبقي', 'مدفوع بالكامل'])
    for subscription in subscriptions:
        remaining = subscription.price - subscription.paid_amount
        writer.writerow([
            subscription.trainee.username,
            subscription.trainee.full_name or '',
            subscription.get_plan_type_display(),
            subscription.start_date,
            subscription.end_date or '',
            subscription.price,
            subscription.paid_amount,
            remaining,
            'نعم' if subscription.is_paid else 'لا',
        ])
    return response


@login_required
def create_subscription(request, trainee_id):
    """إنشاء اشتراك جديد للمتدرب"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False})
    
    link = get_object_or_404(TraineeLink, trainer=request.user, trainee_id=trainee_id)
    trainee = link.trainee
    
    if request.method == 'POST':
        from users.models import Subscription
        plan_type = request.POST.get('plan_type')

        start = timezone.now().date()
        subscription = Subscription.objects.create(
            trainee=trainee,
            plan_type=plan_type,
            price=Subscription.PRICES.get(plan_type, 25000),
            start_date=start,
            end_date=start + timedelta(days=Subscription.PLAN_DAYS.get(plan_type, 30)),
        )

        return JsonResponse({
            'success': True,
            'message': f'تم إنشاء الاشتراك بنجاح - السعر: {subscription.price} د.ع '
                       f'حتى {subscription.end_date}'
        })
    
    return JsonResponse({'success': False})


@login_required
@require_POST
def add_payment(request, subscription_id):
    """إضافة دفعة لاشتراك"""
    from users.models import Subscription, Payment

    def respond(payload, view_name, *args):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(payload)
        level = messages.success if payload.get('success') else messages.error
        level(request, payload.get('message', ''))
        return redirect(view_name, *args)

    if request.user.account_type != 'trainer':
        return respond({'success': False, 'message': 'غير مصرح'}, 'coaches:dashboard')

    subscription = get_object_or_404(Subscription, id=subscription_id)
    # التحقق من أن المتدرب مرتبط بالمدرب
    if not TraineeLink.objects.filter(trainer=request.user, trainee=subscription.trainee,
                                      is_active=True).exists():
        return respond({'success': False, 'message': 'غير مصرح'}, 'coaches:dashboard')

    amount, amount_error = clean_money(request.POST.get('amount'), 'المبلغ', minimum=Decimal('0.01'))
    payment_method, method_error = clean_choice(
        request.POST.get('payment_method'), Payment.PAYMENT_METHODS, 'طريقة الدفع', allow_empty=True)
    error = first_error(amount_error, method_error)
    if error:
        return respond({'success': False, 'message': error},
                       'coaches:trainee_detail', subscription.trainee_id)

    Payment.objects.create(
        trainee=subscription.trainee,
        subscription=subscription,
        amount=amount,
        payment_method=payment_method or 'cash',
        notes=request.POST.get('notes', ''),
        received_by=request.user,
    )

    return respond({
        'success': True,
        'message': f'تم تسجيل الدفعة بقيمة {amount:,.0f} د.ع بنجاح',
    }, 'coaches:trainee_detail', subscription.trainee_id)


@login_required
def trainee_list(request):
    """قائمة المتدربين مع البحث والفلترة"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    from users.models import Subscription
    
    q = request.GET.get('q', '').strip()
    status = request.GET.get('subscription', '')
    
    linked_trainees = TraineeLink.objects.filter(
        trainer=request.user,
        is_active=True
    ).select_related('trainee', 'trainee__trainee_profile')
    
    if q:
        linked_trainees = linked_trainees.filter(
            Q(trainee__username__icontains=q) |
            Q(trainee__full_name__icontains=q) |
            Q(trainee__email__icontains=q) |
            Q(trainee__phone__icontains=q)
        )
    
    if status in ('active', 'unpaid', 'expired'):
        mine = Subscription.objects.filter(trainee_id__in=[l.trainee_id for l in linked_trainees])
        if status == 'active':
            ids = set(mine.filter(is_active=True).values_list('trainee_id', flat=True))
        elif status == 'unpaid':
            ids = set(mine.filter(is_paid=False).values_list('trainee_id', flat=True))
        else:
            active_ids = set(mine.filter(is_active=True).values_list('trainee_id', flat=True))
            ids = {l.trainee_id for l in linked_trainees} - active_ids
        linked_trainees = [l for l in linked_trainees if l.trainee_id in ids]
    
    context = {
        'trainees': linked_trainees,
        'trainees_count': len(linked_trainees),
        'q': q,
        'subscription_status': status,
    }
    return render(request, 'coaches/trainee_list.html', context)


@login_required
def trainer_mark_attendance(request):
    """تسجيل حضور المتدربين"""
    if request.user.account_type != 'trainer':
        return redirect('users:dashboard')
    
    linked_trainees = TraineeLink.objects.filter(
        trainer=request.user,
        is_active=True
    ).select_related('trainee')
    
    context = {
        'trainees': linked_trainees,
    }
    return render(request, 'coaches/mark_attendance.html', context)


@login_required
@require_POST
def toggle_subscription(request, subscription_id):
    """تفعيل/إلغاء تفعيل اشتراك"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False})
    
    from users.models import Subscription
    
    subscription = get_object_or_404(Subscription, id=subscription_id)
    if not TraineeLink.objects.filter(trainer=request.user, trainee=subscription.trainee, is_active=True).exists():
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    subscription.is_active = not subscription.is_active
    subscription.save()
    
    return JsonResponse({
        'success': True,
        'message': 'تم تحديث حالة الاشتراك',
        'is_active': subscription.is_active
    })


@login_required
def mark_attendance_trainer(request):
    """تسجيل حضور متدرب محدد"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False})
    
    if request.method == 'POST':
        trainee_id, trainee_error = clean_int(request.POST.get('trainee_id'), 'المتدرب')

        if trainee_error or not TraineeLink.objects.filter(trainer=request.user, trainee_id=trainee_id, is_active=True).exists():
            return JsonResponse({'success': False, 'message': 'غير مصرح'})
        
        from users.models import Attendance
        from django.utils import timezone
        
        Attendance.objects.create(
            trainee_id=trainee_id,
            date=timezone.now().date(),
            time=timezone.now().time(),
            status='present'
        )
        
        return JsonResponse({'success': True, 'message': 'تم تسجيل الحضور'})
    
    return JsonResponse({'success': False})
