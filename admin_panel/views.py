import csv

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth.hashers import make_password, identify_hasher
from django.db.models import Count, Sum, Q, Avg, Max, Min
from django.utils import timezone
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from accounts.models import User
from users.models import Subscription, Payment, Attendance, TrainerRequest
from coaches.models import TrainerProfile, TrainingProgram
from coaches.models import BodyMeasurement, Challenge, ChallengeParticipation, GymBooking, PersonalTrainingProgram
from coaches.models import GymLoyaltyPoints, GymMealPlan, GymMeal, GymReward, PerformanceEvaluation, GymUserReward
from coaches.models import Consultation, SupportTicket, TicketComment, GymAnalytics, Prediction, Equipment, MaintenanceRecord, InventoryItem
from coaches.models import GymSubscription, PaymentTransaction, Invoice, ServiceReview, TrainerReview, ChatRoom, GymChatMessage, BlogPost, TrainingVideo, EducationalArticle
from coaches.models import HealthMetric, WorkoutSession, WearableDevice, GymNotification, NotificationTemplate, SMSCampaign
from coaches.models import Recipe, NutritionPlan, Supplement, Event, EventRegistration, EventReview
from coaches.models import CustomReport, ReportSchedule, DashboardWidget, Dashboard, DataExport
from coaches.models import MarketingCampaign, LandingPage, SEOSetting, AccessLog, SecurityAlert, Permission, Role
from coaches.models import Account, JournalEntry, JournalLine, TaxRate
from dalal_project.inputs import clean_date
from .models import Announcement, SportCategory, TrainerAccountRequest, Report, AdminNotification, Review


def is_superuser(user):
    """التحقق من أن المستخدم سوبر أدمن"""
    return user.is_superuser


def is_admin_or_staff(user):
    """التحقق من أن المستخدم سوبر أدمن أو موظف"""
    return user.is_superuser or user.is_staff


@login_required
@user_passes_test(is_admin_or_staff)
def gym_accounts_list(request):
    """قائمة حسابات النوادي الرياضية"""
    gyms = User.objects.filter(account_type='gym').order_by('-created_at')
    
    context = {
        'gyms': gyms,
        'total_gyms': gyms.count(),
        'approved_gyms': gyms.filter(gym_is_approved=True).count(),
        'pending_gyms': gyms.filter(gym_is_approved=False).count(),
    }
    return render(request, 'admin_panel/gym_accounts_list.html', context)


@login_required
@user_passes_test(is_superuser)
def gym_account_create(request):
    """إنشاء حساب نادي رياضي جديد"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        
        gym_name = request.POST.get('gym_name')
        gym_address = request.POST.get('gym_address')
        gym_phone = request.POST.get('gym_phone')
        gym_license = request.POST.get('gym_license')
        gym_owner_name = request.POST.get('gym_owner_name')
        gym_capacity = request.POST.get('gym_capacity')
        gym_opening_hours = request.POST.get('gym_opening_hours')
        gym_description = request.POST.get('gym_description')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('admin_panel:gym_account_create')
        
        try:
            gym = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                account_type='gym',
                gym_name=gym_name,
                gym_address=gym_address,
                gym_phone=gym_phone,
                gym_license=gym_license,
                gym_owner_name=gym_owner_name,
                gym_capacity=gym_capacity,
                gym_opening_hours=gym_opening_hours,
                gym_description=gym_description,
                gym_is_approved=True,
                is_staff=True,
            )
            messages.success(request, f'تم إنشاء حساب النادي {gym_name} بنجاح')
            return redirect('admin_panel:gym_accounts_list')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')
    
    return render(request, 'admin_panel/gym_account_create.html')


@login_required
@user_passes_test(is_superuser)
def gym_account_detail(request, gym_id):
    """تفاصيل حساب نادي رياضي"""
    gym = get_object_or_404(User, id=gym_id, account_type='gym')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            gym.gym_is_approved = True
            gym.save()
            messages.success(request, 'تمت الموافقة على النادي')
        elif action == 'reject':
            gym.gym_is_approved = False
            gym.save()
            messages.success(request, 'تم رفض النادي')
        elif action == 'delete':
            gym.delete()
            messages.success(request, 'تم حذف النادي')
            return redirect('admin_panel:gym_accounts_list')

        return redirect('admin_panel:gym_account_detail', gym_id=gym_id)

    # جلب المديرين والمدربين والمتدربين
    managers = User.objects.filter(gym=gym, account_type='gym_manager')
    trainers = User.objects.filter(gym=gym, account_type='trainer')
    trainees = User.objects.filter(gym=gym, account_type='trainee')

    context = {
        'gym': gym,
        'managers': managers,
        'trainers': trainers,
        'trainees': trainees,
        'managers_count': managers.count(),
        'trainers_count': trainers.count(),
        'trainees_count': trainees.count(),
    }
    return render(request, 'admin_panel/gym_account_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def gym_manager_create(request, gym_id):
    """إنشاء مدير نادي"""
    gym = get_object_or_404(User, id=gym_id, account_type='gym')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('admin_panel:gym_manager_create', gym_id=gym_id)

        try:
            manager = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                account_type='gym_manager',
                full_name=full_name,
                phone=phone,
                gym=gym,
                is_staff=True,
            )
            messages.success(request, f'تم إنشاء المدير {full_name} بنجاح')
            return redirect('admin_panel:gym_account_detail', gym_id=gym_id)
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    return render(request, 'admin_panel/gym_manager_create.html', {'gym': gym})


@login_required
@user_passes_test(is_superuser)
def gym_manager_create_direct(request):
    """إنشاء مدير نادي مباشرة مع اختيار النادي"""
    gyms = User.objects.filter(account_type='gym')

    if request.method == 'POST':
        gym_id = request.POST.get('gym_id')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')

        if not gym_id:
            messages.error(request, 'يرجى اختيار النادي')
            return redirect('admin_panel:gym_manager_create_direct')

        gym = get_object_or_404(User, id=gym_id, account_type='gym')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('admin_panel:gym_manager_create_direct')

        try:
            manager = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                account_type='gym_manager',
                full_name=full_name,
                phone=phone,
                gym=gym,
                is_staff=True,
            )
            messages.success(request, f'تم إنشاء المدير {full_name} بنجاح')
            return redirect('admin_panel:gym_account_detail', gym_id=gym_id)
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    return render(request, 'admin_panel/gym_manager_create_direct.html', {'gyms': gyms})


@login_required
def gym_dashboard(request):
    """لوحة تحكم مدير النادي"""
    if request.user.account_type not in ['gym_manager', 'gym']:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')

    # إذا كان مدير نادي، جلب النادي التابع له
    if request.user.account_type == 'gym_manager':
        gym = request.user.gym
    else:
        gym = request.user

    if not gym:
        messages.error(request, 'لا يوجد نادي مرتبط بحسابك')
        return redirect('/login/')

    # جلب الإحصائيات
    managers = User.objects.filter(gym=gym, account_type='gym_manager')
    trainers = User.objects.filter(gym=gym, account_type='trainer')
    trainees = User.objects.filter(gym=gym, account_type='trainee')

    context = {
        'gym': gym,
        'managers': managers,
        'trainers': trainers,
        'trainees': trainees,
        'managers_count': managers.count(),
        'trainers_count': trainers.count(),
        'trainees_count': trainees.count(),
    }
    return render(request, 'admin_panel/gym_dashboard.html', context)


@login_required
def gym_trainer_create(request):
    """إنشاء مدرب من قبل مدير النادي"""
    if request.user.account_type not in ['gym_manager', 'gym']:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')

    if request.user.account_type == 'gym_manager':
        gym = request.user.gym
    else:
        gym = request.user

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        age = request.POST.get('age')
        weight = request.POST.get('weight')
        height = request.POST.get('height')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('admin_panel:gym_trainer_create')

        try:
            trainer = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                account_type='trainer',
                full_name=full_name,
                phone=phone,
                age=age,
                weight=weight,
                height=height,
                gym=gym,
                manager=request.user if request.user.account_type == 'gym_manager' else None,
            )
            messages.success(request, f'تم إنشاء المدرب {full_name} بنجاح')
            return redirect('admin_panel:gym_dashboard')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    return render(request, 'admin_panel/gym_trainer_create.html', {'gym': gym})


@login_required
def gym_trainee_create(request):
    """إنشاء متدرب من قبل مدير النادي أو المدرب"""
    if request.user.account_type not in ['gym_manager', 'gym', 'trainer']:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')

    if request.user.account_type == 'gym_manager':
        gym = request.user.gym
    elif request.user.account_type == 'trainer':
        gym = request.user.gym
    else:
        gym = request.user

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        age = request.POST.get('age')
        weight = request.POST.get('weight')
        height = request.POST.get('height')
        goal = request.POST.get('goal')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('admin_panel:gym_trainee_create')

        try:
            trainee = User.objects.create_user(
                username=username,
                password=password,
                email=email,
                account_type='trainee',
                full_name=full_name,
                phone=phone,
                age=age,
                weight=weight,
                height=height,
                goal=goal,
                gym=gym,
                manager=request.user if request.user.account_type == 'gym_manager' else None,
                trainer=request.user if request.user.account_type == 'trainer' else None,
            )
            messages.success(request, f'تم إنشاء المتدرب {full_name} بنجاح')
            return redirect('admin_panel:gym_dashboard')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    return render(request, 'admin_panel/gym_trainee_create.html', {'gym': gym})


@login_required
def reports_list(request):
    """قائمة التقارير"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    reports = Report.objects.filter(generated_by=request.user).order_by('-created_at')
    
    context = {
        'reports': reports,
    }
    return render(request, 'admin_panel/reports_list.html', context)


