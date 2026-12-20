from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Attendance, Notification, Subscription
from .utils import linked_trainee_ids
from accounts.models import User


@login_required
def trainer_attendance_dashboard(request):
    """لوحة تحكم تسجيل الحضور للمدرب"""
    if request.user.account_type != 'trainer' and not request.user.can_mark_attendance:
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    today = timezone.now().date()
    
    # الحصول على قائمة المتدربين المرتبطين بهذا المدرب فقط
    my_trainees = linked_trainee_ids(request.user)
    trainees = User.objects.filter(account_type='trainee', is_active=True,
                                   id__in=my_trainees)
    
    # الحصول على سجل الحضور اليوم
    today_attendance = Attendance.objects.filter(date=today,
                                                 trainee_id__in=my_trainees).select_related('trainee')
    
    # إحصائيات اليوم
    present_count = today_attendance.filter(status='present').count()
    absent_count = today_attendance.filter(status='absent').count()
    late_count = today_attendance.filter(status='late').count()
    total_trainees = trainees.count()
    
    context = {
        'trainees': trainees,
        'today_attendance': today_attendance,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'total_trainees': total_trainees,
        'today': today,
    }
    
    return render(request, 'users/trainer_attendance_dashboard.html', context)


@login_required
@require_POST
def mark_attendance_bulk(request):
    """تسجيل الحضور الجماعي"""
    if request.user.account_type != 'trainer' and not request.user.can_mark_attendance:
        return JsonResponse({'error': 'غير مصرح لك'}, status=403)
    
    try:
        with transaction.atomic():
            today = timezone.now().date()
            current_time = timezone.now().time()
            
            attendance_data = request.POST.get('attendance_data', '{}')
            import json
            attendance_list = json.loads(attendance_data)
            
            marked_count = 0
            for item in attendance_list:
                trainee_id = item.get('trainee_id')
                status = item.get('status')
                notes = item.get('notes', '')
                
                if not trainee_id or not status:
                    continue
                
                try:
                    trainee = User.objects.get(id=trainee_id, account_type='trainee')

                    # المدرب يسجّل لمتدربيه فقط
                    if trainee.id not in linked_trainee_ids(request.user):
                        continue
                    
                    # التحقق من وجود اشتراك نشط
                    has_active_subscription = Subscription.objects.filter(
                        trainee=trainee,
                        is_active=True,
                        end_date__gte=today
                    ).exists()
                    
                    if not has_active_subscription:
                        continue  # تخطي المتدربين بدون اشتراك نشط
                    
                    # التحقق من وجود سجل الحضور اليوم
                    existing_attendance = Attendance.objects.filter(
                        trainee=trainee,
                        date=today
                    ).first()
                    
                    if existing_attendance:
                        # تحديث السجل الموجود
                        existing_attendance.status = status
                        existing_attendance.notes = notes
                        if status == 'present' and not existing_attendance.check_in_time:
                            existing_attendance.check_in_time = current_time
                        existing_attendance.save()
                    else:
                        # إنشاء سجل جديد
                        Attendance.objects.create(
                            trainee=trainee,
                            date=today,
                            time=current_time,
                            status=status,
                            notes=notes,
                            check_in_time=current_time if status == 'present' else None
                        )
                    
                    # إرسال إشعار للمتدرب
                    if status == 'present':
                        Notification.objects.create(
                            trainee=trainee,
                            title='تسجيل الحضور',
                            message=f'تم تسجيل حضورك اليوم ({today})',
                            notification_type='attendance_marked'
                        )
                    elif status == 'absent':
                        Notification.objects.create(
                            trainee=trainee,
                            title='غياب',
                            message=f'تم تسجيل غيابك اليوم ({today})',
                            notification_type='system'
                        )
                    
                    marked_count += 1
                    
                except User.DoesNotExist:
                    continue
            
            return JsonResponse({
                'success': True,
                'message': f'تم تسجيل حضور {marked_count} متدرب بنجاح'
            })
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_POST
def mark_single_attendance(request):
    """تسجيل حضور متدرب واحد"""
    if request.user.account_type != 'trainer' and not request.user.can_mark_attendance:
        return JsonResponse({'error': 'غير مصرح لك'}, status=403)
    
    try:
        trainee_id = request.POST.get('trainee_id')
        status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        
        # Get workout details if provided
        course_name = request.POST.get('course_name', '')
        subscription_type = request.POST.get('subscription_type', '')
        workout_type = request.POST.get('workout_type', '')
        duration = request.POST.get('duration', '')
        performance = request.POST.get('performance', '')
        workout_notes = request.POST.get('workout_notes', '')
        
        if not trainee_id or not status:
            return JsonResponse({'error': 'بيانات غير كاملة'}, status=400)
        
        trainee = get_object_or_404(User, id=trainee_id, account_type='trainee')
        if trainee.id not in linked_trainee_ids(request.user):
            return JsonResponse({'error': 'غير مصرح لك'}, status=403)
        
        with transaction.atomic():
            today = timezone.now().date()
            current_time = timezone.now().time()
            
            # --- بدء منطق التحقق من الاشتراك ومنع تكرار الحضور ---
            active_subscription = Subscription.objects.filter(
                trainee=trainee,
                is_active=True,
                end_date__gte=today # الاشتراك لم ينته بعد
            ).order_by('-start_date').first()

            if not active_subscription:
                return JsonResponse({'error': 'المتدرب ليس لديه اشتراك نشط أو ساري المفعول'}, status=400)

            # التحقق من وجود سجل الحضور اليوم
            existing_attendance = Attendance.objects.filter(
                trainee=trainee,
                date=today
            ).first()

            if active_subscription.plan_type == 'daily':
                if existing_attendance:
                    return JsonResponse({'error': 'تم تسجيل حضور المتدرب لهذا اليوم بالفعل (اشتراك يومي)'}, status=400)
            
            # --- نهاية منطق التحقق من الاشتراك ومنع تكرار الحضور ---

            # Build workout details JSON if provided
            import json
            workout_details = {}
            if course_name or subscription_type or workout_type or duration or performance or workout_notes:
                workout_details = {
                    'course_name': course_name,
                    'subscription_type': subscription_type,
                    'workout_type': workout_type,
                    'duration': duration,
                    'performance': performance,
                    'notes': workout_notes
                }
            
            # Combine existing notes with workout details
            if workout_details:
                if notes:
                    try:
                        existing_notes_data = json.loads(notes) if notes else {}
                        existing_notes_data.update(workout_details)
                        notes = json.dumps(existing_notes_data, ensure_ascii=False)
                    except:
                        notes = json.dumps(workout_details, ensure_ascii=False)
                else:
                    notes = json.dumps(workout_details, ensure_ascii=False)

            if existing_attendance:
                existing_attendance.status = status
                existing_attendance.notes = notes
                if status == 'present' and not existing_attendance.check_in_time:
                    existing_attendance.check_in_time = current_time
                existing_attendance.save()
                message = f'تم تحديث حضور {trainee.username}'
            else:
                Attendance.objects.create(
                    trainee=trainee,
                    date=today,
                    time=current_time,
                    status=status,
                    notes=notes,
                    check_in_time=current_time if status == 'present' else None
                )
                message = f'تم تسجيل حضور {trainee.username}'

            # إرسال إشعار للمتدرب
            if status == 'present':
                Notification.objects.create(
                    trainee=trainee,
                    title='تسجيل الحضور',
                    message=f'تم تسجيل حضورك اليوم ({today})',
                    notification_type='attendance_marked'
                )
            elif status == 'absent':
                Notification.objects.create(
                    trainee=trainee,
                    title='غياب',
                    message=f'تم تسجيل غيابك اليوم ({today})',
                    notification_type='system'
                )

            return JsonResponse({
                'success': True,
                'message': message
            })
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def attendance_history(request):
    """سجل الحضور للمدرب"""
    if request.user.account_type != 'trainer' and not request.user.can_mark_attendance:
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # الحصول على تواريخ الفلترة
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    trainee_filter = request.GET.get('trainee')
    
    # بناء الاستعلام - سجلات متدربي هذا المدرب فقط
    my_trainees = linked_trainee_ids(request.user)
    attendance_query = Attendance.objects.filter(
        trainee_id__in=my_trainees).select_related('trainee')
    
    if from_date:
        attendance_query = attendance_query.filter(date__gte=from_date)
    if to_date:
        attendance_query = attendance_query.filter(date__lte=to_date)
    if trainee_filter:
        attendance_query = attendance_query.filter(trainee_id=trainee_filter)
    
    attendance_query = attendance_query.order_by('-date', '-time')
    
    # الحصول على قائمة المتدربين للفلترة
    trainees = User.objects.filter(account_type='trainee', is_active=True,
                                   id__in=my_trainees)
    
    context = {
        'attendance_records': attendance_query,
        'trainees': trainees,
        'from_date': from_date,
        'to_date': to_date,
        'selected_trainee': trainee_filter,
    }
    
    return render(request, 'users/attendance_history.html', context)


