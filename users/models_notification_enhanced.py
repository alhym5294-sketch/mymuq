"""
IRAQ GYM - Enhanced Notification System Models
Models for notification preferences, scheduling, and smart notifications
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class NotificationPreference(models.Model):
    """تفضيلات الإشعارات"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences', verbose_name='المستخدم')
    
    # تفضيلات القنوات
    email_notifications = models.BooleanField(default=True, verbose_name='إشعارات البريد الإلكتروني')
    push_notifications = models.BooleanField(default=True, verbose_name='إشعارات Push')
    sms_notifications = models.BooleanField(default=False, verbose_name='إشعارات SMS')
    in_app_notifications = models.BooleanField(default=True, verbose_name='إشعارات التطبيق')
    
    # تفضيلات الأنواع
    notify_subscription = models.BooleanField(default=True, verbose_name='إشعارات الاشتراك')
    notify_payment = models.BooleanField(default=True, verbose_name='إشعارات الدفع')
    notify_attendance = models.BooleanField(default=True, verbose_name='إشعارات الحضور')
    notify_training = models.BooleanField(default=True, verbose_name='إشعارات التدريب')
    notify_promotions = models.BooleanField(default=False, verbose_name='إشعارات العروض')
    notify_social = models.BooleanField(default=True, verbose_name='إشعارات اجتماعية')
    
    # تفضيلات التوقيت
    quiet_hours_start = models.TimeField(blank=True, null=True, verbose_name='بداية الساعات الهادئة')
    quiet_hours_end = models.TimeField(blank=True, null=True, verbose_name='نهاية الساعات الهادئة')
    quiet_hours_enabled = models.BooleanField(default=False, verbose_name='تفعيل الساعات الهادئة')
    
    # تفضيلات الملخص
    daily_summary = models.BooleanField(default=False, verbose_name='ملخص يومي')
    weekly_summary = models.BooleanField(default=True, verbose_name='ملخص أسبوعي')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'تفضيلات الإشعارات'
        verbose_name_plural = 'تفضيلات الإشعارات'
    
    def __str__(self):
        return f'تفضيلات {self.user.username}'
    
    def is_quiet_hours(self):
        """التحقق من الوقت الحالي ضمن الساعات الهادئة"""
        if not self.quiet_hours_enabled:
            return False
        
        if not self.quiet_hours_start or not self.quiet_hours_end:
            return False
        
        current_time = timezone.now().time()
        
        if self.quiet_hours_start <= self.quiet_hours_end:
            return self.quiet_hours_start <= current_time <= self.quiet_hours_end
        else:
            # عبور منتصف الليل
            return current_time >= self.quiet_hours_start or current_time <= self.quiet_hours_end