@login_required
def report_create(request):
    """إنشاء تقرير جديد"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    if request.method == 'POST':
        report_type = request.POST.get('report_type')
        title = request.POST.get('title')
        description = request.POST.get('description')
        
        report = Report.objects.create(
            report_type=report_type,
            title=title,
            description=description,
            generated_by=request.user,
            status='pending',
        )
        
        messages.success(request, 'تم إنشاء التقرير بنجاح')
        return redirect('admin_panel:reports_list')
    
    return render(request, 'admin_panel/report_create.html')


@login_required
def notifications_list(request):
    """قائمة الإشعارات"""
    notifications = AdminNotification.objects.filter(recipient=request.user).order_by('-created_at')
    
    # تحديث الإشعارات غير المقروءة
    unread_count = notifications.filter(is_read=False).count()
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
    }
    return render(request, 'admin_panel/notifications_list.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """تحديد الإشعار كمقروء"""
    notification = get_object_or_404(AdminNotification, id=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save()
    
    if notification.link:
        return redirect(notification.link)
    return redirect('admin_panel:notifications_list')


@login_required
def reviews_list(request):
    """قائمة التقييمات"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    reviews = Review.objects.all().order_by('-created_at')
    
    context = {
        'reviews': reviews,
    }
    return render(request, 'admin_panel/reviews_list.html', context)


