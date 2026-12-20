from django.db import models
from django.utils import timezone
from accounts.models import User
from coaches.models import TrainingProgram, DietPlan
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from .validators import (
    validate_subscription_price,
    validate_payment_amount,
    validate_body_fat_percentage,
    validate_muscle_mass,
    validate_promo_code,
    validate_discount_percentage,
    validate_experience_years,
    validate_rating
)


class TraineeProfile(models.Model):
    """ملف المتدرب الشخصي مع المعلومات البدنية والصحية"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='trainee_profile', verbose_name='المستخدم')
    height = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الطول (سم)')
    weight = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='الوزن (كجم)')
    age = models.PositiveIntegerField(blank=True, null=True, verbose_name='العمر')
    goal = models.TextField(blank=True, null=True, verbose_name='الهدف')
    health_notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات صحية')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'ملف المتدرب'
        verbose_name_plural = 'ملفات المتدربين'
    
    def __str__(self):
        return f'متدرب: {self.user.username}'


class Attendance(models.Model):
    """سجل الحضور"""
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances', verbose_name='المتدرب')
    date = models.DateField(auto_now_add=True, verbose_name='التاريخ')
    time = models.TimeField(auto_now_add=True, verbose_name='الوقت')
    status = models.CharField(
        max_length=20,
        choices=[
            ('present', 'حاضر'),
            ('absent', 'غائب'),
            ('late', 'متأخر'),
        ],
        default='present',
        verbose_name='الحالة'
    )
    check_in_time = models.TimeField(blank=True, null=True, verbose_name='وقت الدخول')
    check_out_time = models.TimeField(blank=True, null=True, verbose_name='وقت الخروج')
    check_in_method = models.CharField(
        max_length=20,
        choices=[
            ('manual', 'يدوي'),
            ('barcode_scanner', 'ماسح الباركود'),
        ],
        default='manual',
        verbose_name='طريقة تسجيل الحضور'
    )
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')

    class Meta:
        verbose_name = 'حضور'
        verbose_name_plural = 'سجل الحضور'
        ordering = ['-date', '-time']
        indexes = [
            models.Index(fields=['trainee', 'date']),
            models.Index(fields=['date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.trainee.username} - {self.date}'

    def save(self, *args, **kwargs):
        """حفظ الحضور مع إضافة نقاط ولاء"""
        super().save(*args, **kwargs)

        # إضافة نقاط ولاء عند الحضور
        if self.trainee.account_type == 'trainee' and self.status == 'present':
            loyalty, created = LoyaltyPoints.objects.get_or_create(user=self.trainee)
            # نقطة واحدة لكل حضور
            loyalty.add_points(1, reason='حضور يومي')


class Progress(models.Model):
    """تتبع التقدم"""
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='progress_records', verbose_name='المتدرب')
    date = models.DateField(auto_now_add=True, verbose_name='التاريخ')
    weight = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        blank=True, 
        null=True, 
        verbose_name='الوزن (كجم)',
        validators=[MinValueValidator(Decimal('30')), MaxValueValidator(Decimal('300'))],
        help_text='الوزن بالكيلوجرام (30-300 كجم)'
    )
    body_fat = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        blank=True, 
        null=True, 
        verbose_name='نسبة الدهون (%)',
        validators=[validate_body_fat_percentage],
        help_text='نسبة الدهون في الجسم (3-50%)'
    )
    muscle_mass = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        blank=True, 
        null=True, 
        verbose_name='كتلة العضلات (كجم)',
        validators=[validate_muscle_mass],
        help_text='كتلة العضلات بالكيلوجرام (10-100 كجم)'
    )
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    
    class Meta:
        verbose_name = 'تقدم'
        verbose_name_plural = 'سجل التقدم'
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.date}'


class Subscription(models.Model):
    """الاشتراكات مع الأسعار المحددة"""
    PLAN_CHOICES = [
        ('daily', 'يومي - 1,500 د.ع'),
        ('monthly', 'شهري - 25,000 د.ع'),
        ('quarterly', 'ربع سنوي - 75,000 د.ع'),
        ('half_yearly', 'نصف سنوي - 150,000 د.ع'),
        ('yearly', 'سنوي - 300,000 د.ع'),
    ]
    
    # الأسعار الثابتة (بالدينار العراقي)
    PRICES = {
        'daily': 1500,
        'monthly': 25000,
        'quarterly': 75000,
        'half_yearly': 150000,
        'yearly': 300000,
    }

    # عدد الأيام لكل نوع اشتراك - يُستخدم عند غياب تاريخ الانتهاء
    PLAN_DAYS = {
        'daily': 1,
        'monthly': 30,
        'quarterly': 90,
        'half_yearly': 180,
        'yearly': 365,
    }
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions', verbose_name='المتدرب')
    plan_type = models.CharField(max_length=20, choices=PLAN_CHOICES, default='monthly', verbose_name='نوع الاشتراك')
    start_date = models.DateField(default=timezone.now, verbose_name='تاريخ البدء')
    end_date = models.DateField(verbose_name='تاريخ الانتهاء', blank=True, null=True)
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name='السعر (د.ع)',
        validators=[validate_subscription_price],
        help_text='السعر بالدينار العراقي'
    )
    paid_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0, 
        verbose_name='المبلغ المدفوع (د.ع)',
        validators=[MinValueValidator(Decimal('0'))],
        help_text='المبلغ المدفوع من إجمالي السعر'
    )
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    is_paid = models.BooleanField(default=False, verbose_name='مدفوع بالكامل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'اشتراك'
        verbose_name_plural = 'الاشتراكات'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['trainee', 'is_active']),
            models.Index(fields=['end_date']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f'{self.trainee.username} - {self.get_plan_type_display()}'
    
    def calculate_price(self):
        """حساب السعر تلقائياً حسب نوع الاشتراك"""
        return self.PRICES.get(self.plan_type, 25000)
    
    def get_remaining_amount(self):
        """حساب المبلغ المتبقي"""
        return self.price - self.paid_amount
    
    def update_payment_status(self):
        """تحديث حالة الدفع"""
        self.is_paid = self.paid_amount >= self.price
        self.save(update_fields=['is_paid'])

    def get_days_remaining(self):
        """عدد الأيام المتبقية على الانتهاء، و0 عند غياب تاريخ الانتهاء"""
        if not self.end_date:
            return 0
        return (self.end_date - timezone.now().date()).days

    def is_expired(self):
        """التحقق من انتهاء مدة الاشتراك"""
        if self.end_date:
            return timezone.now().date() > self.end_date
        return False
    
    def save(self, *args, **kwargs):
        """حفظ الاشتراك مع حساب السعر تلقائياً"""
        if not self.price:
            self.price = self.calculate_price()
        super().save(*args, **kwargs)


class AssignedProgram(models.Model):
    """البرامج المخصصة للمتدرب"""
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_programs', verbose_name='المتدرب')
    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, verbose_name='البرنامج')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_programs_as_trainer', verbose_name='المدرب')
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التخصيص')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    
    class Meta:
        verbose_name = 'برنامج مخصص'
        verbose_name_plural = 'البرامج المخصصة'
        unique_together = ['trainee', 'program']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.program.name}'


class Payment(models.Model):
    """سجل المدفوعات المالية"""
    PAYMENT_METHODS = [
        ('cash', 'نقدي'),
        ('card', 'بطاقة'),
        ('transfer', 'تحويل بنكي'),
    ]

    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments', verbose_name='المتدرب')
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='payments', verbose_name='الاشتراك', blank=True, null=True)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='المبلغ (د.ع)',
        validators=[validate_payment_amount],
        help_text='مبلغ الدفعة بالدينار العراقي'
    )
    payment_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الدفع')
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS, default='cash', verbose_name='طريقة الدفع')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='received_payments', verbose_name='استلم من قبل', blank=True, null=True)

    class Meta:
        verbose_name = 'دفعة'
        verbose_name_plural = 'المدفوعات'

    def save(self, *args, **kwargs):
        """حفظ الدفعة مع إضافة نقاط ولاء تلقائياً"""
        super().save(*args, **kwargs)

        # إضافة نقاط ولاء عند الدفع
        if self.trainee.account_type == 'trainee':
            loyalty, created = LoyaltyPoints.objects.get_or_create(user=self.trainee)
            # نقطة لكل 1000 د.ع
            points_to_add = int(self.amount / 1000)
            if points_to_add > 0:
                loyalty.add_points(points_to_add, reason=f'دفعة اشتراك: {self.amount} د.ع')


class LoyaltyPoints(models.Model):
    """نظام نقاط الولاء"""
    TIER_CHOICES = [
        ('bronze', 'برونزي'),
        ('silver', 'فضي'),
        ('gold', 'ذهبي'),
        ('platinum', 'بلاتيني'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='loyalty_points', verbose_name='المستخدم')
    points = models.PositiveIntegerField(default=0, verbose_name='نقاط الولاء')
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='bronze', verbose_name='المستوى')
    total_points_earned = models.PositiveIntegerField(default=0, verbose_name='إجمالي النقاط المكتسبة')
    total_points_redeemed = models.PositiveIntegerField(default=0, verbose_name='إجمالي النقاط المستبدلة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'نقاط ولاء'
        verbose_name_plural = 'نقاط الولاء'

    def __str__(self):
        return f'{self.user.username} - {self.points} نقطة ({self.get_tier_display()})'

    def add_points(self, points, reason=''):
        """إضافة نقاط"""
        self.points += points
        self.total_points_earned += points
        self.update_tier()
        self.save()

        # إنشاء سجل النقاط
        PointsTransaction.objects.create(
            loyalty=self,
            points=points,
            transaction_type='earned',
            reason=reason
        )

    def redeem_points(self, points, reason=''):
        """استبدال النقاط"""
        if self.points >= points:
            self.points -= points
            self.total_points_redeemed += points
            self.update_tier()
            self.save()

            # إنشاء سجل النقاط
            PointsTransaction.objects.create(
                loyalty=self,
                points=points,
                transaction_type='redeemed',
                reason=reason
            )
            return True
        return False

    def update_tier(self):
        """تحديث المستوى حسب النقاط"""
        if self.total_points_earned >= 10000:
            self.tier = 'platinum'
        elif self.total_points_earned >= 5000:
            self.tier = 'gold'
        elif self.total_points_earned >= 2000:
            self.tier = 'silver'
        else:
            self.tier = 'bronze'

    def get_discount_percentage(self):
        """الحصول على نسبة الخصم حسب المستوى"""
        tier_discounts = {
            'bronze': 0,
            'silver': 5,
            'gold': 10,
            'platinum': 15,
        }
        return tier_discounts.get(self.tier, 0)


class PointsTransaction(models.Model):
    """سجل معاملات النقاط"""
    TRANSACTION_TYPES = [
        ('earned', 'مكتسبة'),
        ('redeemed', 'مستبدلة'),
        ('expired', 'منتهية'),
    ]

    loyalty = models.ForeignKey(LoyaltyPoints, on_delete=models.CASCADE, related_name='transactions', verbose_name='نقاط الولاء')
    points = models.PositiveIntegerField(verbose_name='عدد النقاط')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, default='earned', verbose_name='نوع المعاملة')
    reason = models.CharField(max_length=200, blank=True, null=True, verbose_name='السبب')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ المعاملة')

    class Meta:
        verbose_name = 'معاملة نقاط'
        verbose_name_plural = 'معاملات النقاط'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.loyalty.user.username} - {self.points} ({self.get_transaction_type_display()})'


class Reward(models.Model):
    """المكافآت القابلة للاستبدال"""
    REWARD_TYPES = [
        ('discount', 'خصم'),
        ('service', 'خدمة مجانية'),
        ('product', 'منتج'),
    ]

    name = models.CharField(max_length=200, verbose_name='اسم المكافأة')
    description = models.TextField(verbose_name='الوصف')
    points_required = models.PositiveIntegerField(verbose_name='النقاط المطلوبة')
    reward_type = models.CharField(max_length=20, choices=REWARD_TYPES, default='discount', verbose_name='نوع المكافأة')
    discount_percentage = models.PositiveIntegerField(blank=True, null=True, verbose_name='نسبة الخصم')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    image = models.URLField(blank=True, null=True, verbose_name='صورة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'مكافأة'
        verbose_name_plural = 'المكافآت'
        ordering = ['points_required']

    def __str__(self):
        return f'{self.name} - {self.points_required} نقطة'


class TrainerRequest(models.Model):
    """طلبات تحويل المتدرب إلى مدرب"""
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('approved', 'تم القبول'),
        ('rejected', 'تم الرفض'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trainer_requests', verbose_name='المتدرب', blank=True, null=True)
    experience_years = models.PositiveIntegerField(
        default=0,
        verbose_name='سنوات الخبرة',
        validators=[validate_experience_years],
        help_text='عدد سنوات الخبرة في التدريب (0-50 سنة)'
    )
    specialty = models.CharField(max_length=100, default='', verbose_name='التخصص')
    bio = models.TextField(default='', verbose_name='نبذة')
    certifications = models.TextField(blank=True, null=True, verbose_name='الشهادات')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'طلب مدرب'
        verbose_name_plural = 'طلبات المدربين'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.trainee.username} - {self.get_status_display()}'


class Notification(models.Model):
    """نظام الإشعارات للمتدربين"""
    NOTIFICATION_TYPES = [
        ('subscription_expiring', 'اشتراك على وشك الانتهاء'),
        ('subscription_expired', 'اشتراك منتهي'),
        ('payment_reminder', 'تذكير بالدفع'),
        ('attendance_marked', 'تم تسجيل الحضور'),
        ('trainer_message', 'رسالة من المدرب'),
        ('system', 'إشعار نظام'),
    ]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name='المتدرب')
    title = models.CharField(max_length=200, verbose_name='العنوان')
    message = models.TextField(verbose_name='الرسالة')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES, default='system', verbose_name='نوع الإشعار')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'إشعار'
        verbose_name_plural = 'الإشعارات'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['trainee', 'is_read']),
            models.Index(fields=['is_read']),
            models.Index(fields=['notification_type']),
        ]
    
    def __str__(self):
        return f'{self.trainee.username} - {self.title}'


class PromoCode(models.Model):
    """أكواد الخصم"""
    code = models.CharField(
        max_length=50, 
        unique=True, 
        verbose_name='الكود',
        validators=[validate_promo_code],
        help_text='كود الخصم (أحرف كبيرة وأرقام، 4-20 حرف)'
    )
    description = models.CharField(max_length=200, verbose_name='الوصف')
    discount_percent = models.PositiveIntegerField(
        default=10,
        verbose_name='نسبة الخصم %',
        validators=[validate_discount_percentage],
        help_text='نسبة الخصم من 1% إلى 100%'
    )
    valid_from = models.DateTimeField(default=timezone.now, verbose_name='صالح من')
    valid_until = models.DateTimeField(default=timezone.now, verbose_name='صالح حتى')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    max_uses = models.PositiveIntegerField(blank=True, null=True, verbose_name='أقصى عدد استخدامات')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_promos', verbose_name='تم الإنشاء بواسطة', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'كود خصم'
        verbose_name_plural = 'أكواد الخصم'
    
    def __str__(self):
        return f'{self.code} - {self.discount_percent}%'

    def is_valid(self, user=None, plan_type=None, subscription_value=None):
        """صلاحية الكود حسب الحقول المخزنة عليه فقط: (صالح، رسالة).

        user/plan_type/subscription_value غير مقروءة هنا لأن النموذج لا يقيّد
        خطة أو عميل معين — تُترك لمطابقة استدعاء الـview.
        """
        now = timezone.now()
        if not self.is_active:
            return False, 'الكود غير مفعّل'
        if now < self.valid_from:
            return False, 'الكود غير مفعّل بعد'
        if now > self.valid_until:
            return False, 'انتهت صلاحية الكود'
        if self.max_uses is not None:
            used = PromoCodeUsage.objects.filter(promo=self).count()
            if used >= self.max_uses:
                return False, 'تم استنفاد عدد الاستخدامات المسموح'
        return True, 'الكود صالح'

    def calculate_discount(self, subscription_value):
        """مبلغ الخصم المحسوب من النسبة، مقرب لأقرب فلسين."""
        value = Decimal(str(subscription_value or 0))
        return (value * Decimal(self.discount_percent) / Decimal('100')).quantize(Decimal('0.01'))


class PromoCodeUsage(models.Model):
    """استخدامات أكواد الخصم"""
    promo = models.ForeignKey(PromoCode, on_delete=models.CASCADE, related_name='usages', verbose_name='كود الخصم', blank=True, null=True)
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='promo_usages', verbose_name='المتدرب', blank=True, null=True)
    subscription = models.ForeignKey('Subscription', on_delete=models.CASCADE, verbose_name='الاشتراك', blank=True, null=True)
    used_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الاستخدام')
    
    class Meta:
        verbose_name = 'استخدام كود'
        verbose_name_plural = 'استخدامات الأكواد'
    
    def __str__(self):
        return f'{self.trainee.username} - {self.promo.code}'


class DigitalMembershipCard(models.Model):
    """البطاقة الرقمية للعضوية"""
    trainee = models.OneToOneField(User, on_delete=models.CASCADE, related_name='digital_card', verbose_name='المتدرب', blank=True, null=True)
    card_number = models.CharField(max_length=50, unique=True, default='', verbose_name='رقم البطاقة')
    qr_code = models.TextField(default='', verbose_name='QR Code')
    is_active = models.BooleanField(default=True, verbose_name='نشطة')
    expiry_date = models.DateField(null=True, blank=True, verbose_name='تاريخ الانتهاء')
    usage_count = models.PositiveIntegerField(default=0, verbose_name='عدد مرات الاستخدام')
    last_used = models.DateTimeField(null=True, blank=True, verbose_name='آخر استخدام')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'بطاقة رقمية'
        verbose_name_plural = 'البطاقات الرقمية'
    
    def __str__(self):
        return f'{self.trainee.username} - {self.card_number}'

    def generate_card_number(self):
        """توليد رقم بطاقة فريد"""
        import random
        while True:
            candidate = f'GYM-{random.randint(100000, 999999)}'
            if not DigitalMembershipCard.objects.filter(card_number=candidate).exists():
                self.card_number = candidate
                return candidate

    def generate_qr(self):
        """توليد صورة QR كـ data URI نصي"""
        import base64
        import io
        import qrcode
        buffer = io.BytesIO()
        qrcode.make(self.card_number).save(buffer, format='PNG')
        self.qr_code = 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()
        return self.qr_code

    def mark_usage(self):
        """تسجيل استخدام البطاقة"""
        self.usage_count += 1
        self.last_used = timezone.now()
        self.save(update_fields=['usage_count', 'last_used'])


class SubscriptionFreeze(models.Model):
    """طلبات تجميد الاشتراك"""
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('approved', 'تم القبول'),
        ('rejected', 'تم الرفض'),
    ]
    
    subscription = models.ForeignKey('Subscription', on_delete=models.CASCADE, related_name='freezes', verbose_name='الاشتراك', blank=True, null=True)
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='freeze_requests', verbose_name='المتدرب', blank=True, null=True)
    start_date = models.DateField(default=timezone.now, verbose_name='تاريخ البدء')
    end_date = models.DateField(default=timezone.now, verbose_name='تاريخ الانتهاء')
    days = models.PositiveIntegerField(default=0, verbose_name='عدد الأيام')
    reason = models.TextField(blank=True, null=True, verbose_name='السبب')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    
    class Meta:
        verbose_name = 'طلب تجميد'
        verbose_name_plural = 'طلبات التجميد'
    
    def __str__(self):
        return f'{self.trainee.username} - {self.days} يوم'


class SubscriptionExtension(models.Model):
    """تمديدات الاشتراك"""
    subscription = models.ForeignKey('Subscription', on_delete=models.CASCADE, related_name='extensions', verbose_name='الاشتراك', blank=True, null=True)
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='extensions', verbose_name='المتدرب', blank=True, null=True)
    days = models.PositiveIntegerField(default=0, verbose_name='عدد الأيام')
    reason = models.TextField(blank=True, null=True, verbose_name='السبب')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='approved_extensions', verbose_name='تم التمديد بواسطة', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التمديد')
    
    class Meta:
        verbose_name = 'تمديد اشتراك'
        verbose_name_plural = 'تمديدات الاشتراكات'
    
    def __str__(self):
        return f'{self.trainee.username} +{self.days} يوم'


class SystemLog(models.Model):
    """سجل أحداث النظام"""
    ACTION_TYPES = [
        ('login', 'تسجيل دخول'),
        ('logout', 'تسجيل خروج'),
        ('attendance', 'حضور'),
        ('payment', 'دفع'),
        ('create', 'إنشاء'),
        ('update', 'تحديث'),
        ('delete', 'حذف'),
        ('error', 'خطأ'),
        ('warning', 'تحذير'),
        ('info', 'معلومة'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='system_logs', verbose_name='المستخدم', blank=True, null=True)
    action = models.CharField(max_length=30, choices=ACTION_TYPES, default='info', verbose_name='الحدث')
    description = models.TextField(default='', verbose_name='الوصف')
    ip_address = models.CharField(max_length=50, blank=True, null=True, verbose_name='عنوان IP')
    device_info = models.CharField(max_length=200, blank=True, null=True, verbose_name='معلومات الجهاز')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')
    
    class Meta:
        verbose_name = 'سجل نظام'
        verbose_name_plural = 'سجلات النظام'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.action} - {self.created_at}'


class WorkoutLog(models.Model):
    """سجل التمارين اليومية للمتدرب"""
    WORKOUT_TYPES = [
        ('cardio', 'كارديو'),
        ('strength', 'تمارين القوة'),
        ('flexibility', 'مرونة'),
        ('endurance', 'تحمل'),
        ('hiit', 'HIIT'),
        ('sports', 'رياضة'),
        ('other', 'أخرى'),
    ]
    
    FEELING_CHOICES = [(i, f'{i}/10') for i in range(1, 11)]
    
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workout_logs', verbose_name='المتدرب')
    date = models.DateField(auto_now_add=True, verbose_name='التاريخ')
    workout_type = models.CharField(max_length=20, choices=WORKOUT_TYPES, verbose_name='نوع التمرين')
    duration_minutes = models.PositiveIntegerField(verbose_name='المدة (دقيقة)')
    exercises = models.TextField(verbose_name='التمارين المنجزة')
    sets_completed = models.PositiveIntegerField(default=0, verbose_name='المجموعات')
    reps_completed = models.PositiveIntegerField(default=0, verbose_name='التكرارات')
    weight_used = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, verbose_name='الوزن المستخدم (كجم)')
    calories_burned = models.PositiveIntegerField(blank=True, null=True, verbose_name='السعرات المحروقة')
    heart_rate_avg = models.PositiveIntegerField(blank=True, null=True, verbose_name='معدل ضربات القلب')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    feeling_rating = models.PositiveIntegerField(choices=FEELING_CHOICES, blank=True, null=True, verbose_name='تقييم الشعور')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'سجل تمرين'
        verbose_name_plural = 'سجلات التمارين'
        ordering = ['-date', '-created_at']
        unique_together = [('trainee', 'date', 'workout_type')]
    
    def __str__(self):
        return f'{self.trainee.username} - {self.get_workout_type_display()} - {self.date}'


class TrainerEarning(models.Model):
    """أرباح المدرب من الاشتراكات"""
    EARNING_TYPES = [
        ('subscription', 'عمولة اشتراك'),
        ('bonus', 'مكافأة'),
        ('other', 'أخرى'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='earnings', verbose_name='المدرب', blank=True, null=True)
    subscription = models.ForeignKey('Subscription', on_delete=models.CASCADE, related_name='trainer_earnings', verbose_name='الاشتراك', blank=True, null=True)
    payment = models.OneToOneField('Payment', on_delete=models.SET_NULL, related_name='trainer_earning', verbose_name='الدفعة', blank=True, null=True, help_text='الدفعة التي ولّدت هذه العمولة')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='المبلغ')
    earning_type = models.CharField(max_length=20, choices=EARNING_TYPES, default='subscription', verbose_name='نوع العمولة')
    is_paid = models.BooleanField(default=False, verbose_name='تم الدفع')
    paid_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الدفع')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'ربح المدرب'
        verbose_name_plural = 'أرباح المدربين'
        ordering = ['-created_at']
    
    def __str__(self):
        trainer_name = self.trainer.username if self.trainer_id else 'بدون مدرب'
        return f'{trainer_name} - {self.amount} د.ع'





class Achievement(models.Model):
    """الإنجازات والمكافآت"""
    ACHIEVEMENT_TYPES = [
        ('attendance', 'حضور'),
        ('workout', 'تمرين'),
        ('payment', 'دفع'),
        ('referral', 'إحالة'),
        ('milestone', 'إنجاز'),
        ('special', 'خاص'),
    ]

    name = models.CharField(max_length=100, verbose_name='اسم الإنجاز')
    name_ar = models.CharField(max_length=100, verbose_name='الاسم بالعربية')
    description = models.TextField(verbose_name='الوصف')
    description_ar = models.TextField(verbose_name='الوصف بالعربية')
    achievement_type = models.CharField(max_length=20, choices=ACHIEVEMENT_TYPES, verbose_name='نوع الإنجاز')
    points_reward = models.PositiveIntegerField(default=0, verbose_name='نقاط المكافأة')
    icon = models.CharField(max_length=50, blank=True, null=True, verbose_name='الأيقونة (FontAwesome)')
    badge_image = models.URLField(blank=True, null=True, verbose_name='صورة الشارة')
    condition = models.TextField(verbose_name='شرط الإنجاز (JSON)')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'إنجاز'
        verbose_name_plural = 'الإنجازات'

    def __str__(self):
        return self.name_ar


class UserAchievement(models.Model):
    """إنجازات المستخدم"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='achievements', verbose_name='المستخدم')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='user_achievements', verbose_name='الإنجاز')
    unlocked_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الفتح')
    progress = models.PositiveIntegerField(default=0, verbose_name='التقدم')
    is_completed = models.BooleanField(default=False, verbose_name='مكتمل')

    class Meta:
        verbose_name = 'إنجاز مستخدم'
        verbose_name_plural = 'إنجازات المستخدمين'
        unique_together = ['user', 'achievement']

    def __str__(self):
        return f'{self.user.username} - {self.achievement.name_ar}'


