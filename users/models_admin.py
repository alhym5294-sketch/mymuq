from django.db import models
from django.utils import timezone
from accounts.models import User
# SystemLog له تعريف واحد في users.models؛ تعريف ثانٍ هنا كان يفجر
# RuntimeError: Conflicting 'systemlog' models بمجرد استيراد الملف.
from .models import SystemLog  # noqa: F401


class AdminProfile(models.Model):
    """ملف المشرف العام"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile', verbose_name='المستخدم')
    permissions = models.JSONField(default=dict, verbose_name='الصلاحيات')
    last_login_ip = models.GenericIPAddressField(blank=True, null=True, verbose_name='آخر IP للدخول')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'ملف مشرف'
        verbose_name_plural = 'ملفات المشرفين'
    
    def __str__(self):
        return f'مشرف: {self.user.username}'
    
    def has_permission(self, permission):
        """التحقق من صلاحية معينة"""
        return self.permissions.get(permission, False)


class SystemSettings(models.Model):
    """إعدادات النظام"""
    key = models.CharField(max_length=100, unique=True, verbose_name='المفتاح')
    value = models.TextField(verbose_name='القيمة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'إعداد نظام'
        verbose_name_plural = 'إعدادات النظام'
    
    def __str__(self):
        return f'{self.key} = {self.value}'


class Announcement(models.Model):
    """إعلانات النظام"""
    ANNOUNCEMENT_TYPES = [
        ('info', 'معلومات'),
        ('warning', 'تحذير'),
        ('success', 'نجاح'),
        ('error', 'خطأ'),
        ('maintenance', 'صيانة'),
    ]
    
    TARGET_AUDIENCE = [
        ('all', 'الجميع'),
        ('trainees', 'المتدربون فقط'),
        ('trainers', 'المدربون فقط'),
        ('admins', 'المشرفون فقط'),
    ]
    
    title = models.CharField(max_length=200, verbose_name='العنوان')
    content = models.TextField(verbose_name='المحتوى')
    announcement_type = models.CharField(max_length=20, choices=ANNOUNCEMENT_TYPES, default='info', verbose_name='نوع الإعلان')
    target_audience = models.CharField(max_length=20, choices=TARGET_AUDIENCE, default='all', verbose_name='الجمهور المستهدف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    start_date = models.DateTimeField(verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(verbose_name='تاريخ الانتهاء')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='created_announcements', verbose_name='أنشأ بواسطة', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'إعلان نظام'
        verbose_name_plural = 'إعلانات النظام'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    def is_currently_active(self):
        """التحقق من أن الإعلان نشط حالياً"""
        now = timezone.now()
        return self.is_active and self.start_date <= now <= self.end_date


class SystemBackup(models.Model):
    """نسخ احتياطية للنظام"""
    backup_type = models.CharField(
        max_length=20,
        choices=[
            ('full', 'كامل'),
            ('database', 'قاعدة البيانات'),
            ('media', 'الملفات'),
            ('settings', 'الإعدادات'),
        ],
        verbose_name='نوع النسخة الاحتياطية'
    )
    file_path = models.CharField(max_length=500, verbose_name='مسار الملف')
    file_size = models.BigIntegerField(verbose_name='حجم الملف (بايت)')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='created_backups', verbose_name='أنشأ بواسطة', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'نسخة احتياطية'
        verbose_name_plural = 'النسخ الاحتياطية'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.get_backup_type_display()} - {self.created_at}'


class SystemReport(models.Model):
    """تقارير النظام"""
    REPORT_TYPES = [
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
        ('monthly', 'شهري'),
        ('yearly', 'سنوي'),
        ('custom', 'مخصص'),
    ]
    
    title = models.CharField(max_length=200, verbose_name='العنوان')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES, verbose_name='نوع التقرير')
    content = models.JSONField(verbose_name='محتوى التقرير')
    summary = models.TextField(verbose_name='ملخص التقرير')
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='generated_reports', verbose_name='ولد بواسطة', blank=True, null=True)
    start_date = models.DateTimeField(verbose_name='تاريخ البدء')
    end_date = models.DateTimeField(verbose_name='تاريخ الانتهاء')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'تقرير نظام'
        verbose_name_plural = 'تقارير النظام'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.title} - {self.created_at}'


class SystemMaintenance(models.Model):
    """صيانة النظام"""
    maintenance_type = models.CharField(
        max_length=20,
        choices=[
            ('scheduled', 'مجدولة'),
            ('emergency', 'طارئة'),
            ('update', 'تحديث'),
            ('backup', 'نسخ احتياطي'),
        ],
        verbose_name='نوع الصيانة'
    )
    title = models.CharField(max_length=200, verbose_name='العنوان')
    description = models.TextField(verbose_name='الوصف')
    start_time = models.DateTimeField(verbose_name='وقت البدء')
    end_time = models.DateTimeField(verbose_name='وقت الانتهاء')
    is_active = models.BooleanField(default=False, verbose_name='نشط')
    affects_users = models.BooleanField(default=True, verbose_name='يؤثر على المستخدمين')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='maintenance_tasks', verbose_name='أنشأ بواسطة', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'صيانة نظام'
        verbose_name_plural = 'صيانة النظام'
        ordering = ['-start_time']
    
    def __str__(self):
        return f'{self.title} - {self.start_time}'
    
    def is_currently_active(self):
        """التحقق من أن الصيانة نشطة حالياً"""
        now = timezone.now()
        return self.is_active and self.start_time <= now <= self.end_time