@login_required
def review_approve(request, review_id):
    """الموافقة على تقييم"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    
    review = get_object_or_404(Review, id=review_id)
    review.is_approved = True
    review.save()
    
    messages.success(request, 'تمت الموافقة على التقييم')
    return redirect('admin_panel:reviews_list')


@login_required
def gym_training_programs_list(request):
    """قائمة البرامج التدريبية"""
    programs = PersonalTrainingProgram.objects.filter(trainer__gym=request.user.gym if request.user.account_type == 'gym_manager' else request.user).order_by('-created_at')
    
    context = {
        'programs': programs,
    }
    return render(request, 'admin_panel/gym_training_programs_list.html', context)


@login_required
def gym_bookings_list(request):
    """قائمة الحجوزات"""
    if getattr(request.user, 'account_type', None) not in ('gym', 'gym_manager', 'trainer'):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    bookings = GymBooking.objects.filter(trainer__gym=request.user.gym if request.user.account_type == 'gym_manager' else request.user).order_by('-date', '-time')
    
    context = {
        'bookings': bookings,
    }
    return render(request, 'admin_panel/gym_bookings_list.html', context)


@login_required
def gym_body_measurements_list(request):
    """قائمة قياسات الجسم"""
    if getattr(request.user, 'account_type', None) not in ('gym', 'gym_manager', 'trainee'):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    measurements = BodyMeasurement.objects.filter(trainee__gym=request.user.gym if request.user.account_type == 'gym_manager' else request.user).order_by('-date')
    
    context = {
        'measurements': measurements,
    }
    return render(request, 'admin_panel/gym_body_measurements_list.html', context)


@login_required
def gym_challenges_list(request):
    """قائمة التحديات"""
    if getattr(request.user, 'account_type', None) not in ('gym', 'gym_manager', 'trainer', 'trainee'):
        messages.error(request, 'ليس لديك صلاحية للوصول إلى هذه الصفحة')
        return redirect('/login/')
    challenges = Challenge.objects.filter(created_by=request.user if request.user.account_type in ['gym_manager', 'gym'] else None).order_by('-start_date')
    
    context = {
        'challenges': challenges,
    }
    return render(request, 'admin_panel/gym_challenges_list.html', context)


@login_required
def gym_performance_evaluations_list(request):
    """قائمة تقييمات الأداء"""
    evaluations = PerformanceEvaluation.objects.all().order_by('-date')
    
    context = {
        'evaluations': evaluations,
    }
    return render(request, 'admin_panel/gym_performance_evaluations_list.html', context)


@login_required
def gym_loyalty_points_list(request):
    """قائمة نقاط الولاء"""
    loyalty_points = GymLoyaltyPoints.objects.all().order_by('-earned_at')
    
    context = {
        'loyalty_points': loyalty_points,
    }
    return render(request, 'admin_panel/gym_loyalty_points_list.html', context)


@login_required
def gym_meal_plans_list(request):
    """قائمة خطط الوجبات"""
    meal_plans = GymMealPlan.objects.all().order_by('-created_at')

    context = {
        'meal_plans': meal_plans,
    }
    return render(request, 'admin_panel/gym_meal_plans_list.html', context)


@login_required
def gym_consultations_list(request):
    """قائمة الاستشارات"""
    consultations = Consultation.objects.all().order_by('-scheduled_date')

    context = {
        'consultations': consultations,
    }
    return render(request, 'admin_panel/gym_consultations_list.html', context)


@login_required
def gym_support_tickets_list(request):
    """قائمة تذاكر الدعم"""
    tickets = SupportTicket.objects.all().order_by('-created_at')

    context = {
        'tickets': tickets,
    }
    return render(request, 'admin_panel/gym_support_tickets_list.html', context)


@login_required
def gym_analytics_list(request):
    """قائمة التحليلات الذكية"""
    analytics = GymAnalytics.objects.all().order_by('-date')

    context = {
        'analytics': analytics,
    }
    return render(request, 'admin_panel/gym_analytics_list.html', context)


@login_required
def gym_equipment_list(request):
    """قائمة المعدات"""
    equipment = Equipment.objects.all().order_by('category', 'name')

    context = {
        'equipment': equipment,
    }
    return render(request, 'admin_panel/gym_equipment_list.html', context)


@login_required
def gym_inventory_list(request):
    """قائمة المخزون"""
    inventory = InventoryItem.objects.all().order_by('category', 'name')

    context = {
        'inventory': inventory,
    }
    return render(request, 'admin_panel/gym_inventory_list.html', context)


@login_required
def gym_subscriptions_list(request):
    """قائمة اشتراكات النادي"""
    subscriptions = GymSubscription.objects.all().order_by('-created_at')

    context = {
        'subscriptions': subscriptions,
    }
    return render(request, 'admin_panel/gym_subscriptions_list.html', context)


@login_required
def gym_transactions_list(request):
    """قائمة معاملات الدفع"""
    transactions = PaymentTransaction.objects.all().order_by('-created_at')

    context = {
        'transactions': transactions,
    }
    return render(request, 'admin_panel/gym_transactions_list.html', context)


@login_required
def gym_invoices_list(request):
    """قائمة الفواتير"""
    invoices = Invoice.objects.all().order_by('-issue_date')

    context = {
        'invoices': invoices,
    }
    return render(request, 'admin_panel/gym_invoices_list.html', context)


@login_required
def gym_service_reviews_list(request):
    """قائمة تقييمات الخدمات"""
    reviews = ServiceReview.objects.all().order_by('-created_at')

    context = {
        'reviews': reviews,
    }
    return render(request, 'admin_panel/gym_service_reviews_list.html', context)


@login_required
def gym_trainer_reviews_list(request):
    """قائمة تقييمات المدربين"""
    reviews = TrainerReview.objects.all().order_by('-created_at')

    context = {
        'reviews': reviews,
    }
    return render(request, 'admin_panel/gym_trainer_reviews_list.html', context)


@login_required
def gym_chat_rooms_list(request):
    """قائمة غرف الدردشة"""
    rooms = ChatRoom.objects.all().order_by('-updated_at')

    context = {
        'rooms': rooms,
    }
    return render(request, 'admin_panel/gym_chat_rooms_list.html', context)


@login_required
def gym_blog_posts_list(request):
    """قائمة المقالات"""
    posts = BlogPost.objects.all().order_by('-published_at', '-created_at')

    context = {
        'posts': posts,
    }
    return render(request, 'admin_panel/gym_blog_posts_list.html', context)


@login_required
def gym_training_videos_list(request):
    """قائمة فيديوهات التدريب"""
    videos = TrainingVideo.objects.all().order_by('-published_at', '-created_at')

    context = {
        'videos': videos,
    }
    return render(request, 'admin_panel/gym_training_videos_list.html', context)


@login_required
def gym_educational_articles_list(request):
    """قائمة المقالات التعليمية"""
    articles = EducationalArticle.objects.all().order_by('-created_at')

    context = {
        'articles': articles,
    }
    return render(request, 'admin_panel/gym_educational_articles_list.html', context)


@login_required
def gym_health_metrics_list(request):
    """قائمة مقاييس الصحة"""
    metrics = HealthMetric.objects.all().order_by('-date')

    context = {
        'metrics': metrics,
    }
    return render(request, 'admin_panel/gym_health_metrics_list.html', context)


@login_required
def gym_workout_sessions_list(request):
    """قائمة جلسات التمرين"""
    sessions = WorkoutSession.objects.all().order_by('-date', '-start_time')

    context = {
        'sessions': sessions,
    }
    return render(request, 'admin_panel/gym_workout_sessions_list.html', context)


@login_required
def gym_wearable_devices_list(request):
    """قائمة الأجهزة القابلة للارتداء"""
    devices = WearableDevice.objects.all().order_by('-created_at')

    context = {
        'devices': devices,
    }
    return render(request, 'admin_panel/gym_wearable_devices_list.html', context)


@login_required
def gym_notifications_list(request):
    """قائمة إشعارات النادي"""
    notifications = GymNotification.objects.all().order_by('-created_at')

    context = {
        'notifications': notifications,
    }
    return render(request, 'admin_panel/gym_notifications_list.html', context)


@login_required
def gym_sms_campaigns_list(request):
    """قائمة حملات الرسائل النصية"""
    campaigns = SMSCampaign.objects.all().order_by('-created_at')

    context = {
        'campaigns': campaigns,
    }
    return render(request, 'admin_panel/gym_sms_campaigns_list.html', context)


@login_required
def gym_recipes_list(request):
    """قائمة الوصفات"""
    recipes = Recipe.objects.all().order_by('-created_at')

    context = {
        'recipes': recipes,
    }
    return render(request, 'admin_panel/gym_recipes_list.html', context)


@login_required
def gym_nutrition_plans_list(request):
    """قائمة خطط التغذية"""
    plans = NutritionPlan.objects.all().order_by('-created_at')

    context = {
        'plans': plans,
    }
    return render(request, 'admin_panel/gym_nutrition_plans_list.html', context)


@login_required
def gym_supplements_list(request):
    """قائمة المكملات الغذائية"""
    supplements = Supplement.objects.all().order_by('-created_at')

    context = {
        'supplements': supplements,
    }
    return render(request, 'admin_panel/gym_supplements_list.html', context)


@login_required
def gym_events_list(request):
    """قائمة الأحداث"""
    events = Event.objects.all().order_by('-start_date')

    context = {
        'events': events,
    }
    return render(request, 'admin_panel/gym_events_list.html', context)


@login_required
def gym_event_registrations_list(request):
    """قائمة تسجيلات الأحداث"""
    registrations = EventRegistration.objects.all().order_by('-registration_date')

    context = {
        'registrations': registrations,
    }
    return render(request, 'admin_panel/gym_event_registrations_list.html', context)


@login_required
def gym_custom_reports_list(request):
    """قائمة التقارير المخصصة"""
    reports = CustomReport.objects.all().order_by('-created_at')

    context = {
        'reports': reports,
    }
    return render(request, 'admin_panel/gym_custom_reports_list.html', context)


@login_required
def gym_report_schedules_list(request):
    """قائمة جدولات التقارير"""
    schedules = ReportSchedule.objects.all().order_by('-scheduled_at')

    context = {
        'schedules': schedules,
    }
    return render(request, 'admin_panel/gym_report_schedules_list.html', context)


@login_required
def gym_dashboard_widgets_list(request):
    """قائمة أدوات لوحة المعلومات"""
    widgets = DashboardWidget.objects.all().order_by('position_y', 'position_x')

    context = {
        'widgets': widgets,
    }
    return render(request, 'admin_panel/gym_dashboard_widgets_list.html', context)


@login_required
def gym_dashboards_list(request):
    """قائمة لوحات المعلومات"""
    dashboards = Dashboard.objects.all().order_by('-created_at')

    context = {
        'dashboards': dashboards,
    }
    return render(request, 'admin_panel/gym_dashboards_list.html', context)


@login_required
def gym_data_exports_list(request):
    """قائمة تصديرات البيانات"""
    exports = DataExport.objects.all().order_by('-created_at')

    context = {
        'exports': exports,
    }
    return render(request, 'admin_panel/gym_data_exports_list.html', context)


@login_required
def gym_marketing_campaigns_list(request):
    """قائمة حملات التسويق"""
    campaigns = MarketingCampaign.objects.all().order_by('-created_at')

    context = {
        'campaigns': campaigns,
    }
    return render(request, 'admin_panel/gym_marketing_campaigns_list.html', context)


@login_required
def gym_landing_pages_list(request):
    """قائمة صفحات الهبوط"""
    pages = LandingPage.objects.all().order_by('-created_at')

    context = {
        'pages': pages,
    }
    return render(request, 'admin_panel/gym_landing_pages_list.html', context)


@login_required
def gym_access_logs_list(request):
    """قائمة سجلات الوصول"""
    logs = AccessLog.objects.all().order_by('-timestamp')[:100]

    context = {
        'logs': logs,
    }
    return render(request, 'admin_panel/gym_access_logs_list.html', context)


@login_required
def gym_security_alerts_list(request):
    """قائمة تنبيهات الأمان"""
    alerts = SecurityAlert.objects.all().order_by('-created_at')

    context = {
        'alerts': alerts,
    }
    return render(request, 'admin_panel/gym_security_alerts_list.html', context)


@login_required
def gym_accounts_list(request):
    """قائمة الحسابات المحاسبية"""
    accounts = Account.objects.all().order_by('account_code')

    context = {
        'accounts': accounts,
    }
    return render(request, 'admin_panel/gym_accounts_list.html', context)


@login_required
def gym_journal_entries_list(request):
    """قائمة القيود المحاسبية"""
    entries = JournalEntry.objects.all().order_by('-entry_date', '-entry_number')

    context = {
        'entries': entries,
    }
    return render(request, 'admin_panel/gym_journal_entries_list.html', context)


@login_required
def gym_tax_rates_list(request):
    """قائمة معدلات الضرائب"""
    tax_rates = TaxRate.objects.all().order_by('-effective_from')

    context = {
        'tax_rates': tax_rates,
    }
    return render(request, 'admin_panel/gym_tax_rates_list.html', context)


def csv_response(filename, header, rows):
    """استجابة CSV مع BOM لدعم العربية في Excel"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response