class ScheduledNotification(models.Model):
    """إشعارات مجدولة"""
    NOTIFICATION_TYPES = [
        ('subscription_reminder', 'تذكير اشتراك'),
        ('payment_reminder', 'تذكير دفع'),
        ('attendance_reminder', 'تذكير حضور'),
        ('goal_reminder', 'تذكير هدف'),
        ('challenge_reminder', 'تذكير تحدي'),
        ('promotion', 'عرض خاص'),
        ('birthday', 'عيد ميلاد'),
        ('custom', 'مخصص'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_notifications', verbose_name='المستخدم')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES, verbose_name='نوع الإشعار')
    scheduled_time = models.DateTimeField(verbose_name='الوقت المجدول')
    is_sent = models.BooleanField(default=False, verbose_name='تم الإرسال')
    sent_at = models.DateTimeField(blank=True, null=True, verbose_name='وقت الإرسال')
    repeat_interval = models.CharField(
        max_length=20,
        choices=[
            ('none', 'بدون تكرار'),
            ('daily', 'يومي'),
            ('weekly', 'أسبوعي'),
            ('monthly', 'شهري'),
        ],
        default='none',
        verbose_name='فترة التكرار'
    )
    repeat_until = models.DateTimeField(blank=True, null=True, verbose_name='التكرار حتى')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'إشعار مجدول'
        verbose_name_plural = 'الإشعارات المجدولة'
        ordering = ['scheduled_time']
    
    def __str__(self):
        return f'{self.title} - {self.scheduled_time}'
    
    def is_due(self):
        """التحقق من أن الإشعار مستحق"""
        if self.is_sent:
            return False
        return timezone.now() >= self.scheduled_time
    
    def mark_as_sent(self):
        """تعليم الإشعار كمُرسل"""
        self.is_sent = True
        self.sent_at = timezone.now()
        self.save()
        
        # إذا كان مكرراً، جدول الإشعار التالي
        if self.repeat_interval != 'none':
            self.schedule_next()


class SmartNotificationRule(models.Model):
    """قواعد الإشعارات الذكية"""
    RULE_TYPES = [
        ('attendance_pattern', 'نمط الحضور'),
        ('progress_stagnation', 'توقف التقدم'),
        ('subscription_expiry', 'انتهاء اشتراك'),
        ('achievement_unlock', 'فتح إنجاز'),
        ('social_engagement', 'المشاركة الاجتماعية'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='اسم القاعدة')
    description = models.TextField(verbose_name='الوصف')
    rule_type = models.CharField(max_length=30, choices=RULE_TYPES, verbose_name='نوع القاعدة')
    conditions = models.JSONField(verbose_name='الشروط')
    notification_template = models.TextField(verbose_name='قالب الإشعار')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    priority = models.PositiveIntegerField(default=5, verbose_name='الأولوية')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'قاعدة إشعار ذكي'
        verbose_name_plural = 'قواعد الإشعارات الذكية'
        ordering = ['-priority', 'name']
    
    def __str__(self):
        return f'{self.name} - {self.get_rule_type_display()}'
    
    def evaluate(self, user):
        """تقييم القاعدة لمستخدم معين"""
        # تطبيق المنطق حسب نوع القاعدة
        if self.rule_type == 'attendance_pattern':
            return self.evaluate_attendance_pattern(user)
        elif self.rule_type == 'progress_stagnation':
            return self.evaluate_progress_stagnation(user)
        elif self.rule_type == 'subscription_expiry':
            return self.evaluate_subscription_expiry(user)
        return False
    
    def evaluate_attendance_pattern(self, user):
        """تقييم نمط الحضور"""
        from .models import Attendance
        from django.utils import timezone
        from datetime import timedelta
        
        # مثال: لم يحضر لمدة 7 أيام
        week_ago = timezone.now().date() - timedelta(days=7)
        attendance_count = Attendance.objects.filter(
            trainee=user,
            date__gte=week_ago
        ).count()
        
        return attendance_count == 0
    
    def evaluate_progress_stagnation(self, user):
        """تقييم توقف التقدم"""
        from .models import Progress
        from django.utils import timezone
        from datetime import timedelta
        
        # مثال: لم يسجل تقدم لمدة 30 يوم
        month_ago = timezone.now().date() - timedelta(days=30)
        progress_count = Progress.objects.filter(
            trainee=user,
            date__gte=month_ago
        ).count()
        
        return progress_count == 0
    
    def evaluate_subscription_expiry(self, user):
        """تقييم انتهاء الاشتراك"""
        from .models import Subscription
        
        subscription = Subscription.objects.filter(
            trainee=user,
            is_active=True
        ).first()
        
        if subscription and subscription.end_date:
            days_remaining = subscription.get_days_remaining()
            return days_remaining <= 7
        
        return False


class NotificationAnalytics(models.Model):
    """تحليلات الإشعارات"""
    notification = models.ForeignKey('Notification', on_delete=models.CASCADE, related_name='analytics', verbose_name='الإشعار')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    delivered_at = models.DateTimeField(blank=True, null=True, verbose_name='وقت التسليم')
    opened_at = models.DateTimeField(blank=True, null=True, verbose_name='وقت الفتح')
    clicked_at = models.DateTimeField(blank=True, null=True, verbose_name='وقت النقر')
    is_delivered = models.BooleanField(default=False, verbose_name='تم التسليم')
    is_opened = models.BooleanField(default=False, verbose_name='تم الفتح')
    is_clicked = models.BooleanField(default=False, verbose_name='تم النقر')
    
    class Meta:
        verbose_name = 'تحليلات إشعار'
        verbose_name_plural = 'تحليلات الإشعارات'
        unique_together = ['notification', 'user']
    
    def __str__(self):
        return f'{self.user.username} - {self.notification.title}'
