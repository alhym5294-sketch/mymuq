"""Dalal Central Identity — سجل المشاريع والعضويات الموحدة.

كل مشروع في المنصة يُسجَّل هنا كمشروع (Project)، وكل مستخدم
(auth.User) يمكن أن يملك عضوية (Membership) بدور مختلف داخل كل مشروع.
هذا ما يجعل «حساباً واحداً، وبوابة دخول واحدة» قابلاً للإدارة من
لوحة مركزية واحدة دون المساس ببيانات المشاريع الداخلية.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Project(models.Model):
    """مشروع/نظام تابع لمنصة MUQANO (عقارات، نادي، مدارس، طبي، ...)."""

    code = models.SlugField(max_length=50, unique=True, verbose_name='الرمز')
    name = models.CharField(max_length=120, verbose_name='الاسم')
    name_en = models.CharField(max_length=120, blank=True, verbose_name='الاسم بالإنجليزية')
    description = models.TextField(blank=True, verbose_name='الوصف')
    icon = models.CharField(max_length=16, blank=True, verbose_name='الأيقونة')
    url_prefix = models.CharField(max_length=120, verbose_name='بادئة المسار',
                                  help_text='مثال: /gym/ — تُستخدم لاكتشاف المشروع من الرابط')
    auth_backend = models.CharField(
        max_length=30, default='django',
        choices=[('django', 'جلسة Django الموحدة'), ('sx_user_id', 'جلسة schoolx'),
                 ('jwt', 'رمز JWT')],
        verbose_name='آلية الجلسة')
    requires_membership = models.BooleanField(default=False,
                                              verbose_name='يتطلب عضوية',
                                              help_text='إن فُعّل، لا يدخل المشروع إلا عضو مسجل')
    is_active = models.BooleanField(default=True, verbose_name='مفعّل')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='أُنشئ في')

    class Meta:
        ordering = ['name']
        verbose_name = 'مشروع'
        verbose_name_plural = 'المشاريع'

    def __str__(self):
        return f'{self.icon} {self.name}' if self.icon else self.name

    @property
    def display_name_en(self):
        return self.name_en or self.name


class Membership(models.Model):
    """عضوية مستخدم (auth.User) داخل مشروع — بدور وصلاحيات مستقلة."""

    ROLE_MEMBER = 'member'
    ROLE_PROJECT_ADMIN = 'project_admin'
    ROLE_STAFF = 'staff'
    ROLE_SUPER_ADMIN = 'super_admin'
    ROLE_CHOICES = [
        (ROLE_MEMBER, 'عضو'),
        (ROLE_STAFF, 'موظف'),
        (ROLE_PROJECT_ADMIN, 'مدير المشروع'),
        (ROLE_SUPER_ADMIN, 'مدير المنصة'),
    ]

    STATUS_ACTIVE = 'active'
    STATUS_SUSPENDED = 'suspended'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'نشطة'),
        (STATUS_SUSPENDED, 'موقوفة'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='dalal_memberships', verbose_name='المستخدم')
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='memberships', verbose_name='المشروع')
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default=ROLE_MEMBER,
                            verbose_name='الدور')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE,
                              verbose_name='الحالة')
    permissions = models.JSONField(default=list, blank=True,
                                   verbose_name='صلاحيات إضافية')
    joined_at = models.DateTimeField(default=timezone.now, verbose_name='انضم في')

    class Meta:
        unique_together = ('user', 'project')
        ordering = ['-joined_at']
        verbose_name = 'عضوية'
        verbose_name_plural = 'العضويات'

    def __str__(self):
        return f'{self.user} — {self.project} ({self.get_role_display()})'

    @property
    def is_active(self):
        return self.status == self.STATUS_ACTIVE


class JoinRequest(models.Model):
    """طلب انضمام مستخدم إلى مشروع يتطلب عضوية."""

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'قيد المراجعة'),
        (STATUS_APPROVED, 'مقبول'),
        (STATUS_REJECTED, 'مرفوض'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='dalal_join_requests', verbose_name='المستخدم')
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='join_requests', verbose_name='المشروع')
    message = models.TextField(blank=True, verbose_name='رسالة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES,
                              default=STATUS_PENDING, verbose_name='الحالة')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL,
                                    related_name='reviewed_joins', verbose_name='راجعه')
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='رُوجع في')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='طُلب في')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'طلب انضمام'
        verbose_name_plural = 'طلبات الانضمام'

    def __str__(self):
        return f'{self.user} → {self.project} ({self.get_status_display()})'


class IdAuditLog(models.Model):
    """سجل العمليات الإدارية الحساسة في الهوية المركزية."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='id_audit_logs',
                              verbose_name='الفاعل')
    action = models.CharField(max_length=60, verbose_name='الإجراء')
    target_type = models.CharField(max_length=60, blank=True, verbose_name='نوع الهدف')
    target_id = models.CharField(max_length=60, blank=True, verbose_name='معرّف الهدف')
    details = models.JSONField(default=dict, blank=True, verbose_name='التفاصيل')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='في')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'سجل تدقيق الهوية'
        verbose_name_plural = 'سجلات تدقيق الهوية'

    def __str__(self):
        return f'{self.action} by {self.actor} @ {self.created_at:%Y-%m-%d %H:%M}'


class LoginEvent(models.Model):
    """حدث دخول/فشل دخول على البوابة المركزية — لمراقبة الأمان."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='login_events',
                             verbose_name='المستخدم')
    username_attempted = models.CharField(max_length=150, blank=True,
                                          verbose_name='اسم المستخدم')
    success = models.BooleanField(default=False, verbose_name='ناجح')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP')
    user_agent = models.CharField(max_length=300, blank=True, verbose_name='المتصفح')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='في')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['username_attempted', 'created_at']),
                   models.Index(fields=['ip_address', 'created_at'])]
        verbose_name = 'حدث دخول'
        verbose_name_plural = 'أحداث الدخول'

    def __str__(self):
        return f'{"OK" if self.success else "FAIL"} {self.username_attempted} @ {self.created_at:%Y-%m-%d %H:%M}'