@login_required
@user_passes_test(is_superuser)
def dashboard(request):
    """لوحة التحكم الرئيسية للسوبر أدمن"""
    today = timezone.now().date()
    this_month = timezone.now().replace(day=1)

    # كل إحصائيات المستخدمين باستعلام واحد بدل count() لكل رقم
    user_stats = User.objects.aggregate(
        total=Count('id'),
        trainees=Count('id', filter=Q(account_type='trainee')),
        trainers=Count('id', filter=Q(account_type='trainer')),
        gym_managers=Count('id', filter=Q(account_type='gym_manager')),
        gyms=Count('id', filter=Q(account_type='gym')),
        active=Count('id', filter=Q(is_active=True)),
    )

    sub_stats = Subscription.objects.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(is_active=True)),
        expired=Count('id', filter=Q(end_date__lt=today)),
    )

    revenue_stats = Payment.objects.aggregate(
        total=Sum('amount'),
        this_month=Sum('amount', filter=Q(payment_date__gte=this_month)),
    )

    today_attendance = Attendance.objects.filter(date=today).count()
    pending_trainer_requests = TrainerRequest.objects.filter(status='pending').count()

    # إحصائيات الحضور الذكي
    from users.models import BiometricAttendanceRecord, AttendanceDevice
    today_biometric_attendance = BiometricAttendanceRecord.objects.filter(
        created_at__date=today
    ).count()
    active_devices = AttendanceDevice.objects.filter(status='active').count()

    # إحصائيات النوادي الرياضية
    approved_gyms = User.objects.filter(account_type='gym', gym_is_approved=True).count()
    pending_gyms = User.objects.filter(account_type='gym', gym_is_approved=False).count()

    # آخر المستخدمين المسجلين
    recent_users = User.objects.order_by('-created_at')[:10]

    # آخر المدفوعات
    recent_payments = Payment.objects.select_related('trainee').order_by('-payment_date')[:10]

    # الإعلانات النشطة
    announcements = Announcement.objects.filter(is_active=True).order_by('-created_at')[:5]

    # النوادي الأخيرة
    recent_gyms = User.objects.filter(account_type='gym').order_by('-created_at')[:5]

    # إحصائيات الأنشطة الرياضية: تعداد واحد لكل الفئات بدل استعلام لكل فئة
    sport_categories = SportCategory.objects.filter(is_active=True)
    counts_by_category = dict(
        User.objects.filter(sport_category__in=sport_categories)
        .values_list('sport_category_id')
        .order_by()
        .annotate(users_count=Count('id'))
    )
    sport_stats = [
        {'category': category, 'users_count': counts_by_category[category.id]}
        for category in sport_categories
        if counts_by_category.get(category.id, 0) > 0
    ]

    context = {
        'total_users': user_stats['total'],
        'total_trainees': user_stats['trainees'],
        'total_trainers': user_stats['trainers'],
        'total_gym_managers': user_stats['gym_managers'],
        'total_gyms': user_stats['gyms'],
        'approved_gyms': approved_gyms,
        'pending_gyms': pending_gyms,
        'active_users': user_stats['active'],
        'total_subscriptions': sub_stats['total'],
        'active_subscriptions': sub_stats['active'],
        'expired_subscriptions': sub_stats['expired'],
        'monthly_revenue': revenue_stats['this_month'] or 0,
        'total_revenue': revenue_stats['total'] or 0,
        'today_attendance': today_attendance,
        'today_biometric_attendance': today_biometric_attendance,
        'active_devices': active_devices,
        'pending_trainer_requests': pending_trainer_requests,
        'recent_users': recent_users,
        'recent_payments': recent_payments,
        'announcements': announcements,
        'recent_gyms': recent_gyms,
        'sport_stats': sport_stats,
    }

    return render(request, 'admin_panel/dashboard.html', context)


@login_required
@user_passes_test(is_superuser)
def users_list(request):
    """قائمة المستخدمين"""
    search = request.GET.get('search', '')
    account_type = request.GET.get('account_type', '')
    is_active = request.GET.get('is_active', '')
    sport_category = request.GET.get('sport_category', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    governorate = request.GET.get('governorate', '')

    users = User.objects.all()

    # البحث المتقدم
    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(full_name__icontains=search)
        )

    # فلترة نوع الحساب
    if account_type:
        users = users.filter(account_type=account_type)

    # فلترة الحالة
    if is_active:
        users = users.filter(is_active=(is_active == 'true'))

    # فلترة النشاط الرياضي
    if sport_category.isdigit():
        users = users.filter(sport_category_id=sport_category)

    # فلترة حسب المحافظة
    if governorate:
        users = users.filter(governorate=governorate)

    # فلترة حسب التاريخ
    if date_from:
        users = users.filter(created_at__gte=date_from)
    if date_to:
        users = users.filter(created_at__lte=date_to)

    users = users.order_by('-created_at')

    if request.GET.get('export') == 'csv':
        rows = [
            [
                u.username, u.get_full_name() or '', u.email or '',
                u.get_account_type_display(), u.get_status_display() if hasattr(u, 'get_status_display') else ('نشط' if u.is_active else 'غير نشط'),
                u.created_at.strftime('%Y-%m-%d'),
            ]
            for u in users
        ]
        return csv_response('users.csv', ['اسم المستخدم', 'الاسم الكامل', 'البريد', 'نوع الحساب', 'الحالة', 'تاريخ التسجيل'], rows)

    sport_categories = SportCategory.objects.filter(is_active=True)

    context = {
        'users': users,
        'search': search,
        'account_type': account_type,
        'is_active': is_active,
        'sport_category': sport_category,
        'sport_categories': sport_categories,
    }

    return render(request, 'admin_panel/users_list.html', context)


