"""Admin-system models created by migrations 0260, 0261 and 0275.

These classes were missing from the code base while their tables existed in the
database, which made Django propose dropping them and left every admin view
failing with NameError. Field definitions mirror the migration state exactly.
"""

from django.conf import settings
from django.db import models
from django.db.models.deletion import CASCADE, SET_NULL


class Platform(models.Model):
    name = models.CharField(max_length=200, verbose_name='اسم المنصة')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='الرابط المختصر')
    description = models.TextField(blank=True, verbose_name='وصف المنصة')
    status = models.CharField(
        choices=[('active', 'نشط'), ('inactive', 'غير نشط'), ('suspended', 'معلق'), ('maintenance', 'صيانة')],
        default='active', max_length=20, verbose_name='الحالة')
    domain = models.CharField(blank=True, max_length=200, verbose_name='النطاق')
    subdomain = models.CharField(blank=True, max_length=100, verbose_name='النطاق الفرعي')
    theme = models.CharField(default='default', max_length=50, verbose_name='السمة')
    logo = models.ImageField(blank=True, upload_to='platforms/logos/', verbose_name='الشعار')
    favicon = models.ImageField(blank=True, upload_to='platforms/favicons/', verbose_name='الأيقونة')
    primary_color = models.CharField(default='#007bff', max_length=7, verbose_name='اللون الأساسي')
    secondary_color = models.CharField(default='#6c757d', max_length=7, verbose_name='اللون الثانوي')
    contact_email = models.EmailField(blank=True, max_length=254, verbose_name='البريد الإلكتروني')
    contact_phone = models.CharField(blank=True, max_length=20, verbose_name='رقم الهاتف')
    support_email = models.EmailField(blank=True, max_length=254, verbose_name='بريد الدعم')
    tax_rate = models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='نسبة الضريبة')
    commission_rate = models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='نسبة العمولة')
    max_users = models.IntegerField(default=1000, verbose_name='الحد الأقصى للمستخدمين')
    max_properties = models.IntegerField(default=10000, verbose_name='الحد الأقصى للعقارات')
    max_storage_mb = models.IntegerField(default=10000, verbose_name='الحد الأقصى للتخزين (ميجابايت)')
    owner_name = models.CharField(blank=True, max_length=200, verbose_name='اسم المالك')
    owner_email = models.EmailField(blank=True, max_length=254, verbose_name='بريد المالك')
    owner_phone = models.CharField(blank=True, max_length=20, verbose_name='رقم هاتف المالك')
    owner_address = models.TextField(blank=True, verbose_name='عنوان المالك')
    company_name = models.CharField(blank=True, max_length=200, verbose_name='اسم الشركة')
    commercial_register = models.CharField(blank=True, max_length=50, verbose_name='السجل التجاري')
    tax_number = models.CharField(blank=True, max_length=50, verbose_name='الرقم الضريبي')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='created_platforms', verbose_name='أنشأ بواسطة')

    class Meta:
        verbose_name = 'منصة'
        verbose_name_plural = 'المنصات'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['slug'], name='properties__slug_6b2e50_idx'),
            models.Index(fields=['status'], name='properties__status_5dd598_idx'),
            models.Index(fields=['-created_at'], name='properties__created_0c8543_idx'),
        ]

    def __str__(self):
        return self.name


