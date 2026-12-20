from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import TrainerRequest
from accounts.models import User
from coaches.models import TrainerProfile


@login_required
def become_trainer_request(request):
    """طلب تحويل المتدرب إلى مدرب"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'هذه الصفحة للمتدربين فقط')
        return redirect('users:dashboard')
    
    # التحقق من وجود طلب سابق
    existing_request = TrainerRequest.objects.filter(
        trainee=request.user,
        status='pending'
    ).first()
    
    if existing_request:
        messages.warning(request, 'لديك طلب قيد المراجعة بالفعل')
        return redirect('users:trainer_request_status')
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                trainer_request = TrainerRequest.objects.create(
                    trainee=request.user,
                    experience_years=int(request.POST.get('experience_years') or 0),
                    certifications=request.POST.get('certifications'),
                    specialty=request.POST.get('specialization'),
                    bio=request.POST.get('bio'),
                )
                
                phone = request.POST.get('phone', '')
                if phone:
                    request.user.phone = phone
                    request.user.save(update_fields=['phone'])
                
                messages.success(request, 'تم إرسال طلبك بنجاح! سيتم مراجعته قريباً')
                return redirect('users:trainer_request_status')
                
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'users/become_trainer_request.html')


@login_required
def trainer_request_status(request):
    """حالة طلب تحويل المتدرب إلى مدرب"""
    if request.user.account_type != 'trainee':
        messages.error(request, 'هذه الصفحة للمتدربين فقط')
        return redirect('users:dashboard')
    
    requests = TrainerRequest.objects.filter(trainee=request.user).order_by('-created_at')
    
    return render(request, 'users/trainer_request_status.html', {
        'requests': requests,
    })


@login_required
def trainer_request_detail(request, request_id):
    """تفاصيل طلب تحويل المتدرب إلى مدرب"""
    trainer_request = get_object_or_404(
        TrainerRequest, 
        id=request_id, 
        trainee=request.user
    )
    
    return render(request, 'users/trainer_request_detail.html', {
        'request': trainer_request,
    })


@login_required
def cancel_trainer_request(request, request_id):
    """إلغاء طلب تحويل المتدرب إلى مدرب"""
    trainer_request = get_object_or_404(
        TrainerRequest, 
        id=request_id, 
        trainee=request.user,
        status='pending'
    )
    
    if request.method == 'POST':
        trainer_request.delete()
        messages.success(request, 'تم إلغاء الطلب بنجاح')
        return redirect('users:trainer_request_status')
    
    return render(request, 'users/cancel_trainer_request.html', {
        'request': trainer_request,
    })


@login_required
def trainer_dashboard(request):
    """لوحة تحكم المدرب (للمتدربين الذين تم تحويلهم)"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    # التحقق من وجود ملف مدرب
    try:
        trainer_profile = request.user.trainer_profile
    except TrainerProfile.DoesNotExist:
        trainer_profile = TrainerProfile.objects.create(user=request.user)
    
    # إحصائيات المدرب
    from coaches.models import TraineeLink, TrainingProgram, DietPlan
    
    trainees_count = TraineeLink.objects.filter(trainer=request.user, is_active=True).count()
    programs_count = TrainingProgram.objects.filter(trainer=request.user).count()
    diet_plans_count = DietPlan.objects.filter(trainer=request.user).count()
    
    # المتدربون المرتبطون
    linked_trainees = TraineeLink.objects.filter(
        trainer=request.user,
        is_active=True
    ).select_related('trainee')
    
    # البرامج التدريبية
    programs = TrainingProgram.objects.filter(trainer=request.user)
    
    context = {
        'trainer_profile': trainer_profile,
        'trainees_count': trainees_count,
        'programs_count': programs_count,
        'diet_plans_count': diet_plans_count,
        'linked_trainees': linked_trainees,
        'programs': programs,
    }
    
    return render(request, 'users/trainer_dashboard.html', context)


@login_required
def edit_trainer_profile(request):
    """تعديل ملف المدرب الشخصي"""
    if request.user.account_type != 'trainer':
        messages.error(request, 'غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('users:dashboard')
    
    try:
        trainer_profile = request.user.trainer_profile
    except TrainerProfile.DoesNotExist:
        trainer_profile = TrainerProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        try:
            trainer_profile.bio = request.POST.get('bio', '')
            trainer_profile.specialty = request.POST.get('specialty', '')
            trainer_profile.experience_years = request.POST.get('experience_years', 0)
            trainer_profile.certifications = request.POST.get('certifications', '')
            trainer_profile.phone = request.POST.get('phone', '')
            trainer_profile.email = request.POST.get('email', '')
            trainer_profile.address = request.POST.get('address', '')
            trainer_profile.hourly_rate = request.POST.get('hourly_rate')
            trainer_profile.is_available = 'is_available' in request.POST
            trainer_profile.max_trainees = request.POST.get('max_trainees', 50)
            trainer_profile.profile_image = request.POST.get('profile_image', '')
            
            trainer_profile.save()
            
            messages.success(request, 'تم تحديث ملفك الشخصي بنجاح')
            return redirect('users:trainer_dashboard')
            
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'users/edit_trainer_profile.html', {
        'trainer_profile': trainer_profile,
    })