@login_required
@user_passes_test(is_superuser)
def user_detail(request, user_id):
    """تفاصيل المستخدم"""
    user = get_object_or_404(User, id=user_id)

    # معلومات إضافية حسب نوع الحساب
    subscriptions = []
    if user.account_type == 'trainee':
        subscriptions = Subscription.objects.filter(trainee=user).order_by('-created_at')

    trainer_profile = None
    if user.account_type == 'trainer':
        trainer_profile = TrainerProfile.objects.filter(user=user).first()

    context = {
        'user': user,
        'subscriptions': subscriptions,
        'trainer_profile': trainer_profile,
    }

    return render(request, 'admin_panel/user_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def subscriptions_list(request):
    """قائمة الاشتراكات"""
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    plan_type = request.GET.get('plan_type', '')

    subscriptions = Subscription.objects.select_related('trainee').all()

    if search:
        subscriptions = subscriptions.filter(
            Q(trainee__username__icontains=search) |
            Q(trainee__email__icontains=search)
        )

    if status:
        if status == 'active':
            subscriptions = subscriptions.filter(is_active=True)
        elif status == 'expired':
            subscriptions = subscriptions.filter(end_date__lt=timezone.now().date())
        elif status == 'unpaid':
            subscriptions = subscriptions.filter(is_paid=False)

    if plan_type:
        subscriptions = subscriptions.filter(plan_type=plan_type)

    subscriptions = subscriptions.order_by('-created_at')

    if request.GET.get('export') == 'csv':
        rows = [
            [
                s.trainee.username, s.get_plan_type_display(),
                s.start_date.strftime('%Y-%m-%d'),
                s.end_date.strftime('%Y-%m-%d') if s.end_date else '',
                s.price, 'نعم' if s.is_paid else 'لا',
                'نشط' if s.is_active else 'غير نشط',
            ]
            for s in subscriptions
        ]
        return csv_response('subscriptions.csv', ['المتدرب', 'الخطة', 'البداية', 'النهاية', 'السعر', 'مدفوع', 'الحالة'], rows)

    context = {
        'subscriptions': subscriptions,
        'search': search,
        'status': status,
        'plan_type': plan_type,
    }

    return render(request, 'admin_panel/subscriptions_list.html', context)


@login_required
@user_passes_test(is_superuser)
def financial_report(request):
    """التقرير المالي"""
    # فلاتر التاريخ
    date_from, date_from_error = clean_date(request.GET.get('date_from'), 'تاريخ البداية', allow_empty=True)
    date_to, date_to_error = clean_date(request.GET.get('date_to'), 'تاريخ النهاية', allow_empty=True)
    for error in (date_from_error, date_to_error):
        if error:
            messages.error(request, f'{error}، المطلوب YYYY-MM-DD')

    payments = Payment.objects.select_related('trainee').all()
    if date_from:
        payments = payments.filter(payment_date__date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__date__lte=date_to)

    # حساب الإحصائيات
    totals = payments.aggregate(total=Sum('amount'), count=Count('id'))
    total_revenue = totals['total'] or 0
    total_payments = totals['count']

    # الإيرادات حسب طريقة الدفع
    payment_methods = payments.values('payment_method').annotate(
        total=Sum('amount'),
        count=Count('id')
    )

    if request.GET.get('export') == 'csv':
        rows = [
            [
                p.trainee.username, p.amount,
                p.payment_date.strftime('%Y-%m-%d %H:%M'),
                p.get_payment_method_display(),
                p.received_by.username if p.received_by else '',
                p.notes or '',
            ]
            for p in payments.order_by('-payment_date')
        ]
        return csv_response('financial_report.csv', ['المتدرب', 'المبلغ', 'التاريخ', 'طريقة الدفع', 'استلم بواسطة', 'ملاحظات'], rows)

    # الإيرادات اليومية للآخر 30 يوم
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_revenue = []
    for i in range(30):
        date = timezone.now().date() - timedelta(days=i)
        daily_total = payments.filter(payment_date__date=date).aggregate(
            total=Sum('amount')
        )['total'] or 0
        daily_revenue.append({
            'date': date.strftime('%Y-%m-%d'),
            'total': daily_total,
        })

    context = {
        'payments': payments.order_by('-payment_date')[:50],
        'total_revenue': total_revenue,
        'total_payments': total_payments,
        'average_payment': (total_revenue / total_payments) if total_payments else 0,
        'payment_methods': payment_methods,
        'daily_revenue': daily_revenue,
        'date_from': date_from,
        'date_to': date_to,
    }

    return render(request, 'admin_panel/financial_report.html', context)


@login_required
@user_passes_test(is_superuser)
def loyalty_points_list(request):
    """قائمة نقاط الولاء"""
    search = request.GET.get('search', '')
    tier = request.GET.get('tier', '')

    loyalties = LoyaltyPoints.objects.select_related('user').all()

    if search:
        loyalties = loyalties.filter(user__username__icontains=search)

    if tier:
        loyalties = loyalties.filter(tier=tier)

    loyalties = loyalties.order_by('-points')

    context = {
        'loyalties': loyalties,
        'search': search,
        'tier': tier,
    }

    return render(request, 'admin_panel/loyalty_points_list.html', context)


@login_required
@user_passes_test(is_superuser)
def loyalty_points_detail(request, user_id):
    """تفاصيل نقاط الولاء للمستخدم"""
    loyalty = get_object_or_404(LoyaltyPoints, user_id=user_id)
    transactions = loyalty.transactions.all()[:20]

    context = {
        'loyalty': loyalty,
        'transactions': transactions,
    }

    return render(request, 'admin_panel/loyalty_points_detail.html', context)


@login_required
@user_passes_test(is_superuser)
def rewards_list(request):
    """قائمة المكافآت"""
    rewards = Reward.objects.all()

    context = {
        'rewards': rewards,
    }

    return render(request, 'admin_panel/rewards_list.html', context)


@login_required
@user_passes_test(is_superuser)
def reward_create(request):
    """إنشاء مكافأة جديدة"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        points_required = request.POST.get('points_required')
        reward_type = request.POST.get('reward_type')
        discount_percentage = request.POST.get('discount_percentage')
        image = request.POST.get('image')

        Reward.objects.create(
            name=name,
            description=description,
            points_required=points_required,
            reward_type=reward_type,
            discount_percentage=discount_percentage if discount_percentage else None,
            image=image if image else None,
        )

        messages.success(request, 'تم إنشاء المكافأة بنجاح')
        return redirect('admin_panel:rewards_list')

    return render(request, 'admin_panel/reward_form.html')


@login_required
@user_passes_test(is_superuser)
def advanced_statistics(request):
    """صفحة إحصائيات متقدمة"""
    from django.db.models import Avg, Max, Min, StdDev
    from datetime import datetime, timedelta

    today = timezone.now().date()
    this_month = timezone.now().replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    this_year = timezone.now().replace(month=1, day=1)

    # إحصائيات المستخدمين المتقدمة
    user_age_stats = User.objects.aggregate(
        avg_age=Avg('age'),
        max_age=Max('age'),
        min_age=Min('age')
    )

    user_weight_stats = User.objects.aggregate(
        avg_weight=Avg('weight'),
        max_weight=Max('weight'),
        min_weight=Min('weight')
    )

    # إحصائيات الحضور الشهرية
    monthly_attendance = Attendance.objects.filter(
        date__gte=this_month
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date')

    # إحصائيات الاشتراكات الشهرية
    monthly_subscriptions = Subscription.objects.filter(
        start_date__gte=this_month
    ).values('start_date').annotate(
        count=Count('id')
    ).order_by('start_date')

    # إحصائيات الإيرادات الشهرية
    monthly_revenue = Payment.objects.filter(
        payment_date__gte=this_month
    ).values('payment_date').annotate(
        total=Sum('amount')
    ).order_by('payment_date')

    # أفضل 5 متدربين بالحضور
    top_attendees = User.objects.filter(
        account_type='trainee'
    ).annotate(
        attendance_count=Count('attendances')
    ).order_by('-attendance_count')[:5]

    # أفضل 5 مدربين بالتقييم
    top_trainers = TrainerProfile.objects.filter(
        rating__gt=0
    ).order_by('-rating')[:5]

    # الأنشطة الرياضية الأكثر شعبية
    popular_sports = SportCategory.objects.annotate(
        user_count=Count('users')
    ).order_by('-user_count')[:5]

    # إحصائيات الأداء
    avg_payment_amount = Payment.objects.aggregate(
        avg=Avg('amount')
    )['avg'] or 0

    total_active_subscriptions = Subscription.objects.filter(
        is_active=True
    ).count()

    context = {
        'user_age_stats': user_age_stats,
        'user_weight_stats': user_weight_stats,
        'monthly_attendance': list(monthly_attendance),
        'monthly_subscriptions': list(monthly_subscriptions),
        'monthly_revenue': list(monthly_revenue),
        'top_attendees': top_attendees,
        'top_trainers': top_trainers,
        'popular_sports': popular_sports,
        'avg_payment_amount': avg_payment_amount,
        'total_active_subscriptions': total_active_subscriptions,
        'this_month': this_month,
        'last_month': last_month,
    }

    return render(request, 'admin_panel/advanced_statistics.html', context)


@login_required
@user_passes_test(is_superuser)
def trainer_requests(request):
    """إدارة طلبات المدربين"""
    status = request.GET.get('status', 'pending')

    requests = TrainerRequest.objects.select_related('trainee').all()

    if status:
        requests = requests.filter(status=status)

    requests = requests.order_by('-created_at')

    context = {
        'requests': requests,
        'status': status,
    }

    return render(request, 'admin_panel/trainer_requests.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def approve_trainer_request(request, request_id):
    """قبول طلب المدرب"""
    trainer_request = get_object_or_404(TrainerRequest, id=request_id)

    if trainer_request.status != 'pending':
        messages.warning(request, 'هذا الطلب تم معالجته مسبقاً')
        return redirect('admin_panel:trainer_requests')

    # تحويل المستخدم إلى مدرب
    user = trainer_request.trainee
    if user is None:
        messages.error(request, 'هذا الطلب غير مرتبط بحساب مستخدم')
        return redirect('admin_panel:trainer_requests')

    user.account_type = 'trainer'
    user.save()

    # إنشاء ملف المدرب
    TrainerProfile.objects.create(
        user=user,
        specialty=trainer_request.specialty,
        experience_years=trainer_request.experience_years,
        bio=trainer_request.bio
    )

    # تحديث حالة الطلب
    trainer_request.status = 'approved'
    trainer_request.save()

    from users.utils import create_notification
    create_notification(
        user,
        'قبول طلب التحول إلى مدرب',
        'تم قبول طلبك وتم تحويل حسابك إلى مدرب، يمكنك الآن استخدام لوحة المدرب',
        'system',
        dedupe_minutes=None,
    )

    messages.success(request, f'تم قبول الطلب وتحويل {user.username} إلى مدرب')
    return redirect('admin_panel:trainer_requests')


@login_required
@user_passes_test(is_superuser)
@require_POST
def reject_trainer_request(request, request_id):
    """رفض طلب المدرب"""
    trainer_request = get_object_or_404(TrainerRequest, id=request_id)

    if trainer_request.status != 'pending':
        messages.warning(request, 'هذا الطلب تم معالجته مسبقاً')
        return redirect('admin_panel:trainer_requests')

    trainer_request.status = 'rejected'
    trainer_request.save()

    if trainer_request.trainee_id:
        from users.utils import create_notification
        create_notification(
            trainer_request.trainee,
            'رفض طلب التحول إلى مدرب',
            'عذراً، تم رفض طلبك للتحول إلى مدرب. يمكنك تقديم طلب جديد لاحقاً',
            'system',
            dedupe_minutes=None,
        )

    messages.success(request, 'تم رفض الطلب')
    return redirect('admin_panel:trainer_requests')


@login_required
@user_passes_test(is_superuser)
def announcements_list(request):
    """قائمة الإعلانات"""
    announcements = Announcement.objects.all().order_by('-created_at')

    context = {
        'announcements': announcements,
    }

    return render(request, 'admin_panel/announcements_list.html', context)


@login_required
@user_passes_test(is_superuser)
def announcement_create(request):
    """إنشاء إعلان جديد"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        target_audience = request.POST.get('target_audience', 'all')

        Announcement.objects.create(
            title=title,
            content=content,
            target_audience=target_audience,
            is_active=request.POST.get('is_active') == 'on'
        )

        messages.success(request, 'تم إنشاء الإعلان بنجاح')
        return redirect('admin_panel:announcements_list')

    return render(request, 'admin_panel/announcement_form.html')


@login_required
@user_passes_test(is_superuser)
def announcement_edit(request, announcement_id):
    """تعديل إعلان"""
    announcement = get_object_or_404(Announcement, id=announcement_id)

    if request.method == 'POST':
        announcement.title = request.POST.get('title')
        announcement.content = request.POST.get('content')
        announcement.target_audience = request.POST.get('target_audience', 'all')
        announcement.is_active = request.POST.get('is_active') == 'on'
        announcement.save()

        messages.success(request, 'تم تحديث الإعلان بنجاح')
        return redirect('admin_panel:announcements_list')

    context = {
        'announcement': announcement,
    }

    return render(request, 'admin_panel/announcement_form.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def announcement_delete(request, announcement_id):
    """حذف إعلان"""
    announcement = get_object_or_404(Announcement, id=announcement_id)
    announcement.delete()

    messages.success(request, 'تم حذف الإعلان بنجاح')
    return redirect('admin_panel:announcements_list')


@login_required
@user_passes_test(is_superuser)
def statistics_api(request):
    """API للحصول على إحصائيات للرسوم البيانية"""
    try:
        days = int(request.GET.get('days', 30))
    except (TypeError, ValueError):
        days = 30
    days = max(1, min(days, 365))

    # الإيرادات اليومية
    daily_revenue = []
    for i in range(days):
        date = timezone.now().date() - timedelta(days=i)
        total = Payment.objects.filter(payment_date__date=date).aggregate(
            total=Sum('amount')
        )['total'] or 0
        daily_revenue.append({
            'date': date.strftime('%Y-%m-%d'),
            'total': float(total),
        })

    # الاشتراكات الجديدة
    daily_subscriptions = []
    for i in range(days):
        date = timezone.now().date() - timedelta(days=i)
        count = Subscription.objects.filter(created_at__date=date).count()
        daily_subscriptions.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': count,
        })

    return JsonResponse({
        'daily_revenue': daily_revenue,
        'daily_subscriptions': daily_subscriptions,
    })