class AdminPanel(models.Model):
    name = models.CharField(max_length=200, verbose_name='اسم اللوحة')
    slug = models.SlugField(max_length=200, verbose_name='الرابط المختصر')
    description = models.TextField(blank=True, verbose_name='وصف اللوحة')
    panel_type = models.CharField(
        choices=[('main', 'اللوحة الرئيسية'), ('broker', 'لوحة الوسطاء'), ('office', 'لوحة المكاتب'),
                 ('channel', 'لوحة القنوات'), ('property', 'لوحة العقارات'), ('user', 'لوحة المستخدمين'),
                 ('analytics', 'لوحة التحليلات'), ('settings', 'لوحة الإعدادات')],
        default='main', max_length=20, verbose_name='نوع اللوحة')
    status = models.CharField(
        choices=[('active', 'نشط'), ('inactive', 'غير نشط'), ('maintenance', 'صيانة')],
        default='active', max_length=20, verbose_name='الحالة')
    can_manage_users = models.BooleanField(default=False, verbose_name='إدارة المستخدمين')
    can_manage_properties = models.BooleanField(default=False, verbose_name='إدارة العقارات')
    can_manage_brokers = models.BooleanField(default=False, verbose_name='إدارة الوسطاء')
    can_view_analytics = models.BooleanField(default=False, verbose_name='عرض التحليلات')
    can_manage_settings = models.BooleanField(default=False, verbose_name='إدارة الإعدادات')
    can_approve_content = models.BooleanField(default=False, verbose_name='اعتماد المحتوى')
    can_send_notifications = models.BooleanField(default=False, verbose_name='إرسال الإشعارات')
    icon = models.CharField(blank=True, max_length=50, verbose_name='الأيقونة')
    color_scheme = models.CharField(default='default', max_length=50, verbose_name='مخطط الألوان')
    layout = models.CharField(default='default', max_length=50, verbose_name='التخطيط')
    access_level = models.CharField(
        choices=[('public', 'عام'), ('restricted', 'محدود'), ('private', 'خاص')],
        default='restricted', max_length=20, verbose_name='مستوى الوصول')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='created_admin_panels', verbose_name='أنشأ بواسطة')
    platform = models.ForeignKey(
        Platform, on_delete=CASCADE, related_name='admin_panels', verbose_name='المنصة')

    class Meta:
        verbose_name = 'لوحة إدارة'
        verbose_name_plural = 'لوحات الإدارة'
        ordering = ['platform', 'panel_type', 'name']
        unique_together = [('platform', 'slug')]
        indexes = [
            models.Index(fields=['platform', 'panel_type'], name='properties__platfor_26e938_idx'),
            models.Index(fields=['status'], name='properties__status_619d77_idx'),
            models.Index(fields=['-created_at'], name='properties__created_d7eec7_idx'),
        ]

    def __str__(self):
        return self.name


class PlatformUser(models.Model):
    role = models.CharField(
        choices=[('owner', 'المالك'), ('admin', 'مدير'), ('moderator', 'مشرف'),
                 ('broker', 'وسيط'), ('user', 'مستخدم عادي')],
        default='user', max_length=20, verbose_name='الدور')
    can_create_properties = models.BooleanField(default=False, verbose_name='إنشاء عقارات')
    can_edit_properties = models.BooleanField(default=False, verbose_name='تعديل عقارات')
    can_delete_properties = models.BooleanField(default=False, verbose_name='حذف عقارات')
    can_view_analytics = models.BooleanField(default=False, verbose_name='عرض التحليلات')
    can_manage_users = models.BooleanField(default=False, verbose_name='إدارة المستخدمين')
    can_approve_content = models.BooleanField(default=False, verbose_name='اعتماد المحتوى')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    is_suspended = models.BooleanField(default=False, verbose_name='معلق')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الانضمام')
    last_login = models.DateTimeField(blank=True, null=True, verbose_name='آخر دخول')
    platform = models.ForeignKey(
        Platform, on_delete=CASCADE, related_name='platform_users', verbose_name='المنصة')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=CASCADE,
        related_name='platform_memberships', verbose_name='المستخدم')

    class Meta:
        verbose_name = 'عضو منصة'
        verbose_name_plural = 'أعضاء المنصات'
        unique_together = [('user', 'platform')]
        indexes = [
            models.Index(fields=['user', 'platform'], name='properties__user_id_72dc21_idx'),
            models.Index(fields=['platform', 'role'], name='properties__platfor_facdb7_idx'),
            models.Index(fields=['is_active'], name='properties__is_acti_3f0cc5_idx'),
        ]

    def __str__(self):
        return f'{self.user} - {self.platform} ({self.role})'


