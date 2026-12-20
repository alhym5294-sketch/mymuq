from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator, MinValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

User = get_user_model()


class Salon(models.Model):
    """
    نموذج الصالون
    """
    class SalonType(models.TextChoices):
        MEN = 'MEN', _('رجالي')
        WOMEN = 'WOMEN', _('نسائي')
        UNISEX = 'UNISEX', _('مشترك')

    class Status(models.TextChoices):
        PENDING = 'PENDING', _('قيد الانتظار')
        APPROVED = 'APPROVED', _('موافق عليه')
        REJECTED = 'REJECTED', _('مرفوض')
        SUSPENDED = 'SUSPENDED', _('موقوف')

    name = models.CharField(
        max_length=200,
        verbose_name=_('اسم الصالون')
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_salons',
        verbose_name=_('المالك')
    )
    salon_type = models.CharField(
        max_length=10,
        choices=SalonType.choices,
        default=SalonType.UNISEX,
        verbose_name=_('نوع الصالون')
    )
    description = models.TextField(
        verbose_name=_('الوصف'),
        blank=True
    )
    address = models.CharField(
        max_length=500,
        verbose_name=_('العنوان')
    )
    city = models.CharField(
        max_length=100,
        verbose_name=_('المحافظة')
    )
    phone = models.CharField(
        max_length=11,
        validators=[
            RegexValidator(
                regex=r'^07\d{9}$',
                message=_('رقم الهاتف يجب أن يبدأ بـ 07 ويحتوي على 11 رقم')
            )
        ],
        verbose_name=_('رقم الهاتف')
    )
    whatsapp = models.CharField(
        max_length=11,
        validators=[
            RegexValidator(
                regex=r'^07\d{9}$',
                message=_('رقم الواتساب يجب أن يبدأ بـ 07 ويحتوي على 11 رقم')
            )
        ],
        verbose_name=_('رقم الواتساب'),
        blank=True
    )
    cover_image = models.ImageField(
        upload_to='salons/covers/',
        verbose_name=_('صورة الغلاف'),
        blank=True,
        null=True
    )
    logo = models.ImageField(
        upload_to='salons/logos/',
        verbose_name=_('الشعار'),
        blank=True,
        null=True
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        verbose_name=_('التقييم')
    )
    review_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_('عدد التقييمات')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('الحالة')
    )
    is_featured = models.BooleanField(
        default=False,
        verbose_name=_('صالون مميز')
    )
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        verbose_name=_('خط العرض'),
        blank=True,
        null=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        verbose_name=_('خط الطول'),
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التعديل')
    )

    class Meta:
        verbose_name = _('صالون')
        verbose_name_plural = _('الصالونات')
        ordering = ['-is_featured', '-rating', '-created_at']

    def __str__(self):
        return self.name

    def update_rating(self):
        """تحديث التقييم بناءً على التقييمات الجديدة"""
        reviews = self.reviews.aggregate(
            avg_rating=models.Avg('rating'),
            count=models.Count('id')
        )
        self.rating = reviews['avg_rating'] or 0
        self.review_count = reviews['count'] or 0
        self.save(update_fields=['rating', 'review_count'])


class Service(models.Model):
    """
    نموذج الخدمات
    """
    salon = models.ForeignKey(
        Salon,
        on_delete=models.CASCADE,
        related_name='services',
        verbose_name=_('الصالون')
    )
    name = models.CharField(
        max_length=200,
        verbose_name=_('اسم الخدمة')
    )
    description = models.TextField(
        verbose_name=_('الوصف'),
        blank=True
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        validators=[MinValueValidator(0)],
        verbose_name=_('السعر (دينار عراقي)')
    )
    duration = models.PositiveIntegerField(
        validators=[MinValueValidator(5)],
        verbose_name=_('المدة (دقائق)')
    )
    category = models.CharField(
        max_length=100,
        verbose_name=_('الفئة'),
        blank=True
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('نشط')
    )
    image = models.ImageField(
        upload_to='services/',
        verbose_name=_('صورة الخدمة'),
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التعديل')
    )

    class Meta:
        verbose_name = _('خدمة')
        verbose_name_plural = _('الخدمات')
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} - {self.salon.name}"