@csrf_exempt
def trainer_account_request(request):
    """استقبال طلب إنشاء حساب مدرب"""
    if request.method == 'POST':
        try:
            # استخراج البيانات من النموذج
            full_name = request.POST.get('full_name')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            username = request.POST.get('username')
            password = request.POST.get('password')
            sport_category_id = request.POST.get('sport_category')
            experience_years = request.POST.get('experience_years', 0)
            specialty = request.POST.get('specialty')
            bio = request.POST.get('bio')
            certifications = request.POST.get('certifications', '')

            # التحقق من أن اسم المستخدم غير مستخدم
            if User.objects.filter(username=username).exists():
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'اسم المستخدم مستخدم بالفعل'})
                else:
                    messages.error(request, 'اسم المستخدم مستخدم بالفعل')
                    return redirect('admin_panel:trainer_account_request_page')

            # إنشاء الطلب — تُخزن كلمة المرور مشفرة ولا تُحفظ كنص صريح
            trainer_request = TrainerAccountRequest.objects.create(
                full_name=full_name,
                email=email,
                phone=phone,
                username=username,
                password=make_password(password),
                sport_category_id=sport_category_id if sport_category_id else None,
                experience_years=experience_years,
                specialty=specialty,
                bio=bio,
                certifications=certifications,
                status='pending'
            )

            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            else:
                messages.success(request, 'تم إرسال طلبك بنجاح! سيتم مراجعته من قبل الإدارة.')
                return redirect('admin_panel:trainer_account_request_page')

        except Exception as e:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': str(e)})
            else:
                messages.error(request, f'حدث خطأ: {str(e)}')
                return redirect('admin_panel:trainer_account_request_page')

    return JsonResponse({'success': False, 'error': 'طلب غير صالح'})


def trainer_account_request_page(request):
    """صفحة طلب إنشاء حساب مدرب"""
    sport_categories = SportCategory.objects.filter(is_active=True)

    context = {
        'sport_categories': sport_categories,
    }

    return render(request, 'admin_panel/trainer_account_request_page.html', context)


def announcements_page(request):
    """صفحة الإعلانات"""
    announcements = Announcement.objects.filter(is_active=True).order_by('-created_at')

    context = {
        'announcements': announcements,
    }

    return render(request, 'admin_panel/announcements_page.html', context)