class PanelPermission(models.Model):
    can_view = models.BooleanField(default=True, verbose_name='عرض')
    can_create = models.BooleanField(default=False, verbose_name='إنشاء')
    can_edit = models.BooleanField(default=False, verbose_name='تعديل')
    can_delete = models.BooleanField(default=False, verbose_name='حذف')
    can_export = models.BooleanField(default=False, verbose_name='تصدير')
    can_import = models.BooleanField(default=False, verbose_name='استيراد')
    max_records_per_day = models.IntegerField(default=100, verbose_name='الحد الأقصى للسجلات يومياً')
    custom_permissions = models.JSONField(blank=True, default=dict, verbose_name='صلاحيات مخصصة')
    granted_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ المنح')
    admin_panel = models.ForeignKey(
        AdminPanel, on_delete=CASCADE, related_name='permissions', verbose_name='لوحة الإدارة')
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='granted_permissions', verbose_name='منح بواسطة')
    platform_user = models.ForeignKey(
        PlatformUser, on_delete=CASCADE, related_name='panel_permissions', verbose_name='عضو المنصة')

    class Meta:
        verbose_name = 'صلاحية لوحة'
        verbose_name_plural = 'صلاحيات اللوحات'
        unique_together = [('admin_panel', 'platform_user')]
        indexes = [
            models.Index(fields=['admin_panel', 'platform_user'], name='properties__admin_p_c9875f_idx'),
        ]


class SuperAdminTask(models.Model):
    title = models.CharField(max_length=200, verbose_name='عنوان المهمة')
    description = models.TextField(verbose_name='الوصف')
    task_type = models.CharField(
        choices=[('system_maintenance', 'صيانة النظام'), ('user_review', 'مراجعة مستخدم'),
                 ('content_moderation', 'إشراف المحتوى'), ('security_check', 'فحص أمني'),
                 ('data_backup', 'نسخ احتياطي'), ('performance_optimization', 'تحسين الأداء'),
                 ('bug_fix', 'إصلاح خطأ'), ('feature_update', 'تحديث ميزة')],
        max_length=30, verbose_name='نوع المهمة')
    priority = models.CharField(
        choices=[('low', 'منخفض'), ('medium', 'متوسط'), ('high', 'عالي'), ('urgent', 'عاجل')],
        default='medium', max_length=20, verbose_name='الأولوية')
    status = models.CharField(
        choices=[('pending', 'قيد الانتظار'), ('in_progress', 'قيد التنفيذ'), ('completed', 'مكتمل'),
                 ('cancelled', 'ملغي'), ('failed', 'فشل')],
        default='pending', max_length=20, verbose_name='الحالة')
    due_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الاستحقاق')
    started_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ البدء')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='admin_assigned_tasks', verbose_name='مسند إلى')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='admin_created_tasks', verbose_name='أنشأ بواسطة')

    class Meta:
        verbose_name = 'مهمة مسؤول النظام'
        verbose_name_plural = 'مهام مسؤولي النظام'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'due_date'], name='properties__status_1a0aa7_idx'),
            models.Index(fields=['priority', '-created_at'], name='properties__priorit_00b6b9_idx'),
            models.Index(fields=['assigned_to', 'status'], name='properties__assigne_fe2160_idx'),
            models.Index(fields=['task_type', '-created_at'], name='properties__task_ty_7ed0a0_idx'),
        ]

    def __str__(self):
        return self.title


