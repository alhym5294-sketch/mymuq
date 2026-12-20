from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .models import SchoolUser, TeacherProfile


def school_login_view(request):
    """صفحة تسجيل الدخول لنظام المدرسة"""
    if request.user.is_authenticated:
        return redirect('school:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(request, 'يرجى إدخال اسم المستخدم وكلمة المرور')
            return render(request, 'school/login.html')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if not user.is_active:
                messages.error(request, 'تم تعطيل حسابك. يرجى التواصل مع الإدارة')
                return render(request, 'school/login.html')

            # التحقق من أن المستخدم لديه ملف مدرسي
            try:
                school_user = user.school_profile
                login(request, user)
                messages.success(request, f'مرحباً بك {user.get_full_name() or user.username}!')
                return redirect('school:dashboard')
            except SchoolUser.DoesNotExist:
                messages.error(request, 'هذا الحساب غير مسجل في نظام المدرسة')
                return render(request, 'school/login.html')
        else:
            messages.error(request, 'بيانات الدخول غير صحيحة')

    return render(request, 'school/login.html')


def school_logout_view(request):
    """تسجيل الخروج من نظام المدرسة"""
    logout(request)
    messages.success(request, 'تم تسجيل الخروج بنجاح')
    return redirect('school:login')


@login_required
def create_teacher_account(request):
    """إنشاء حساب معلم جديد (للسوبر أدمن)"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية الوصول')
        return redirect('school:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        specialization = request.POST.get('specialization', '').strip()
        qualification = request.POST.get('qualification', '').strip()
        experience_years = request.POST.get('experience_years', 0)

        # التحقق من البيانات
        if not all([username, password, first_name, last_name, email, specialization, qualification]):
            messages.error(request, 'جميع الحقول مطلوبة')
            return redirect('school:create_teacher')

        # التحقق من عدم وجود المستخدم
        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('school:create_teacher')

        # إنشاء المستخدم
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            email=email
        )

        # إنشاء ملف المستخدم المدرسي
        school_user = SchoolUser.objects.create(
            user=user,
            user_type='teacher',
            phone=phone
        )

        # إنشاء ملف المعلم
        TeacherProfile.objects.create(
            school_user=school_user,
            specialization=specialization,
            qualification=qualification,
            experience_years=int(experience_years)
        )

        messages.success(request, 'تم إنشاء حساب المعلم بنجاح')
        return redirect('school:teachers')

    return render(request, 'school/create_teacher.html')


@login_required
def super_admin_dashboard(request):
    """لوحة سوبر أدمن المدارس"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية الوصول')
        return redirect('school:dashboard')
    
    return render(request, 'school/super_admin.html')


@login_required
def create_school_account(request):
    """إنشاء حساب مدرسة جديدة (للسوبر أدمن)"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية الوصول')
        return redirect('school:dashboard')

    if request.method == 'POST':
        school_name = request.POST.get('school_name', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        email = request.POST.get('email', '').strip()

        # التحقق من البيانات
        if not all([school_name, username, password, email]):
            messages.error(request, 'جميع الحقول مطلوبة')
            return redirect('school:super_admin')

        # التحقق من عدم وجود المستخدم
        if User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم موجود بالفعل')
            return redirect('school:super_admin')

        # إنشاء المستخدم
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=school_name,
            is_staff=True
        )

        # إنشاء ملف المستخدم المدرسي
        school_user = SchoolUser.objects.create(
            user=user,
            user_type='admin',
            school_name=school_name
        )

        messages.success(request, f'تم إنشاء مدرسة {school_name} بنجاح')
        return redirect('school:super_admin')

    return redirect('school:super_admin')
