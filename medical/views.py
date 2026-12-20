from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import (
    MedicalProfile, Doctor, Union, DoctorUnion,
    Appointment, AvailableSlot, Prescription, Medication,
    MedicalTest, TestResult
)
from accounts.models import User


def index_view(request):
    """الصفحة الرئيسية للنظام الطبي"""
    return render(request, 'medical/index.html')


@login_required
def patient_dashboard(request):
    """لوحة تحكم المريض"""
    profile, created = MedicalProfile.objects.get_or_create(
        user=request.user,
        defaults={'medical_id': f'MED{request.user.id:06d}'}
    )
    appointments = Appointment.objects.filter(patient=request.user).order_by('-appointment_date')[:5]
    prescriptions = Prescription.objects.filter(patient=request.user).order_by('-created_at')[:5]
    tests = MedicalTest.objects.filter(patient=request.user).order_by('-created_at')[:5]

    context = {
        'profile': profile,
        'appointments': appointments,
        'prescriptions': prescriptions,
        'tests': tests,
    }
    return render(request, 'medical/patient_dashboard.html', context)


@login_required
def doctor_dashboard(request):
    """لوحة تحكم الطبيب"""
    try:
        doctor = request.user.doctor_profile
    except Doctor.DoesNotExist:
        messages.error(request, 'ليس لديك ملف طبيب')
        return redirect('/medical/')

    appointments = Appointment.objects.filter(doctor=doctor).order_by('-appointment_date')[:5]
    prescriptions = Prescription.objects.filter(doctor=doctor).order_by('-created_at')[:5]
    tests = MedicalTest.objects.filter(doctor=doctor).order_by('-created_at')[:5]

    context = {
        'doctor': doctor,
        'appointments': appointments,
        'prescriptions': prescriptions,
        'tests': tests,
    }
    return render(request, 'medical/doctor_dashboard.html', context)


@login_required
def union_dashboard(request):
    """لوحة تحكم النقابة"""
    unions = Union.objects.filter(manager=request.user)
    context = {
        'unions': unions,
    }
    return render(request, 'medical/union_dashboard.html', context)


@login_required
def medical_super_admin(request):
    """لوحة سوبر أدمن النظام الطبي"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية الوصول')
        return redirect('/medical/')

    # إحصائيات شاملة
    total_patients = MedicalProfile.objects.count()
    total_doctors = Doctor.objects.count()
    total_unions = Union.objects.count()
    total_appointments = Appointment.objects.count()
    total_prescriptions = Prescription.objects.count()
    total_tests = MedicalTest.objects.count()

    # النقابات
    unions = Union.objects.all()[:10]

    # الأطباء الأخيرين
    doctors = Doctor.objects.all()[:10]

    # المواعيد الأخيرة
    appointments = Appointment.objects.all()[:10]

    context = {
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'total_unions': total_unions,
        'total_appointments': total_appointments,
        'total_prescriptions': total_prescriptions,
        'total_tests': total_tests,
        'unions': unions,
        'doctors': doctors,
        'appointments': appointments,
    }
    return render(request, 'medical/super_admin.html', context)


@login_required
def appointment_list(request):
    """قائمة المواعيد"""
    if hasattr(request.user, 'doctor_profile'):
        appointments = Appointment.objects.filter(doctor=request.user.doctor_profile)
    else:
        appointments = Appointment.objects.filter(patient=request.user)

    context = {
        'appointments': appointments.order_by('-appointment_date'),
    }
    return render(request, 'medical/appointment_list.html', context)


@login_required
def appointment_create(request):
    """إنشاء موعد جديد"""
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        appointment_date = request.POST.get('appointment_date')
        reason = request.POST.get('reason')
        symptoms = request.POST.get('symptoms')

        try:
            doctor = Doctor.objects.get(id=doctor_id)
            Appointment.objects.create(
                patient=request.user,
                doctor=doctor,
                appointment_date=appointment_date,
                reason=reason,
                symptoms=symptoms,
            )
            messages.success(request, 'تم حجز الموعد بنجاح')
            return redirect('medical:appointment_list')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {str(e)}')

    doctors = Doctor.objects.filter(is_available=True)
    context = {
        'doctors': doctors,
    }
    return render(request, 'medical/appointment_form.html', context)


@login_required
def appointment_detail(request, pk):
    """تفاصيل الموعد"""
    appointment = get_object_or_404(Appointment, pk=pk)
    context = {
        'appointment': appointment,
    }
    return render(request, 'medical/appointment_detail.html', context)


@login_required
def prescription_list(request):
    """قائمة الوصفات الطبية"""
    if hasattr(request.user, 'doctor_profile'):
        prescriptions = Prescription.objects.filter(doctor=request.user.doctor_profile)
    else:
        prescriptions = Prescription.objects.filter(patient=request.user)

    context = {
        'prescriptions': prescriptions.order_by('-created_at'),
    }
    return render(request, 'medical/prescription_list.html', context)


@login_required
def prescription_detail(request, pk):
    """تفاصيل الوصفة الطبية"""
    prescription = get_object_or_404(Prescription, pk=pk)
    context = {
        'prescription': prescription,
    }
    return render(request, 'medical/prescription_detail.html', context)


@login_required
def medical_test_list(request):
    """قائمة الفحوصات الطبية"""
    if hasattr(request.user, 'doctor_profile'):
        tests = MedicalTest.objects.filter(doctor=request.user.doctor_profile)
    else:
        tests = MedicalTest.objects.filter(patient=request.user)

    context = {
        'tests': tests.order_by('-created_at'),
    }
    return render(request, 'medical/test_list.html', context)


@login_required
def medical_test_detail(request, pk):
    """تفاصيل الفحص الطبي"""
    test = get_object_or_404(MedicalTest, pk=pk)
    context = {
        'test': test,
    }
    return render(request, 'medical/test_detail.html', context)