class SuperAdminReport(models.Model):
    title = models.CharField(max_length=200, verbose_name='عنوان التقرير')
    description = models.TextField(blank=True, verbose_name='الوصف')
    report_type = models.CharField(
        choices=[('user_activity', 'نشاط المستخدمين'), ('property_stats', 'إحصائيات العقارات'),
                 ('system_performance', 'أداء النظام'), ('security_audit', 'تدقيق أمني'),
                 ('financial_summary', 'ملخص مالي'), ('error_analysis', 'تحليل الأخطاء'),
                 ('traffic_analysis', 'تحليل الزيارات'), ('conversion_report', 'تقرير التحويل')],
        max_length=30, verbose_name='نوع التقرير')
    status = models.CharField(
        choices=[('generating', 'قيد الإنشاء'), ('completed', 'مكتمل'), ('failed', 'فشل'),
                 ('scheduled', 'مجدول')],
        default='scheduled', max_length=20, verbose_name='الحالة')
    frequency = models.CharField(
        choices=[('once', 'مرة واحدة'), ('daily', 'يومي'), ('weekly', 'أسبوعي'),
                 ('monthly', 'شهري'), ('quarterly', 'ربع سنوي')],
        default='once', max_length=20, verbose_name='التكرار')
    next_run = models.DateTimeField(blank=True, null=True, verbose_name='التشغيل القادم')
    date_from = models.DateTimeField(blank=True, null=True, verbose_name='من تاريخ')
    date_to = models.DateTimeField(blank=True, null=True, verbose_name='إلى تاريخ')
    filters = models.JSONField(blank=True, default=dict, verbose_name='الفلاتر')
    data = models.JSONField(blank=True, default=dict, verbose_name='البيانات')
    file_path = models.CharField(blank=True, max_length=500, verbose_name='مسار الملف')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإكمال')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='created_reports', verbose_name='أنشأ بواسطة')

    class Meta:
        verbose_name = 'تقرير مسؤول النظام'
        verbose_name_plural = 'تقارير مسؤولي النظام'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['report_type', '-created_at'], name='properties__report__e1a33f_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_be6897_idx'),
            models.Index(fields=['frequency', 'next_run'], name='properties__frequen_e67150_idx'),
        ]

    def __str__(self):
        return self.title


class ReportSchedule(models.Model):
    cron_expression = models.CharField(blank=True, max_length=100, verbose_name='تعبير Cron')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    last_run = models.DateTimeField(blank=True, null=True, verbose_name='آخر تشغيل')
    next_run = models.DateTimeField(blank=True, null=True, verbose_name='التشغيل القادم')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    report = models.ForeignKey(
        SuperAdminReport, on_delete=CASCADE, related_name='schedules', verbose_name='التقرير')

    class Meta:
        verbose_name = 'جدولة تقرير'
        verbose_name_plural = 'جدولات التقارير'

    def __str__(self):
        return f'{self.report} ({self.cron_expression})'


class TaskSchedule(models.Model):
    task_template = models.JSONField(verbose_name='قالب المهمة')
    cron_expression = models.CharField(max_length=100, verbose_name='تعبير Cron')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    last_run = models.DateTimeField(blank=True, null=True, verbose_name='آخر تشغيل')
    next_run = models.DateTimeField(blank=True, null=True, verbose_name='التشغيل القادم')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'جدولة مهمة'
        verbose_name_plural = 'جدولات المهام'


