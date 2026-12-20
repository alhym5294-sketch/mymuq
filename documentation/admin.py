from django.contrib import admin
from .models import DigitalStudentFile, ElectronicSignature, DigitalCertificate, CloudArchive


@admin.register(DigitalStudentFile)
class DigitalStudentFileAdmin(admin.ModelAdmin):
    list_display = ['trainee', 'file_type', 'file_name', 'status', 'upload_date']
    list_filter = ['file_type', 'status', 'upload_date']
    search_fields = ['trainee__username', 'file_name', 'notes']
    readonly_fields = ['upload_date', 'file_size']


@admin.register(ElectronicSignature)
class ElectronicSignatureAdmin(admin.ModelAdmin):
    list_display = ['trainee', 'document_title', 'signature_type', 'status', 'created_at']
    list_filter = ['signature_type', 'status', 'created_at']
    search_fields = ['trainee__username', 'document_title']
    readonly_fields = ['created_at', 'signed_at']


@admin.register(DigitalCertificate)
class DigitalCertificateAdmin(admin.ModelAdmin):
    list_display = ['trainee', 'title', 'certificate_type', 'certificate_number', 'issue_date', 'is_verified']
    list_filter = ['certificate_type', 'is_verified', 'issue_date']
    search_fields = ['trainee__username', 'title', 'certificate_number']
    readonly_fields = ['issue_date', 'certificate_number']


@admin.register(CloudArchive)
class CloudArchiveAdmin(admin.ModelAdmin):
    list_display = ['file_name', 'category', 'storage_type', 'file_size', 'upload_date', 'access_count']
    list_filter = ['category', 'storage_type', 'upload_date']
    search_fields = ['file_name', 'file_path']
    readonly_fields = ['upload_date', 'last_accessed', 'access_count']
