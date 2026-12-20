from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class SportCategory(models.Model):
    """تصنيفات الأنشطة الرياضية"""
    name_ar = models.CharField(max_length=100, verbose_name='الاسم بالعربية')
    name_en = models.CharField(max_length=100, blank=True, null=True, verbose_name='الاسم بالإنجليزية')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    icon = models.CharField(max_length=50, blank=True, verbose_name='الأيقونة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'نشاط رياضي'
        verbose_name_plural = 'الأنشطة الرياضية'

    def __str__(self):
        return self.name_ar


class Announcement(models.Model):
    """الإعلانات"""
    PRIORITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
    ]

    title = models.CharField(max_length=200, verbose_name='العنوان')
    content = models.TextField(verbose_name='المحتوى')
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='الأولوية'
    )
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'إعلان'
        verbose_name_plural = 'الإعلانات'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class TrainerAccountRequest(models.Model):
    """طلبات حسابات المدربين"""
    STATUS_CHOICES = [
        ('pending', 'معلق'),
        ('approved', 'مقبول'),
        ('rejected', 'مرفوض'),
    ]

    full_name = models.CharField(max_length=100, verbose_name='الاسم الكامل')
    username = models.CharField(max_length=50, unique=True, verbose_name='اسم المستخدم')
    email = models.EmailField(verbose_name='البريد الإلكتروني')
    phone = models.CharField(max_length=20, verbose_name='رقم الهاتف')
    specialty = models.CharField(max_length=100, blank=True, null=True, verbose_name='التخصص')
    experience_years = models.PositiveIntegerField(blank=True, null=True, verbose_name='سنوات الخبرة')
    sport_category = models.ForeignKey(
        SportCategory,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='النشاط الرياضي'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='الحالة'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'طلب حساب مدرب'
        verbose_name_plural = 'طلبات حسابات المدربين'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} - {self.get_status_display()}"


class Report(models.Model):
    """نموذج التقارير المتقدمة"""
    REPORT_TYPE_CHOICES = [
        ('revenue', 'تقرير الإيرادات'),
        ('attendance', 'تقرير الحضور'),
        ('gym_performance', 'تقرير أداء النوادي'),
        ('trainer_performance', 'تقرير أداء المدربين'),
        ('trainee_progress', 'تقرير تقدم المتدربين'),
        ('subscription', 'تقرير الاشتراكات'),
    ]

    STATUS_CHOICES = [
        ('pending', 'قيد المعالجة'),
        ('completed', 'مكتمل'),
        ('failed', 'فشل'),
    ]

    report_type = models.CharField(
        max_length=50,
        choices=REPORT_TYPE_CHOICES,
        verbose_name='نوع التقرير'
    )
    title = models.CharField(max_length=200, verbose_name='عنوان التقرير')
    description = models.TextField(blank=True, verbose_name='وصف التقرير')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='الحالة'
    )
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='admin_panel_reports',
        verbose_name='أنشأ بواسطة'
    )
    file_path = models.CharField(max_length=500, blank=True, verbose_name='مسار الملف')
    parameters = models.JSONField(default=dict, verbose_name='المعاملات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقرير'
        verbose_name_plural = 'التقارير'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.get_report_type_display()}"


class AdminNotification(models.Model):
    """نموذج الإشعارات للنظام"""
    NOTIFICATION_TYPE_CHOICES = [
        ('subscription_expiry', 'انتهاء الاشتراك'),
        ('payment_reminder', 'تذكير بالدفع'),
        ('attendance_reminder', 'تذكير بالحضور'),
        ('gym_approval', 'موافقة النادي'),
        ('trainer_request', 'طلب مدرب'),
        ('system', 'نظام'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ]

    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPE_CHOICES,
        verbose_name='نوع الإشعار'
    )
    title = models.CharField(max_length=200, verbose_name='عنوان الإشعار')
    message = models.TextField(verbose_name='رسالة الإشعار')
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='الأولوية'
    )
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='admin_notifications',
        verbose_name='المستلم'
    )
    is_read = models.BooleanField(default=False, verbose_name='تم القراءة')
    link = models.CharField(max_length=500, blank=True, verbose_name='رابط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إشعار إداري'
        verbose_name_plural = 'الإشعارات الإدارية'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.recipient.username}"


class Review(models.Model):
    """نموذج التقييمات والمراجعات"""
    REVIEW_TYPE_CHOICES = [
        ('gym', 'تقييم نادي'),
        ('trainer', 'تقييم مدرب'),
        ('service', 'تقييم خدمة'),
    ]

    review_type = models.CharField(
        max_length=20,
        choices=REVIEW_TYPE_CHOICES,
        verbose_name='نوع التقييم'
    )
    reviewer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='given_reviews',
        verbose_name='المقيم'
    )
    target_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_reviews',
        null=True,
        blank=True,
        verbose_name='المستهدف'
    )
    gym = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='gym_reviews',
        null=True,
        blank=True,
        verbose_name='النادي'
    )
    rating = models.PositiveIntegerField(
        verbose_name='التقييم',
        help_text='من 1 إلى 5'
    )
    comment = models.TextField(verbose_name='التعليق')
    is_approved = models.BooleanField(default=False, verbose_name='تمت الموافقة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقييم'
        verbose_name_plural = 'التقييمات'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reviewer.username} - {self.rating} نجوم"