class AnalyticsDashboard(models.Model):
    name = models.CharField(max_length=200, verbose_name='اسم اللوحة')
    description = models.TextField(blank=True, verbose_name='الوصف')
    layout = models.JSONField(default=dict, verbose_name='التخطيط')
    widgets = models.JSONField(default=list, verbose_name='الأدوات')
    is_public = models.BooleanField(default=False, verbose_name='عام')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=CASCADE,
        related_name='analytics_dashboards', verbose_name='أنشأ بواسطة')
    shared_with = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='shared_dashboards',
        verbose_name='مشاركة مع')

    class Meta:
        verbose_name = 'لوحة تحليلات'
        verbose_name_plural = 'لوحات التحليلات'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class NotificationRule(models.Model):
    name = models.CharField(max_length=200, verbose_name='اسم القاعدة')
    description = models.TextField(blank=True, verbose_name='الوصف')
    trigger_type = models.CharField(
        choices=[('new_user', 'مستخدم جديد'), ('user_suspended', 'تعليق مستخدم'),
                 ('high_error_rate', 'معدل أخطاء عالي'), ('low_disk_space', 'مساحة قرص منخفضة'),
                 ('slow_response', 'استجابة بطيئة'), ('security_breach', 'اختراق أمني'),
                 ('quota_exceeded', 'تجاوز الحصة'), ('backup_failed', 'فشل النسخ الاحتياطي')],
        max_length=30, verbose_name='نوع المحفز')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    priority = models.CharField(
        choices=[('low', 'منخفض'), ('medium', 'متوسط'), ('high', 'عالي'), ('critical', 'حرج')],
        default='medium', max_length=20, verbose_name='الأولوية')
    notify_all_super_admins = models.BooleanField(default=True, verbose_name='إشعار جميع المسؤولين')
    threshold_value = models.DecimalField(
        blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='القيمة الحرجة')
    comparison_operator = models.CharField(
        choices=[('>', 'أكبر من'), ('<', 'أقل من'), ('=', 'يساوي')],
        default='>', max_length=10, verbose_name='عامل المقارنة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='created_notification_rules', verbose_name='أنشأ بواسطة')
    specific_recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='notification_rules',
        verbose_name='مستلمين محددين')

    class Meta:
        verbose_name = 'قاعدة إشعارات'
        verbose_name_plural = 'قواعد الإشعارات'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class PerformanceAlert(models.Model):
    alert_type = models.CharField(
        choices=[('response_time', 'وقت الاستجابة'), ('memory_usage', 'استخدام الذاكرة'),
                 ('cpu_usage', 'استخدام المعالج'), ('disk_usage', 'استخدام القرص'),
                 ('database_queries', 'استعلامات قاعدة البيانات'),
                 ('cache_hit_rate', 'معدل ضربات الذاكرة المؤقتة'), ('error_rate', 'معدل الأخطاء'),
                 ('traffic_volume', 'حجم الزيارات')],
        max_length=30, verbose_name='نوع التنبيه')
    threshold = models.DecimalField(decimal_places=2, max_digits=10, verbose_name='الحد')
    operator = models.CharField(choices=[('>', 'أكبر من'), ('<', 'أقل من')], max_length=10, verbose_name='العامل')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    send_notification = models.BooleanField(default=True, verbose_name='إرسال إشعار')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    last_triggered = models.DateTimeField(blank=True, null=True, verbose_name='آخر تفعيل')
    notify_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='performance_alerts',
        verbose_name='إشعار المستخدمين')

    class Meta:
        verbose_name = 'تنبيه أداء'
        verbose_name_plural = 'تنبيهات الأداء'


class PerformanceMetric(models.Model):
    metric_type = models.CharField(
        choices=[('response_time', 'وقت الاستجابة'), ('memory_usage', 'استخدام الذاكرة'),
                 ('cpu_usage', 'استخدام المعالج'), ('disk_usage', 'استخدام القرص'),
                 ('database_queries', 'استعلامات قاعدة البيانات'),
                 ('cache_hit_rate', 'معدل ضربات الذاكرة المؤقتة'), ('error_rate', 'معدل الأخطاء'),
                 ('traffic_volume', 'حجم الزيارات')],
        max_length=30, verbose_name='نوع المقياس')
    value = models.DecimalField(decimal_places=2, max_digits=10, verbose_name='القيمة')
    unit = models.CharField(default='ms', max_length=20, verbose_name='الوحدة')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    recorded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'مقياس أداء'
        verbose_name_plural = 'مقاييس الأداء'
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['metric_type', '-recorded_at'], name='properties__metric__a930ad_idx'),
            models.Index(fields=['-recorded_at'], name='properties__recorde_7b8af5_idx'),
        ]


