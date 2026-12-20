from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from .models import DigitalStudentFile, ElectronicSignature, DigitalCertificate, CloudArchive
from accounts.models import User


def staff_required(view_func):
    """أنظمة داخلية للإدارة فقط: سوبر أدمن أو موظف (is_staff)"""
    decorated = user_passes_test(lambda u: u.is_superuser or u.is_staff)(view_func)
    return login_required(decorated)


@staff_required
def documentation_dashboard(request):
    """لوحة نظام التوثيق الرقمي"""
    context = {
        'total_files': DigitalStudentFile.objects.count(),
        'total_signatures': ElectronicSignature.objects.count(),
        'total_certificates': DigitalCertificate.objects.count(),
        'total_archives': CloudArchive.objects.count(),
    }
    return render(request, 'documentation/dashboard.html', context)


@staff_required
def student_files_list(request):
    """قائمة الملفات الرقمية للطلاب"""
    files = DigitalStudentFile.objects.select_related('trainee', 'uploaded_by').all()
    return render(request, 'documentation/student_files_list.html', {'files': files})


@staff_required
def student_file_detail(request, file_id):
    """تفاصيل ملف طالب رقمي"""
    file = get_object_or_404(DigitalStudentFile, id=file_id)
    return render(request, 'documentation/student_file_detail.html', {'file': file})


@staff_required
def signatures_list(request):
    """قائمة التوقيعات الإلكترونية"""
    signatures = ElectronicSignature.objects.select_related('trainee').all()
    return render(request, 'documentation/signatures_list.html', {'signatures': signatures})


@staff_required
def signature_detail(request, signature_id):
    """تفاصيل توقيع إلكتروني"""
    signature = get_object_or_404(ElectronicSignature, id=signature_id)
    return render(request, 'documentation/signature_detail.html', {'signature': signature})


@staff_required
def certificates_list(request):
    """قائمة الشهادات الرقمية"""
    certificates = DigitalCertificate.objects.select_related('trainee', 'issued_by').all()
    return render(request, 'documentation/certificates_list.html', {'certificates': certificates})


@staff_required
def certificate_detail(request, certificate_id):
    """تفاصيل شهادة رقمية"""
    certificate = get_object_or_404(DigitalCertificate, id=certificate_id)
    return render(request, 'documentation/certificate_detail.html', {'certificate': certificate})


@staff_required
def cloud_archive_list(request):
    """قائمة الأرشيف السحابي"""
    archives = CloudArchive.objects.select_related('uploaded_by').all()
    return render(request, 'documentation/cloud_archive_list.html', {'archives': archives})


@staff_required
def cloud_archive_detail(request, archive_id):
    """تفاصيل أرشيف سحابي"""
    archive = get_object_or_404(CloudArchive, id=archive_id)
    archive.increment_access()
    return render(request, 'documentation/cloud_archive_detail.html', {'archive': archive})
