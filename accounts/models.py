from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, EmailValidator
from .validators import (
    validate_iraqi_phone, 
    validate_age_range, 
    validate_weight_range, 
    validate_height_range
)


class User(AbstractUser):
    """نموذج المستخدم المخصص مع حقول إضافية للنادي الرياضي"""
    ACCOUNT_TYPE_CHOICES = [
        ('trainee', 'متدرب'),
        ('trainer', 'مدرب'),
        ('gym_manager', 'مدير نادي'),
        ('gym', 'نادي رياضي'),
        ('store_owner', 'صاحب متجر'),
        ('salon_owner', 'صاحب صالون'),
    ]
    
    COUNTRY_CHOICES = [
        ('iraqi', 'عراقي'),
        ('non_iraqi', 'غير عراقي'),
    ]
    
    GOAL_CHOICES = [
        ('cutting', 'تنشيف'),
        ('bulking', 'تضخيم'),
        ('fitness', 'لياقة'),
    ]

    # Fix reverse accessor conflicts
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="custom_user_set",
        related_query_name="custom_user",
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="custom_user_set",
        related_query_name="custom_user",
    )

    account_type = models.CharField(
        max_length=15,
        choices=ACCOUNT_TYPE_CHOICES,
        default='trainee',
        verbose_name='نوع الحساب'
    )
    full_name = models.CharField(
        max_length=100, 
        blank=True, 
        null=True, 
        verbose_name='الاسم الكامل',
        help_text='الاسم الكامل للمستخدم'
    )
    age = models.PositiveIntegerField(
        blank=True, 
        null=True, 
        verbose_name='العمر',
        validators=[validate_age_range],
        help_text='العمر يجب أن يكون بين 10 و 100 سنة'
    )
    weight = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        blank=True, 
        null=True, 
        verbose_name='الوزن (كغم)',
        validators=[validate_weight_range],
        help_text='الوزن بالكيلوجرام (30-300 كجم)'
    )
    height = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        blank=True, 
        null=True, 
        verbose_name='الطول (سم)',
        validators=[validate_height_range],
        help_text='الطول بالسنتيمتر (100-250 سم)'
    )
    goal = models.CharField(
        max_length=20, 
        choices=GOAL_CHOICES, 
        blank=True, 
        null=True, 
        verbose_name='الهدف'
    )
    workout_days_per_week = models.PositiveIntegerField(
        blank=True, 
        null=True, 
        verbose_name='عدد أيام التمرين بالأسبوع',
        validators=[MinValueValidator(1), MaxValueValidator(7)],
        help_text='عدد أيام التمرين في الأسبوع (1-7)'
    )
    phone = models.CharField(
        max_length=20, 
        blank=True, 
        null=True, 
        verbose_name='رقم الهاتف',
        validators=[validate_iraqi_phone],
        help_text='رقم الهاتف العراقي (يبدأ بـ 07)'
    )
    country = models.CharField(
        max_length=20,
        choices=COUNTRY_CHOICES,
        default='iraqi',
        verbose_name='الجنسية'
    )
    governorate = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='المحافظة'
    )
    email = models.EmailField(
        blank=True, 
        null=True, 
        verbose_name='البريد الإلكتروني',
        validators=[EmailValidator(message='البريد الإلكتروني غير صحيح')],
        help_text='البريد الإلكتروني للمستخدم'
    )
    
    # حقول جديدة للمتدرب
    trainee_id = models.CharField(max_length=20, unique=True, blank=True, null=True, verbose_name='رقم المتدرب')
    membership_number = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name='رقم العضوية')
    qr_code = models.CharField(max_length=255, blank=True, null=True, verbose_name='رمز QR')
    is_active_member = models.BooleanField(default=True, verbose_name='عضو نشط')
    last_login_ip = models.GenericIPAddressField(blank=True, null=True, verbose_name='آخر IP للدخول')

    # حقول النادي الرياضي
    gym_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='اسم النادي')
    gym_address = models.TextField(blank=True, null=True, verbose_name='عنوان النادي')
    gym_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='هاتف النادي')
    gym_license = models.CharField(max_length=100, blank=True, null=True, verbose_name='رقم الترخيص')
    gym_owner_name = models.CharField(max_length=100, blank=True, null=True, verbose_name='اسم المالك')
    gym_capacity = models.PositiveIntegerField(blank=True, null=True, verbose_name='سعة النادي')
    gym_opening_hours = models.CharField(max_length=100, blank=True, null=True, verbose_name='ساعات العمل')
    gym_description = models.TextField(blank=True, null=True, verbose_name='وصف النادي')
    gym_is_approved = models.BooleanField(default=False, verbose_name='تمت الموافقة على النادي')
    gym_logo = models.ImageField(upload_to='gym_logos/', blank=True, null=True, verbose_name='شعار النادي')

    # العلاقات الهرمية
    gym = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='gym_users',
        verbose_name='النادي التابع له',
        limit_choices_to={'account_type': 'gym'}
    )
    manager = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='manager_users',
        verbose_name='المدير التابع له',
        limit_choices_to={'account_type': 'gym_manager'}
    )
    trainer = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='trainer_users',
        verbose_name='المدرب التابع له',
        limit_choices_to={'account_type': 'trainer'}
    )

    # صلاحيات الوصول
    can_access_all = models.BooleanField(default=False, verbose_name='يمكن الوصول للجميع')
    can_mark_attendance = models.BooleanField(default=False, verbose_name='يمكن تسجيل الحضور')
    can_manage_subscriptions = models.BooleanField(default=False, verbose_name='يمكن إدارة الاشتراكات')

    # النشاط الرياضي
    sport_category = models.ForeignKey(
        'admin_panel.SportCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='النشاط الرياضي',
        related_name='users'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'مستخدم'
        verbose_name_plural = 'المستخدمين'
    
    def __str__(self):
        return self.username
    
    def save(self, *args, **kwargs):
        """حفظ المستخدم مع إنشاء رقم المتدرب تلقائياً"""
        if self.account_type == 'trainee' and not self.trainee_id:
            self.trainee_id = self.generate_trainee_id()
        if not self.membership_number:
            self.membership_number = self.generate_membership_number()
        super().save(*args, **kwargs)
    
    def generate_trainee_id(self):
        """إنشاء رقم متدرب فريد"""
        import random
        import string
        
        # إنشاء رقم مكون من 6 أرقام
        while True:
            trainee_id = f"T{random.randint(100000, 999999)}"
            if not User.objects.filter(trainee_id=trainee_id).exists():
                return trainee_id
    
    def generate_membership_number(self):
        """إنشاء رقم عضوية فريد"""
        import random
        import string
        
        # إنشاء رقم عضوية مكون من حرف و 8 أرقام
        while True:
            membership_number = f"M{random.randint(10000000, 99999999)}"
            if not User.objects.filter(membership_number=membership_number).exists():
                return membership_number
    
    def get_subscription_status(self):
        """الحصول على حالة الاشتراك"""
        if self.account_type != 'trainee':
            return 'not_applicable'

        from users.models import Subscription
        subscription = Subscription.objects.filter(
            trainee=self,
            is_active=True
        ).first()
        if not subscription:
            return 'no_subscription'
        if subscription.is_expired():
            return 'expired'
        if subscription.get_days_remaining() <= 7:
            return 'expiring_soon'
        return 'active'
    
    def can_login(self):
        """التحقق من إمكانية تسجيل الدخول"""
        if not self.is_active:
            return False
        
        # إذا كان يمكن الوصول للجميع
        if self.can_access_all:
            return True
        
        # التحقق من حالة الاشتراك للمتدرب
        if self.account_type == 'trainee':
            status = self.get_subscription_status()
            return status in ['active', 'expiring_soon']
        
        # المدرب يمكنه الدخول دائماً
        return True


class Governorate(models.Model):
    """نموذج المحافظات للمستخدمين العراقيين"""
    name = models.CharField(max_length=50, verbose_name='اسم المحافظة')
    code = models.CharField(max_length=10, unique=True, verbose_name='رمز المحافظة')
    
    class Meta:
        verbose_name = 'محافظة'
        verbose_name_plural = 'المحافظات'
    
    def __str__(self):
        return self.name