class RewardRedemption(models.Model):
    """استبدال المكافآت"""
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('approved', 'تمت الموافقة'),
        ('rejected', 'مرفوض'),
        ('completed', 'مكتمل'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reward_redemptions', verbose_name='المستخدم')
    reward = models.ForeignKey(Reward, on_delete=models.CASCADE, related_name='redemptions', verbose_name='المكافأة')
    points_used = models.PositiveIntegerField(verbose_name='النقاط المستخدمة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='processed_redemptions', verbose_name='تم المعالجة بواسطة', blank=True, null=True)
    processed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ المعالجة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')

    class Meta:
        verbose_name = 'استبدال مكافأة'
        verbose_name_plural = 'استبدالات المكافآت'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.reward.name}'


class FaceRecognitionProfile(models.Model):
    """ملف التعرف على الوجه للمستخدمين"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='face_profile', verbose_name='المستخدم')
    face_encoding = models.TextField(blank=True, null=True, verbose_name='ترميز الوجه (Face Encoding)')
    face_image = models.TextField(blank=True, null=True, verbose_name='صورة الوجه (Base64)')
    face_hash = models.CharField(max_length=255, unique=True, blank=True, null=True, verbose_name='هاش الوجه')
    is_enabled = models.BooleanField(default=False, verbose_name='مفعل')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='آخر تحديث')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'ملف الوجه'
        verbose_name_plural = 'ملفات الوجه'

    def __str__(self):
        return f'ملف الوجه: {self.user.username}'

    def generate_face_hash(self):
        """توليد hash فريد للوجه"""
        import hashlib
        if self.face_encoding:
            return hashlib.sha256(self.face_encoding.encode()).hexdigest()[:32]
        return None


class AttendanceDevice(models.Model):
    """أجهزة تسجيل الحضور الذكية"""
    DEVICE_TYPES = [
        ('qr_scanner', 'ماسح QR'),
        ('face_recognition', 'نظام التعرف على الوجه'),
        ('fingerprint', 'بصمة الإصبع'),
        ('nfc', 'قارئ NFC'),
        ('mobile_app', 'تطبيق موبايل'),
    ]

    STATUS_CHOICES = [
        ('active', 'نشط'),
        ('inactive', 'غير نشط'),
        ('maintenance', 'صيانة'),
        ('offline', 'غير متصل'),
    ]

    name = models.CharField(max_length=100, verbose_name='اسم الجهاز')
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES, verbose_name='نوع الجهاز')
    serial_number = models.CharField(max_length=100, unique=True, blank=True, null=True, verbose_name='الرقم التسلسلي')
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name='الموقع')
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='عنوان IP')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='الحالة')
    last_heartbeat = models.DateTimeField(blank=True, null=True, verbose_name='آخر نبض')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'جهاز حضور'
        verbose_name_plural = 'أجهزة الحضور'

    def __str__(self):
        return f'{self.name} - {self.get_device_type_display()}'

    def is_online(self):
        """التحقق من أن الجهاز متصل"""
        if not self.last_heartbeat:
            return False
        from django.utils import timezone
        return (timezone.now() - self.last_heartbeat).total_seconds() < 300  # 5 دقائق


class BiometricAttendanceRecord(models.Model):
    """سجلات الحضور البيومترية"""
    ATTENDANCE_METHODS = [
        ('qr_code', 'QR Code'),
        ('face_recognition', 'التعرف على الوجه'),
        ('fingerprint', 'بصمة الإصبع'),
        ('nfc', 'NFC'),
        ('mobile_app', 'تطبيق موبايل'),
        ('manual', 'يدوي'),
    ]

    VERIFICATION_STATUS = [
        ('verified', 'موثق'),
        ('failed', 'فشل'),
        ('pending', 'قيد الانتظار'),
    ]

    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name='biometric_records', verbose_name='سجل الحضور', blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='biometric_attendances', verbose_name='المستخدم')
    device = models.ForeignKey(AttendanceDevice, on_delete=models.SET_NULL, related_name='attendance_records', verbose_name='الجهاز', blank=True, null=True)
    method = models.CharField(max_length=20, choices=ATTENDANCE_METHODS, verbose_name='طريقة التحقق')
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='verified', verbose_name='حالة التحقق')
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, verbose_name='درجة الثقة (%)')
    image_data = models.TextField(blank=True, null=True, verbose_name='صورة التحقق (Base64)')
    device_ip = models.GenericIPAddressField(blank=True, null=True, verbose_name='IP الجهاز')
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name='الموقع')
    error_message = models.TextField(blank=True, null=True, verbose_name='رسالة الخطأ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')

    class Meta:
        verbose_name = 'سجل حضور بيومتري'
        verbose_name_plural = 'سجلات الحضور البيومترية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.get_method_display()} - {self.created_at}'





class ChatRoom(models.Model):
    """غرف المحادثة بين المدرب والمتدرب"""
    room_name = models.CharField(max_length=100, unique=True, verbose_name='اسم الغرفة')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_rooms_as_trainer', verbose_name='المدرب')
    trainee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_rooms_as_trainee', verbose_name='المتدرب')
    is_active = models.BooleanField(default=True, verbose_name='نشطة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    last_message_at = models.DateTimeField(auto_now=True, verbose_name='آخر رسالة')

    class Meta:
        verbose_name = 'غرفة محادثة'
        verbose_name_plural = 'غرف المحادثة'
        unique_together = ['trainer', 'trainee']

    def __str__(self):
        return f'{self.trainer.username} - {self.trainee.username}'

    @classmethod
    def get_or_create_room(cls, trainer, trainee):
        """الحصول على أو إنشاء غرفة محادثة"""
        room, created = cls.objects.get_or_create(
            trainer=trainer,
            trainee=trainee,
            defaults={'room_name': f'chat_{trainer.id}_{trainee.id}'}
        )
        return room


class ChatMessage(models.Model):
    """رسائل المحادثة"""
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages', verbose_name='الغرفة')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_messages', verbose_name='المرسل')
    message = models.TextField(verbose_name='الرسالة')
    is_read = models.BooleanField(default=False, verbose_name='مقروء')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')

    class Meta:
        verbose_name = 'رسالة'
        verbose_name_plural = 'الرسائل'
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['room', 'timestamp']),
            models.Index(fields=['is_read']),
        ]

    def __str__(self):
        return f'{self.sender.username}: {self.message[:50]}'

