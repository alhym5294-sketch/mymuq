"""نظام أرشفة المتدربين - حفظ كامل معلومات المتدرب"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Sum, Count, Max, Min

from accounts.models import User
from .models import (
    TraineeLink, TraineeArchive, ArchivedSubscription, 
    ArchivedAttendance, ArchivedProgress, ArchivedProgram, ArchivedDietPlan
)
from users.models import Subscription, Payment, Attendance, Progress, AssignedProgram, DietPlan
from coaches.models import TrainingProgram


@login_required
def archive_view(request):
    """عرض صفحة الأرشيف الرئيسية"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    # الحصول على الأرشيف
    archived_trainees = TraineeArchive.objects.filter(trainer=request.user)
    
    # حساب الإحصائيات
    total_revenue = archived_trainees.aggregate(Sum('total_paid'))['total_paid__sum'] or 0
    total_attendance = archived_trainees.aggregate(Sum('total_attendance'))['total_attendance__sum'] or 0
    total_programs = archived_trainees.aggregate(Sum('total_programs'))['total_programs__sum'] or 0
    
    context = {
        'archived_trainees': archived_trainees,
        'total_archived': archived_trainees.count(),
        'total_revenue': total_revenue,
        'total_attendance': total_attendance,
        'total_programs': total_programs,
    }
    return render(request, 'coaches/archive.html', context)


@login_required
@require_POST
def archive_trainee(request, trainee_id):
    """أرشفة متدرب مع كامل معلوماته"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    try:
        with transaction.atomic():
            trainee = get_object_or_404(User, id=trainee_id)
            
            # التحقق من أن المتدرب مرتبط بالمدرب
            if not TraineeLink.objects.filter(trainer=request.user, trainee=trainee, is_active=True).exists():
                return JsonResponse({'success': False, 'message': 'المتدرب غير مرتبط بك'})
            
            # إنشاء سجل الأرشيف الرئيسي
            archive = TraineeArchive.objects.create(
                trainee=trainee,
                trainer=request.user,
                status='archived',
                notes='تم أرشفة المتدرب بناءً على طلب المدرب',
                
                # معلومات المتدرب الأساسية
                trainee_name=trainee.full_name or trainee.username,
                trainee_username=trainee.username,
                trainee_email=trainee.email,
                trainee_phone=getattr(trainee, 'phone', ''),
                trainee_age=getattr(trainee, 'age', None),
                trainee_height=getattr(trainee, 'height', None),
                trainee_weight=getattr(trainee, 'weight', None),
                trainee_goal=getattr(trainee, 'goal', ''),
            )
            
            # أرشفة الاشتراكات
            _archive_subscriptions(archive, trainee)
            
            # أرشفة الحضور
            _archive_attendance(archive, trainee)
            
            # أرشفة التقدم
            _archive_progress(archive, trainee)
            
            # أرشفة البرامج
            _archive_programs(archive, trainee)
            
            # أرشفة الخطط الغذائية
            _archive_diet_plans(archive, trainee)
            
            # تحديث إحصائيات الأرشيف
            _update_archive_statistics(archive, trainee)
            
            # إلغاء ربط المتدرب بالمدرب
            TraineeLink.objects.filter(trainer=request.user, trainee=trainee).update(is_active=False)
            
            return JsonResponse({
                'success': True, 
                'message': f'تم أرشفة {trainee.full_name or trainee.username} بنجاح'
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'حدث خطأ: {str(e)}'})


def _archive_subscriptions(archive, trainee):
    """أرشفة اشتراكات المتدرب"""
    subscriptions = Subscription.objects.filter(trainee=trainee)
    
    for sub in subscriptions:
        ArchivedSubscription.objects.create(
            archive=archive,
            original_subscription_id=sub.id,
            plan_type=sub.plan_type,
            price=sub.price,
            paid_amount=sub.paid_amount,
            trainer_commission=getattr(sub, 'trainer_commission', 0),
            start_date=sub.start_date,
            end_date=sub.end_date,
            is_paid=sub.is_paid,
            is_active=sub.is_active,
            created_at=sub.created_at,
        )


def _archive_attendance(archive, trainee):
    """أرشفة سجلات الحضور"""
    attendance_records = Attendance.objects.filter(trainee=trainee)
    
    for attendance in attendance_records:
        ArchivedAttendance.objects.create(
            archive=archive,
            original_attendance_id=attendance.id,
            date=attendance.date,
            time=attendance.time,
            is_present=attendance.is_present,
            notes=getattr(attendance, 'notes', ''),
            created_at=attendance.created_at,
        )


def _archive_progress(archive, trainee):
    """أرشفة سجلات التقدم"""
    progress_records = Progress.objects.filter(trainee=trainee)
    
    for progress in progress_records:
        ArchivedProgress.objects.create(
            archive=archive,
            original_progress_id=progress.id,
            date=progress.date,
            weight=getattr(progress, 'weight', None),
            muscle_percentage=getattr(progress, 'muscle_percentage', None),
            fat_percentage=getattr(progress, 'fat_percentage', None),
            notes=getattr(progress, 'notes', ''),
            created_at=progress.created_at,
        )


def _archive_programs(archive, trainee):
    """أرشفة البرامج التدريبية"""
    assigned_programs = AssignedProgram.objects.filter(trainee=trainee)
    
    for assignment in assigned_programs:
        program = assignment.program
        ArchivedProgram.objects.create(
            archive=archive,
            original_program_id=program.id,
            program_name=program.name,
            program_type=program.program_type,
            difficulty_level=program.difficulty_level,
            description=program.description,
            duration_weeks=program.duration_weeks,
            sessions_per_week=program.sessions_per_week,
            assigned_at=assignment.assigned_at,
            progress_percentage=assignment.progress_percentage,
            created_at=program.created_at,
        )


def _archive_diet_plans(archive, trainee):
    """أرشفة الخطط الغذائية"""
    diet_plans = DietPlan.objects.filter(trainee=trainee)
    
    for diet_plan in diet_plans:
        ArchivedDietPlan.objects.create(
            archive=archive,
            original_diet_plan_id=diet_plan.id,
            plan_name=diet_plan.name,
            daily_calories=diet_plan.daily_calories,
            protein_grams=diet_plan.protein_grams,
            carbs_grams=diet_plan.carbs_grams,
            fat_grams=diet_plan.fat_grams,
            water_liters=diet_plan.water_liters,
            notes=diet_plan.notes,
            created_at=diet_plan.created_at,
        )


def _update_archive_statistics(archive, trainee):
    """تحديث إحصائيات الأرشيف"""
    # إحصائيات الاشتراكات
    subscriptions = Subscription.objects.filter(trainee=trainee)
    archive.total_subscriptions = subscriptions.count()
    archive.total_paid = subscriptions.aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
    archive.last_subscription_date = subscriptions.aggregate(Max('created_at'))['created_at__max']
    
    # إحصائيات الحضور
    attendance = Attendance.objects.filter(trainee=trainee)
    archive.total_attendance = attendance.count()
    archive.last_attendance_date = attendance.aggregate(Max('date'))['date__max']
    
    # إحصائيات التقدم
    progress = Progress.objects.filter(trainee=trainee)
    archive.total_progress_records = progress.count()
    
    # إحصائيات البرامج والخطط
    archive.total_programs = AssignedProgram.objects.filter(trainee=trainee).count()
    archive.total_diet_plans = DietPlan.objects.filter(trainee=trainee).count()
    
    archive.save()


@login_required
def archive_detail(request, archive_id):
    """عرض تفاصيل أرشيف متدرب"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    archive = get_object_or_404(TraineeArchive, id=archive_id, trainer=request.user)
    
    context = {
        'archive': archive,
        'subscriptions': archive.archived_subscriptions.all(),
        'attendance': archive.archived_attendance.all(),
        'progress': archive.archived_progress.all(),
        'programs': archive.archived_programs.all(),
        'diet_plans': archive.archived_diet_plans.all(),
    }
    return render(request, 'coaches/archive_detail.html', context)