class SuperAdminNotification(models.Model):
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    notification_type = models.CharField(
        choices=[('system_alert', 'تنبيه نظام'), ('user_activity', 'نشاط مستخدم'),
                 ('security_alert', 'تنبيه أمني'), ('performance_warning', 'تحذير أداء'),
                 ('maintenance_reminder', 'تذكير صيانة'), ('report_ready', 'تقرير جاهز'),
                 ('task_due', 'مهمة مستحقة'), ('quota_warning', 'تحذير حصة')],
        max_length=30, verbose_name='نوع الإشعار')
    priority = models.CharField(
        choices=[('low', 'منخفض'), ('medium', 'متوسط'), ('high', 'عالي'), ('critical', 'حرج')],
        default='medium', max_length=20, verbose_name='الأولوية')
    status = models.CharField(
        choices=[('unread', 'غير مقروء'), ('read', 'مقروء'), ('archived', 'مؤرشف')],
        default='unread', max_length=20, verbose_name='الحالة')
    action_url = models.CharField(blank=True, max_length=500, verbose_name='رابط الإجراء')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    read_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ القراءة')
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=CASCADE,
        related_name='super_admin_notifications', verbose_name='المستلم')

    class Meta:
        verbose_name = 'إشعار مسؤول النظام'
        verbose_name_plural = 'إشعارات مسؤولي النظام'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', '-created_at'], name='properties__recipie_7be307_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_3ea62b_idx'),
            models.Index(fields=['notification_type', '-created_at'], name='properties__notific_0cd26c_idx'),
            models.Index(fields=['priority', '-created_at'], name='properties__priorit_82e1f6_idx'),
        ]

    def __str__(self):
        return self.title


class AdminTask(models.Model):
    task_type = models.CharField(
        choices=[('user_management', 'إدارة المستخدمين'), ('content_moderation', 'مراجعة المحتوى'),
                 ('system_maintenance', 'صيانة النظام'), ('security_check', 'فحص الأمان'),
                 ('data_export', 'تصدير البيانات'), ('report_generation', 'إنشاء التقارير'),
                 ('custom', 'مخصص')],
        max_length=50, verbose_name='نوع المهمة')
    title = models.CharField(max_length=200, verbose_name='عنوان المهمة')
    description = models.TextField(blank=True, verbose_name='وصف المهمة')
    priority = models.CharField(
        choices=[('low', 'منخفض'), ('medium', 'متوسط'), ('high', 'عالي'), ('urgent', 'طارئ')],
        default='medium', max_length=20, verbose_name='الأولوية')
    status = models.CharField(
        choices=[('pending', 'قيد الانتظار'), ('in_progress', 'قيد التنفيذ'), ('completed', 'مكتمل'),
                 ('failed', 'فشل'), ('cancelled', 'ملغي')],
        default='pending', max_length=20, verbose_name='الحالة')
    result = models.TextField(blank=True, verbose_name='النتيجة')
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    due_date = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الاستحقاق')
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإنجاز')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    # The migration reused the accessors of SuperAdminTask, which Django rejects
    # as a clash, so these two names differ from migration 0275 on purpose.
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=SET_NULL,
        related_name='admin_task_assigned_to', verbose_name='معين إلى')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=SET_NULL,
        related_name='admin_task_created_by', verbose_name='تم الإنشاء بواسطة')

    class Meta:
        verbose_name = 'مهمة سوبر أدمن'
        verbose_name_plural = 'مهام سوبر أدمن'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['task_type', '-created_at'], name='properties__task_ty_522eee_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_e84671_idx'),
            models.Index(fields=['priority', '-created_at'], name='properties__priorit_69feef_idx'),
            models.Index(fields=['assigned_to', '-created_at'], name='properties__assigne_ba203e_idx'),
        ]

    def __str__(self):
        return self.title