class WorkingHours(models.Model):
    """
    نموذج ساعات العمل
    """
    class Day(models.TextChoices):
        SATURDAY = 'SATURDAY', _('السبت')
        SUNDAY = 'SUNDAY', _('الأحد')
        MONDAY = 'MONDAY', _('الاثنين')
        TUESDAY = 'TUESDAY', _('الثلاثاء')
        WEDNESDAY = 'WEDNESDAY', _('الأربعاء')
        THURSDAY = 'THURSDAY', _('الخميس')
        FRIDAY = 'FRIDAY', _('الجمعة')

    salon = models.ForeignKey(
        Salon,
        on_delete=models.CASCADE,
        related_name='working_hours',
        verbose_name=_('الصالون')
    )
    day = models.CharField(
        max_length=10,
        choices=Day.choices,
        verbose_name=_('اليوم')
    )
    open_time = models.TimeField(
        verbose_name=_('وقت الفتح')
    )
    close_time = models.TimeField(
        verbose_name=_('وقت الإغلاق')
    )
    is_closed = models.BooleanField(
        default=False,
        verbose_name=_('مغلق')
    )

    class Meta:
        verbose_name = _('ساعات العمل')
        verbose_name_plural = _('ساعات العمل')
        unique_together = ['salon', 'day']
        ordering = ['day']

    def __str__(self):
        return f"{self.salon.name} - {self.get_day_display()}"


class Booking(models.Model):
    """
    نموذج الحجوزات
    """
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('قيد الانتظار')
        CONFIRMED = 'CONFIRMED', _('مؤكد')
        CANCELLED = 'CANCELLED', _('ملغي')
        COMPLETED = 'COMPLETED', _('مكتمل')
        NO_SHOW = 'NO_SHOW', _('لم يحضر')

    salon = models.ForeignKey(
        Salon,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name=_('الصالون')
    )
    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name=_('الزبون')
    )
    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name=_('الخدمة')
    )
    staff = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name='staff_bookings',
        verbose_name=_('الموظف'),
        null=True,
        blank=True
    )
    date = models.DateField(
        verbose_name=_('التاريخ')
    )
    time = models.TimeField(
        verbose_name=_('الوقت')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('الحالة')
    )
    notes = models.TextField(
        verbose_name=_('ملاحظات'),
        blank=True
    )
    is_whatsapp_booking = models.BooleanField(
        default=False,
        verbose_name=_('حجز عبر واتساب')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التعديل')
    )

    class Meta:
        verbose_name = _('حجز')
        verbose_name_plural = _('الحجوزات')
        ordering = ['-date', '-time']

    def __str__(self):
        return f"{self.customer.username} - {self.salon.name} - {self.date}"


class Review(models.Model):
    """
    نموذج التقييمات
    """
    salon = models.ForeignKey(
        Salon,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name=_('الصالون')
    )
    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='salon_reviews',
        verbose_name=_('الزبون')
    )
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name=_('التقييم')
    )
    comment = models.TextField(
        verbose_name=_('التعليق'),
        blank=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التعديل')
    )

    class Meta:
        verbose_name = _('تقييم')
        verbose_name_plural = _('التقييمات')
        unique_together = ['salon', 'customer']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer.username} - {self.salon.name} - {self.rating}/5"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.salon.update_rating()


class Advertisement(models.Model):
    """
    نموذج الإعلانات
    """
    class AdType(models.TextChoices):
        SALON_FEATURED = 'SALON_FEATURED', _('صالون مميز')
        SERVICE_PROMO = 'SERVICE_PROMO', _('ترويج خدمة')
        PRODUCT_AD = 'PRODUCT_AD', _('إعلان منتج')

    class Status(models.TextChoices):
        PENDING = 'PENDING', _('قيد الانتظار')
        APPROVED = 'APPROVED', _('موافق عليه')
        REJECTED = 'REJECTED', _('مرفوض')
        ACTIVE = 'ACTIVE', _('نشط')
        EXPIRED = 'EXPIRED', _('منتهي')

    salon = models.ForeignKey(
        Salon,
        on_delete=models.CASCADE,
        related_name='advertisements',
        verbose_name=_('الصالون')
    )
    ad_type = models.CharField(
        max_length=20,
        choices=AdType.choices,
        verbose_name=_('نوع الإعلان')
    )
    title = models.CharField(
        max_length=200,
        verbose_name=_('العنوان')
    )
    description = models.TextField(
        verbose_name=_('الوصف')
    )
    image = models.ImageField(
        upload_to='ads/',
        verbose_name=_('صورة الإعلان')
    )
    start_date = models.DateField(
        verbose_name=_('تاريخ البدء')
    )
    end_date = models.DateField(
        verbose_name=_('تاريخ الانتهاء')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('الحالة')
    )
    click_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_('عدد النقرات')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التعديل')
    )

    class Meta:
        verbose_name = _('إعلان')
        verbose_name_plural = _('الإعلانات')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.salon.name}"

    def is_active(self):
        """التحقق من أن الإعلان نشط ولم ينتهي"""
        return (
            self.status == self.Status.ACTIVE and
            self.start_date <= timezone.now().date() and
            self.end_date >= timezone.now().date()
        )