@login_required
@user_passes_test(is_superuser)
def trainer_account_requests_list(request):
    """قائمة طلبات إنشاء حسابات المدربين"""
    status = request.GET.get('status', 'pending')

    requests = TrainerAccountRequest.objects.all()

    if status:
        requests = requests.filter(status=status)

    requests = requests.order_by('-created_at')

    context = {
        'requests': requests,
        'status': status,
    }

    return render(request, 'admin_panel/trainer_account_requests_list.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def approve_trainer_account_request(request, request_id):
    """قبول طلب إنشاء حساب مدرب"""
    trainer_request = get_object_or_404(TrainerAccountRequest, id=request_id)

    if trainer_request.status != 'pending':
        messages.warning(request, 'هذا الطلب تم معالجته مسبقاً')
        return redirect('admin_panel:trainer_account_requests_list')

    try:
        # الطلبات القديمة كانت تخزن كلمة المرور كنص صريح — نحوّلها إلى hash
        # قبل الاستخدام، والطلبات الجديدة مخزنة مشفرة بالفعل.
        try:
            identify_hasher(trainer_request.password)
            hashed_password = trainer_request.password
        except ValueError:
            hashed_password = make_password(trainer_request.password)

        # إنشاء المستخدم
        user = User.objects.create_user(
            username=trainer_request.username,
            email=trainer_request.email,
            password=None,
            full_name=trainer_request.full_name,
            phone=trainer_request.phone,
            account_type='trainer',
            sport_category=trainer_request.sport_category
        )
        user.password = hashed_password
        user.save(update_fields=['password'])

        # إنشاء ملف المدرب
        TrainerProfile.objects.create(
            user=user,
            specialty=trainer_request.specialty,
            experience_years=trainer_request.experience_years,
            bio=trainer_request.bio,
            certifications=trainer_request.certifications
        )

        # تحديث حالة الطلب وحذف كلمة المرور المخزنة بعد استخدامها
        trainer_request.status = 'approved'
        trainer_request.password = ''
        trainer_request.processed_by = request.user
        trainer_request.save(update_fields=['status', 'password', 'processed_by', 'updated_at'])

        messages.success(request, f'تم قبول الطلب وإنشاء حساب للمستخدم {user.username}')
    except Exception as e:
        messages.error(request, f'حدث خطأ: {str(e)}')

    return redirect('admin_panel:trainer_account_requests_list')


@login_required
@user_passes_test(is_superuser)
def reject_trainer_account_request(request, request_id):
    """رفض طلب إنشاء حساب مدرب"""
    trainer_request = get_object_or_404(TrainerAccountRequest, id=request_id)

    if trainer_request.status != 'pending':
        messages.warning(request, 'هذا الطلب تم معالجته مسبقاً')
        return redirect('admin_panel:trainer_account_requests_list')

    if request.method == 'POST':
        rejection_reason = request.POST.get('rejection_reason', '')
        trainer_request.status = 'rejected'
        trainer_request.rejection_reason = rejection_reason
        trainer_request.processed_by = request.user
        trainer_request.save()

        messages.success(request, 'تم رفض الطلب')
        return redirect('admin_panel:trainer_account_requests_list')

    context = {
        'request': trainer_request,
    }

    return render(request, 'admin_panel/trainer_account_request_reject.html', context)


@login_required
@user_passes_test(is_superuser)
def sport_categories_list(request):
    """قائمة الأنشطة الرياضية"""
    categories = SportCategory.objects.all().order_by('name_ar')

    context = {
        'categories': categories,
    }

    return render(request, 'admin_panel/sport_categories_list.html', context)


@login_required
@user_passes_test(is_superuser)
def sport_category_create(request):
    """إنشاء نشاط رياضي جديد"""
    if request.method == 'POST':
        name = request.POST.get('name')
        name_ar = request.POST.get('name_ar')
        description = request.POST.get('description')
        icon = request.POST.get('icon')
        color = request.POST.get('color', '#9a9a9a')

        SportCategory.objects.create(
            name=name,
            name_ar=name_ar,
            description=description,
            icon=icon,
            color=color
        )

        messages.success(request, 'تم إنشاء النشاط الرياضي بنجاح')
        return redirect('admin_panel:sport_categories_list')

    return render(request, 'admin_panel/sport_category_form.html')


@login_required
@user_passes_test(is_superuser)
def sport_category_edit(request, category_id):
    """تعديل نشاط رياضي"""
    category = get_object_or_404(SportCategory, id=category_id)

    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.name_ar = request.POST.get('name_ar')
        category.description = request.POST.get('description')
        category.icon = request.POST.get('icon')
        category.color = request.POST.get('color', '#667eea')
        category.is_active = request.POST.get('is_active') == 'on'
        category.save()

        messages.success(request, 'تم تحديث النشاط الرياضي بنجاح')
        return redirect('admin_panel:sport_categories_list')

    context = {
        'category': category,
    }

    return render(request, 'admin_panel/sport_category_form.html', context)


@login_required
@user_passes_test(is_superuser)
@require_POST
def sport_category_delete(request, category_id):
    """حذف نشاط رياضي"""
    category = get_object_or_404(SportCategory, id=category_id)
    category.delete()

    messages.success(request, 'تم حذف النشاط الرياضي بنجاح')
    return redirect('admin_panel:sport_categories_list')


@login_required
@user_passes_test(is_superuser)
def global_search(request):
    """بحث شامل في المستخدمين والاشتراكات والمدفوعات"""
    query = request.GET.get('q', '').strip()

    users_results = []
    subscriptions_results = []
    payments_results = []

    if query:
        users_results = User.objects.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(phone__icontains=query) |
            Q(full_name__icontains=query)
        ).order_by('-created_at')[:20]

        subscriptions_results = Subscription.objects.select_related('trainee').filter(
            Q(trainee__username__icontains=query) |
            Q(trainee__email__icontains=query)
        ).order_by('-created_at')[:20]

        payments_results = Payment.objects.select_related('trainee').filter(
            Q(trainee__username__icontains=query) |
            Q(trainee__email__icontains=query)
        ).order_by('-payment_date')[:20]

    context = {
        'query': query,
        'users_results': users_results,
        'subscriptions_results': subscriptions_results,
        'payments_results': payments_results,
        'total_results': len(users_results) + len(subscriptions_results) + len(payments_results),
    }

    return render(request, 'admin_panel/global_search.html', context)


# ========== نظام الحضور الذكي ==========

@login_required
@user_passes_test(is_superuser)
def smart_attendance(request):
    """صفحة الحضور الذكي الرئيسية"""
    from users.models import AttendanceDevice, BiometricAttendanceRecord

    # إحصائيات الأجهزة
    devices = AttendanceDevice.objects.all()
    active_devices = devices.filter(status='active').count()
    total_records_today = BiometricAttendanceRecord.objects.filter(
        created_at__date=timezone.now().date()
    ).count()

    # سجلات الحضور اليوم
    today_records = BiometricAttendanceRecord.objects.filter(
        created_at__date=timezone.now().date()
    ).select_related('user').order_by('-created_at')[:20]

    context = {
        'devices': devices,
        'active_devices': active_devices,
        'total_records_today': total_records_today,
        'today_records': today_records,
    }

    return render(request, 'admin_panel/smart_attendance.html', context)


@login_required
@user_passes_test(is_superuser)
def qr_scanner_page(request):
    """صفحة ماسح QR Code"""
    from users.models import AttendanceDevice

    devices = AttendanceDevice.objects.filter(device_type='qr_scanner', status='active')

    context = {
        'devices': devices,
    }

    return render(request, 'admin_panel/qr_scanner.html', context)


