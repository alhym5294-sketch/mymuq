from django.db import models
from django.utils import timezone
from accounts.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class DigitalStudentFile(models.Model):
    """الملفات الرقمية للطلاب"""
    FILE_TYPE_CHOICES = [
        ('id_card', 'بطاقة الهوية'),
        ('medical_report', 'تقرير طبي'),
        ('contract', 'عقد'),
        ('photo', 'صورة شخصية'),
        ('other', 'أخرى'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'قيد المراجعة'),
        ('approved', 'تمت الموافقة'),
        ('rejected', 'مرفوض'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='digital_files', verbose_name='المتدرب')
    file_type = models.CharField(max_length=20, choices=FILE_TYPE_CHOICES, verbose_name='نوع الملف')
    file_name = models.CharField(max_length=255, verbose_name='اسم الملف')
    file_path = models.CharField(max_length=500, verbose_name='مسار الملف')
    file_size = models.PositiveIntegerField(verbose_name='حجم الملف (بايت)')
    upload_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الرفع')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='uploaded_files', verbose_name='تم الرفع بواسطة', blank=True, null=True)
    
    class Meta:
        verbose_name = 'ملف رقمي'
        verbose_name_plural = 'الملفات الرقمية'
        ordering = ['-upload_date']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.get_file_type_display()}'


class ElectronicSignature(models.Model):
    """التوقيعات الإلكترونية"""
    SIGNATURE_TYPE_CHOICES = [
        ('contract', 'توقيع عقد'),
        ('agreement', 'اتفاقية'),
        ('waiver', 'إخلاء مسؤولية'),
        ('other', 'أخرى'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('signed', 'موقع'),
        ('expired', 'منتهي'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='signatures', verbose_name='المتدرب')
    document_title = models.CharField(max_length=255, verbose_name='عنوان المستند')
    document_content = models.TextField(verbose_name='محتوى المستند')
    signature_type = models.CharField(max_length=20, choices=SIGNATURE_TYPE_CHOICES, verbose_name='نوع التوقيع')
    signature_data = models.TextField(verbose_name='بيانات التوقيع')
    signed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ التوقيع')
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='عنوان IP')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    expires_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الانتهاء')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'توقيع إلكتروني'
        verbose_name_plural = 'التوقيعات الإلكترونية'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.document_title}'


class DigitalCertificate(models.Model):
    """الشهادات الرقمية"""
    CERTIFICATE_TYPE_CHOICES = [
        ('completion', 'شهادة إتمام'),
        ('achievement', 'شهارة إنجاز'),
        ('participation', 'شهادة مشاركة'),
        ('excellence', 'شهارة تميز'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='certificates', verbose_name='المتدرب')
    certificate_type = models.CharField(max_length=20, choices=CERTIFICATE_TYPE_CHOICES, verbose_name='نوع الشهادة')
    title = models.CharField(max_length=255, verbose_name='عنوان الشهادة')
    description = models.TextField(verbose_name='الوصف')
    issue_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإصدار')
    certificate_number = models.CharField(max_length=50, unique=True, verbose_name='رقم الشهادة')
    certificate_url = models.URLField(blank=True, null=True, verbose_name='رابط الشهادة')
    is_verified = models.BooleanField(default=False, verbose_name='تم التحقق')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='issued_certificates', verbose_name='صدرت بواسطة', blank=True, null=True)
    
    class Meta:
        verbose_name = 'شهادة رقمية'
        verbose_name_plural = 'الشهادات الرقمية'
        ordering = ['-issue_date']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.title}'
    
    def save(self, *args, **kwargs):
        """حفظ الشهادة مع إنشاء رقم فريد"""
        if not self.certificate_number:
            self.certificate_number = self.generate_certificate_number()
        super().save(*args, **kwargs)
    
    def generate_certificate_number(self):
        """إنشاء رقم شهادة فريد"""
        import random
        import string
        
        while True:
            cert_num = f"CERT-{random.randint(100000, 999999)}"
            if not DigitalCertificate.objects.filter(certificate_number=cert_num).exists():
                return cert_num


class CloudArchive(models.Model):
    """الأرشيف السحابي"""
    CATEGORY_CHOICES = [
        ('student_files', 'ملفات الطلاب'),
        ('contracts', 'العقود'),
        ('certificates', 'الشهادات'),
        ('reports', 'التقارير'),
        ('backups', 'النسخ الاحتياطية'),
        ('other', 'أخرى'),
    ]
    
    STORAGE_TYPE_CHOICES = [
        ('local', 'تخزين محلي'),
        ('cloud', 'سحابة'),
        ('hybrid', 'هجين'),
    ]
    
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='الفئة')
    file_name = models.CharField(max_length=255, verbose_name='اسم الملف')
    file_path = models.CharField(max_length=500, verbose_name='مسار الملف')
    cloud_url = models.URLField(blank=True, null=True, verbose_name='رابط السحابة')
    file_size = models.PositiveIntegerField(verbose_name='حجم الملف (بايت)')
    storage_type = models.CharField(max_length=20, choices=STORAGE_TYPE_CHOICES, default='local', verbose_name='نوع التخزين')
    upload_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الرفع')
    last_accessed = models.DateTimeField(blank=True, null=True, verbose_name='آخر وصول')
    is_encrypted = models.BooleanField(default=False, verbose_name='مشفرة')
    access_count = models.PositiveIntegerField(default=0, verbose_name='عدد مرات الوصول')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='archived_files', verbose_name='تم الرفع بواسطة', blank=True, null=True)
    
    class Meta:
        verbose_name = 'أرشيف سحابي'
        verbose_name_plural = 'الأرشيف السحابي'
        ordering = ['-upload_date']
    
    def __str__(self):
        return f'{self.file_name} - {self.get_category_display()}'
    
    def increment_access(self):
        """زيادة عدد مرات الوصول"""
        self.access_count += 1
        self.last_accessed = timezone.now()
        self.save(update_fields=['access_count', 'last_accessed'])