class ContentModeration(models.Model):
    content_type = models.CharField(
        choices=[('property', 'عقار'), ('comment', 'تعليق'), ('message', 'رسالة'),
                 ('review', 'تقييم'), ('ad', 'إعلان'), ('profile', 'ملف شخصي')],
        max_length=20, verbose_name='نوع المحتوى')
    content_id = models.IntegerField(verbose_name='معرف المحتوى')
    content_title = models.CharField(blank=True, max_length=500, verbose_name='عنوان المحتوى')
    status = models.CharField(
        choices=[('pending', 'قيد المراجعة'), ('approved', 'موافق عليه'), ('rejected', 'مرفوض'),
                 ('flagged', 'محجوز'), ('auto_approved', 'موافق تلقائياً')],
        default='pending', max_length=20, verbose_name='حالة المراجعة')
    moderation_notes = models.TextField(blank=True, verbose_name='ملاحظات المراجعة')
    moderation_score = models.IntegerField(default=50, verbose_name='درجة المراجعة')
    is_flagged = models.BooleanField(default=False, verbose_name='محجوز')
    flag_reason = models.TextField(blank=True, verbose_name='سبب الحجز')
    flag_count = models.IntegerField(default=0, verbose_name='عدد الحجوزات')
    ai_detected = models.BooleanField(default=False, verbose_name='تم اكتشافه بواسطة AI')
    ai_confidence = models.FloatField(blank=True, null=True, verbose_name='ثقة AI')
    ai_categories = models.JSONField(blank=True, default=list, verbose_name='فئات AI')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='moderated_content', verbose_name='تمت المراجعة بواسطة')
    moderated_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ المراجعة')

    class Meta:
        verbose_name = 'مراجعة المحتوى'
        verbose_name_plural = 'مراجعات المحتوى'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['content_type', 'content_id'], name='properties__content_ab90eb_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_212b4d_idx'),
            models.Index(fields=['is_flagged', '-created_at'], name='properties__is_flag_00b079_idx'),
        ]


class PerformanceReport(models.Model):
    report_type = models.CharField(
        choices=[('daily', 'يومي'), ('weekly', 'أسبوعي'), ('monthly', 'شهري'), ('custom', 'مخصص')],
        max_length=20, verbose_name='نوع التقرير')
    start_date = models.DateTimeField(verbose_name='تاريخ البداية')
    end_date = models.DateTimeField(verbose_name='تاريخ النهاية')
    metrics = models.JSONField(default=dict, verbose_name='المقاييس')
    status = models.CharField(
        choices=[('pending', 'قيد الانتظار'), ('completed', 'مكتمل'), ('failed', 'فشل')],
        default='pending', max_length=20, verbose_name='الحالة')
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=SET_NULL,
        related_name='generated_reports', verbose_name='تم الإنشاء بواسطة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تقرير الأداء'
        verbose_name_plural = 'تقارير الأداء'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['report_type', '-created_at'], name='properties__report__d316f0_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_4ea258_idx'),
            models.Index(fields=['start_date', 'end_date'], name='properties__start_d_fa4e3d_idx'),
        ]


class SystemAlert(models.Model):
    alert_type = models.CharField(
        choices=[('error', 'خطأ'), ('warning', 'تحذير'), ('info', 'معلومة'), ('success', 'نجاح')],
        max_length=20, verbose_name='نوع التنبيه')
    category = models.CharField(
        choices=[('system', 'نظام'), ('security', 'أمان'), ('performance', 'أداء'),
                 ('database', 'قاعدة بيانات'), ('api', 'API')],
        max_length=20, verbose_name='الفئة')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    priority = models.CharField(
        choices=[('low', 'منخفض'), ('normal', 'عادية'), ('high', 'عالية'), ('urgent', 'عاجلة')],
        default='normal', max_length=20, verbose_name='الأولوية')
    status = models.CharField(
        choices=[('active', 'نشط'), ('resolved', 'تم الحل'), ('dismissed', 'تجاهل')],
        default='active', max_length=20, verbose_name='الحالة')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='resolved_alerts', verbose_name='تم الحل بواسطة')
    resolved_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الحل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تنبيه نظام'
        verbose_name_plural = 'تنبيهات النظام'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['alert_type', '-created_at'], name='properties__alert_t_cfd2ed_idx'),
            models.Index(fields=['category', '-created_at'], name='properties__categor_760789_idx'),
            models.Index(fields=['status', '-created_at'], name='properties__status_cd58c3_idx'),
            models.Index(fields=['priority', '-created_at'], name='properties__priorit_eb8153_idx'),
            models.Index(fields=['-created_at'], name='properties__created_660ddf_idx'),
        ]

    def __str__(self):
        return self.title