@csrf_exempt
def api_qr_scan(request):
    """API لمسح QR Code وتسجيل الحضور"""
    from users.models import BiometricAttendanceRecord, Attendance, AttendanceDevice
    import qrcode
    import base64
    from io import BytesIO

    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'طريقة غير مدعومة'})

    try:
        qr_data = request.POST.get('qr_data', '')
        device_id = request.POST.get('device_id', '')

        # البحث عن المستخدم حسب QR (رقم العضوية أو رقم المتدرب)
        user = None
        try:
            user = User.objects.get(membership_number=qr_data)
        except User.DoesNotExist:
            try:
                user = User.objects.get(trainee_id=qr_data)
            except User.DoesNotExist:
                pass

        if not user:
            return JsonResponse({'success': False, 'error': 'المستخدم غير موجود'})

        # التحقق من أن المستخدم متدرب
        if user.account_type != 'trainee':
            return JsonResponse({'success': False, 'error': 'هذا الحساب ليس حساب متدرب'})

        # التحقق من الاشتراك النشط
        from users.models import Subscription
        active_subscription = Subscription.objects.filter(
            trainee=user,
            is_active=True
        ).first()

        if not active_subscription:
            return JsonResponse({'success': False, 'error': 'لا يوجد اشتراك نشط'})

        if active_subscription.is_expired():
            return JsonResponse({'success': False, 'error': 'الاشتراك منتهي'})

        # التحقق من عدم تسجيل الحضور اليوم
        today = timezone.now().date()
        existing_attendance = Attendance.objects.filter(
            trainee=user,
            date=today
        ).first()

        if existing_attendance:
            # تسجيل خروج إذا كان حاضر
            if existing_attendance.check_out_time is None:
                existing_attendance.check_out_time = timezone.now().time()
                existing_attendance.save()
                return JsonResponse({
                    'success': True,
                    'message': f'تم تسجيل خروج {user.username} بنجاح',
                    'action': 'checkout',
                    'user': {
                        'username': user.username,
                        'full_name': user.full_name,
                        'trainee_id': user.trainee_id,
                    }
                })
            else:
                return JsonResponse({'success': False, 'error': 'تم تسجيل الحضور والخروج بالفعل'})

        # تسجيل حضور جديد
        attendance = Attendance.objects.create(
            trainee=user,
            date=today,
            time=timezone.now().time(),
            check_in_time=timezone.now().time(),
            check_in_method='barcode_scanner',
            status='present'
        )

        # تسجيل سجل بيومتري
        device = None
        if device_id:
            try:
                device = AttendanceDevice.objects.get(id=device_id)
            except AttendanceDevice.DoesNotExist:
                pass

        BiometricAttendanceRecord.objects.create(
            attendance=attendance,
            user=user,
            device=device,
            method='qr_code',
            verification_status='verified',
            confidence_score=100.00,
            device_ip=request.META.get('REMOTE_ADDR'),
        )

        return JsonResponse({
            'success': True,
            'message': f'تم تسجيل حضور {user.username} بنجاح',
            'action': 'checkin',
            'user': {
                'username': user.username,
                'full_name': user.full_name,
                'trainee_id': user.trainee_id,
            },
            'subscription': {
                'plan_type': active_subscription.get_plan_type_display(),
                'end_date': active_subscription.end_date.strftime('%Y-%m-%d') if active_subscription.end_date else None,
            }
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@user_passes_test(is_superuser)
def face_recognition_page(request):
    """صفحة التعرف على الوجه"""
    from users.models import FaceRecognitionProfile, AttendanceDevice

    # المستخدمين الذين لديهم ملفات وجه
    face_profiles = FaceRecognitionProfile.objects.filter(is_enabled=True).select_related('user')
    devices = AttendanceDevice.objects.filter(device_type='face_recognition', status='active')

    context = {
        'face_profiles': face_profiles,
        'devices': devices,
    }

    return render(request, 'admin_panel/face_recognition.html', context)


@csrf_exempt
def api_face_recognition(request):
    """API للتعرف على الوجه وتسجيل الحضور"""
    from users.models import BiometricAttendanceRecord, Attendance, AttendanceDevice, FaceRecognitionProfile
    import base64

    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'طريقة غير مدعومة'})

    try:
        face_image = request.POST.get('face_image', '')
        device_id = request.POST.get('device_id', '')

        if not face_image:
            return JsonResponse({'success': False, 'error': 'صورة الوجه مطلوبة'})

        # ملاحظة: هذا تطبيق بسيط. للإنتاج، يجب استخدام مكتبة face_recognition
        # حالياً سنبحث عن المستخدم يدوياً

        # للتجربة، سنقوم بمحاكاة التعرف على الوجه
        # في الإنتاج، استخدم face_recognition.compare_faces()

        return JsonResponse({
            'success': False,
            'error': 'نظام التعرف على الوجه قيد التطوير. استخدم QR Code مؤقتاً.'
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@user_passes_test(is_superuser)
def attendance_devices_list(request):
    """قائمة أجهزة الحضور"""
    from users.models import AttendanceDevice

    devices = AttendanceDevice.objects.all().order_by('-created_at')

    context = {
        'devices': devices,
    }

    return render(request, 'admin_panel/attendance_devices.html', context)


@login_required
@user_passes_test(is_superuser)
def attendance_device_create(request):
    """إنشاء جهاز حضور جديد"""
    from users.models import AttendanceDevice

    if request.method == 'POST':
        name = request.POST.get('name')
        device_type = request.POST.get('device_type')
        serial_number = request.POST.get('serial_number', '')
        location = request.POST.get('location', '')
        ip_address = request.POST.get('ip_address', '')
        notes = request.POST.get('notes', '')

        AttendanceDevice.objects.create(
            name=name,
            device_type=device_type,
            serial_number=serial_number,
            location=location,
            ip_address=ip_address,
            notes=notes
        )

        messages.success(request, 'تم إنشاء الجهاز بنجاح')
        return redirect('admin_panel:attendance_devices_list')

    return render(request, 'admin_panel/attendance_device_form.html')


@login_required
@user_passes_test(is_superuser)
def attendance_device_edit(request, device_id):
    """تعديل جهاز الحضور"""
    from users.models import AttendanceDevice

    device = get_object_or_404(AttendanceDevice, id=device_id)

    if request.method == 'POST':
        device.name = request.POST.get('name')
        device.device_type = request.POST.get('device_type')
        device.serial_number = request.POST.get('serial_number', '')
        device.location = request.POST.get('location', '')
        device.ip_address = request.POST.get('ip_address', '')
        device.status = request.POST.get('status', 'active')
        device.notes = request.POST.get('notes', '')
        device.save()

        messages.success(request, 'تم تحديث الجهاز بنجاح')
        return redirect('admin_panel:attendance_devices_list')

    context = {
        'device': device,
    }

    return render(request, 'admin_panel/attendance_device_form.html', context)


@login_required
@user_passes_test(is_superuser)
def attendance_device_delete(request, device_id):
    """حذف جهاز الحضور"""
    from users.models import AttendanceDevice

    device = get_object_or_404(AttendanceDevice, id=device_id)
    device.delete()

    messages.success(request, 'تم حذف الجهاز بنجاح')
    return redirect('admin_panel:attendance_devices_list')


@login_required
@user_passes_test(is_superuser)
def biometric_attendance_report(request):
    """تقرير الحضور البيومتري"""
    from users.models import BiometricAttendanceRecord

    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    method = request.GET.get('method', '')

    records = BiometricAttendanceRecord.objects.select_related('user', 'device').all()

    if date_from:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        records = records.filter(created_at__date__gte=date_from)

    if date_to:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        records = records.filter(created_at__date__lte=date_to)

    if method:
        records = records.filter(method=method)

    records = records.order_by('-created_at')

    context = {
        'records': records,
        'date_from': date_from,
        'date_to': date_to,
        'method': method,
    }

    return render(request, 'admin_panel/biometric_attendance_report.html', context)