@login_required
def attendance_reports(request):
    """تقارير الحضور"""
    if request.user.account_type != 'trainer' and not request.user.can_mark_attendance:
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # الحصول على إحصائيات الشهر الحالي
    now = timezone.now()
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # إحصائيات الحضور للشهر الحالي - سجلات متدربي هذا المدرب فقط
    monthly_attendance = Attendance.objects.filter(
        trainee_id__in=linked_trainee_ids(request.user),
        date__gte=current_month_start,
        date__lte=now.date()
    ).select_related('trainee')
    
    # إحصائيات كل متدرب
    trainee_stats = {}
    for record in monthly_attendance:
        trainee_name = record.trainee.username
        if trainee_name not in trainee_stats:
            trainee_stats[trainee_name] = {
                'present': 0,
                'absent': 0,
                'late': 0,
                'total': 0,
                'trainee': record.trainee
            }
        
        trainee_stats[trainee_name][record.status] += 1
        trainee_stats[trainee_name]['total'] += 1
    
    # الحضور الشهري لآخر 6 أشهر - القالب يتوقع {الشهر: عدد}
    from django.db.models import Count
    from django.db.models.functions import TruncMonth
    six_months_start = (current_month_start - timezone.timedelta(days=150)).replace(day=1)
    monthly_rows = (
        Attendance.objects
        .filter(trainee_id__in=linked_trainee_ids(request.user),
                status='present', date__gte=six_months_start)
        .annotate(month=TruncMonth('date'))
        .values('month').annotate(total=Count('id')).order_by('-month')
    )
    monthly_by_label = {row['month'].strftime('%Y-%m'): row['total'] for row in monthly_rows}
    
    # حساب نسبة الحضور
    for stats in trainee_stats.values():
        if stats['total'] > 0:
            stats['attendance_rate'] = (stats['present'] / stats['total']) * 100
        else:
            stats['attendance_rate'] = 0

    if request.GET.get('export') == 'csv':
        import csv
        from django.http import HttpResponse
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="attendance_report.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(['المتدرب', 'حاضر', 'غائب', 'متأخر', 'الإجمالي', 'نسبة الحضور %'])
        for stats in trainee_stats.values():
            writer.writerow([
                stats['trainee'].username,
                stats['present'], stats['absent'], stats['late'],
                stats['total'], round(stats['attendance_rate'], 1),
            ])
        return response
    
    context = {
        'trainee_stats': trainee_stats,
        'monthly_attendance': monthly_by_label,
        'current_month': now.strftime('%Y-%m'),
        'total_records': monthly_attendance.count(),
    }
    
    return render(request, 'users/attendance_reports.html', context)