class SystemConfiguration(models.Model):
    config_type = models.CharField(
        choices=[('general', 'عام'), ('notification', 'إشعارات'), ('security', 'أمان'),
                 ('performance', 'أداء'), ('api', 'API')],
        max_length=20, verbose_name='نوع الإعداد')
    config_key = models.CharField(max_length=100, unique=True, verbose_name='مفتاح الإعداد')
    config_value = models.TextField(verbose_name='قيمة الإعداد')
    description = models.TextField(blank=True, verbose_name='الوصف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=SET_NULL,
        related_name='updated_configs', verbose_name='تم التحديث بواسطة')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إعداد نظام'
        verbose_name_plural = 'إعدادات النظام'
        ordering = ['config_type', 'config_key']
        indexes = [
            models.Index(fields=['config_type', 'config_key'], name='properties__config__fb131e_idx'),
            models.Index(fields=['config_key'], name='properties__config__f6ff7c_idx'),
        ]

    def __str__(self):
        return self.config_key


class SystemMetric(models.Model):
    metric_type = models.CharField(
        choices=[('cpu', 'CPU'), ('memory', 'الذاكرة'), ('disk', 'القرص'),
                 ('database', 'قاعدة البيانات'), ('api', 'API'), ('user_activity', 'نشاط المستخدمين')],
        max_length=20, verbose_name='نوع المقياس')
    metric_name = models.CharField(max_length=100, verbose_name='اسم المقياس')
    metric_value = models.FloatField(verbose_name='قيمة المقياس')
    unit = models.CharField(blank=True, max_length=20, verbose_name='الوحدة')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='الطابع الزمني')

    class Meta:
        verbose_name = 'مقياس نظام'
        verbose_name_plural = 'مقاييس النظام'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['metric_type', '-timestamp'], name='properties__metric__d05904_idx'),
            models.Index(fields=['metric_name', '-timestamp'], name='properties__metric__f2d4d2_idx'),
            models.Index(fields=['-timestamp'], name='properties__timesta_bfa216_idx'),
        ]


class UserActivityLog(models.Model):
    activity_type = models.CharField(
        choices=[('login', 'تسجيل دخول'), ('logout', 'تسجيل خروج'), ('property_view', 'عرض عقار'),
                 ('property_create', 'إنشاء عقار'), ('property_edit', 'تعديل عقار'),
                 ('auction_view', 'عرض مزاد'), ('auction_create', 'إنشاء مزاد'),
                 ('job_view', 'عرض وظيفة'), ('job_create', 'إنشاء وظيفة'), ('search', 'بحث'),
                 ('message', 'رسالة')],
        max_length=50, verbose_name='نوع النشاط')
    description = models.TextField(blank=True, verbose_name='الوصف')
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='عنوان IP')
    user_agent = models.TextField(blank=True, verbose_name='User Agent')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='الطابع الزمني')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=SET_NULL,
        related_name='activity_logs', verbose_name='المستخدم')

    class Meta:
        verbose_name = 'سجل نشاط مستخدم'
        verbose_name_plural = 'سجلات نشاط المستخدمين'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp'], name='properties__user_id_fe9692_idx'),
            models.Index(fields=['activity_type', '-timestamp'], name='properties__activit_78e4f5_idx'),
            models.Index(fields=['-timestamp'], name='properties__timesta_9866d9_idx'),
            models.Index(fields=['timestamp'], name='properties__timesta_d42464_idx'),
        ]