@login_required
@require_POST
def restore_trainee(request, archive_id):
    """استعادة متدرب من الأرشيف"""
    if request.user.account_type != 'trainer':
        return JsonResponse({'success': False, 'message': 'غير مصرح'})
    
    try:
        archive = get_object_or_404(TraineeArchive, id=archive_id, trainer=request.user)
        
        # إعادة تفعيل ربط المتدرب
        TraineeLink.objects.update_or_create(
            trainer=request.user,
            trainee=archive.trainee,
            defaults={'is_active': True}
        )
        
        # تحديث حالة الأرشيف
        archive.status = 'restored'
        archive.notes += '\nتم استعادة المتدرب في: ' + timezone.now().strftime('%Y-%m-%d %H:%M')
        archive.save()
        
        return JsonResponse({
            'success': True, 
            'message': f'تم استعادة {archive.trainee_name} بنجاح'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'حدث خطأ: {str(e)}'})


@login_required
def archive_statistics(request):
    """عرض إحصائيات الأرشيف"""
    if request.user.account_type != 'trainer':
        return redirect('coaches:dashboard')
    
    archived_trainees = TraineeArchive.objects.filter(trainer=request.user)
    
    stats = {
        'total_archived': archived_trainees.count(),
        'total_revenue': archived_trainees.aggregate(Sum('total_paid'))['total_paid__sum'] or 0,
        'total_attendance': archived_trainees.aggregate(Sum('total_attendance'))['total_attendance__sum'] or 0,
        'total_programs': archived_trainees.aggregate(Sum('total_programs'))['total_programs__sum'] or 0,
        'total_diet_plans': archived_trainees.aggregate(Sum('total_diet_plans'))['total_diet_plans__sum'] or 0,
    }
    
    context = {
        'stats': stats,
        'recent_archives': archived_trainees.order_by('-archive_date')[:10],
    }
    return render(request, 'coaches/archive_statistics.html', context)
