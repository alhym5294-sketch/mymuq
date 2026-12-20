# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - World Gym & Fitness Directory
Models for global gym and fitness club directory
"""

from django.db import models
from django.utils.text import slugify
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator


def gym_logo_path(instance, filename):
    """Path for gym logo uploads"""
    ext = filename.rsplit('.', 1)[-1].lower()
    return f'global_gym/logos/{instance.slug}.{ext}'


def gym_image_path(instance, filename):
    """Path for gym image uploads"""
    ext = filename.rsplit('.', 1)[-1].lower()
    return f'global_gym/images/{instance.gym.slug}/{instance.id}.{ext}'


class GlobalGymCountry(models.Model):
    """الدول المدعومة عالمياً"""
    iso_code = models.CharField(max_length=2, unique=True, primary_key=True, verbose_name='رمز ISO')
    name_ar = models.CharField(max_length=100, verbose_name='الاسم بالعربية')
    name_en = models.CharField(max_length=100, verbose_name='الاسم بالإنجليزية')
    flag_emoji = models.CharField(max_length=10, blank=True, verbose_name='علم الدولة')
    currency_code = models.CharField(max_length=3, blank=True, verbose_name='رمز العملة')
    calling_code = models.CharField(max_length=5, blank=True, verbose_name='رمز الاتصال')
    region = models.CharField(max_length=50, blank=True, verbose_name='المنطقة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    display_order = models.PositiveSmallIntegerField(default=0, verbose_name='ترتيب العرض')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'دولة'
        verbose_name_plural = 'الدول'
        ordering = ['display_order', 'name_ar']

    def __str__(self):
        return f'{self.flag_emoji} {self.name_ar}'

    @property
    def name(self):
        """Return Arabic name by default"""
        return self.name_ar


class GlobalGymCity(models.Model):
    """المدن والمحافظات العالمية"""
    country = models.ForeignKey(GlobalGymCountry, on_delete=models.CASCADE, related_name='cities', verbose_name='الدولة')
    name_ar = models.CharField(max_length=100, verbose_name='الاسم بالعربية')
    name_en = models.CharField(max_length=100, verbose_name='الاسم بالإنجليزية')
    slug = models.SlugField(max_length=120, unique=True, verbose_name='الرابط')
    population = models.PositiveIntegerField(null=True, blank=True, verbose_name='عدد السكان')
    is_capital = models.BooleanField(default=False, verbose_name='عاصمة')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    display_order = models.PositiveSmallIntegerField(default=0, verbose_name='ترتيب العرض')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'مدينة'
        verbose_name_plural = 'المدن'
        ordering = ['country', 'display_order', 'name_ar']
        unique_together = [['country', 'name_ar']]

    def __str__(self):
        return f'{self.name_ar} - {self.country.name_ar}'

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f'{self.name_ar}-{self.country.iso_code}', allow_unicode=True)
            self.slug = base
        super().save(*args, **kwargs)


class GymCategory(models.Model):
    """تصنيفات الأندية الرياضية"""
    CATEGORY_CHOICES = [
        ('gym', 'صالات رياضية'),
        ('fitness', 'مراكز اللياقة البدنية'),
        ('bodybuilding', 'أندية كمال الأجسام'),
        ('crossfit', 'مراكز كروس فت'),
        ('boxing', 'أندية الملاكمة'),
        ('martial_arts', 'مراكز الفنون القتالية'),
        ('swimming', 'أندية السباحة'),
        ('yoga', 'استوديوهات اليوغا'),
        ('pilates', 'استوديوهات البيلاتس'),
        ('personal_training', 'التدريب الشخصي'),
        ('sports', 'الأندية الرياضية'),
        ('women_fitness', 'مراكز اللياقة النسائية'),
        ('men_fitness', 'مراكز اللياقة الرجالية'),
        ('mixed_fitness', 'المراكز المختلطة'),
    ]

    category_type = models.CharField(max_length=20, choices=CATEGORY_CHOICES, unique=True, verbose_name='نوع التصنيف')
    name_ar = models.CharField(max_length=100, verbose_name='الاسم بالعربية')
    name_en = models.CharField(max_length=100, verbose_name='الاسم بالإنجليزية')
    icon = models.CharField(max_length=50, blank=True, verbose_name='الأيقونة')
    description = models.TextField(blank=True, verbose_name='الوصف')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    display_order = models.PositiveSmallIntegerField(default=0, verbose_name='ترتيب العرض')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'تصنيف أندية'
        verbose_name_plural = 'تصنيفات الأندية'
        ordering = ['display_order', 'name_ar']

    def __str__(self):
        return self.name_ar


class GlobalGym(models.Model):
    """الأندية الرياضية العالمية"""
    
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('pending', 'قيد المراجعة'),
        ('active', 'نشط'),
        ('suspended', 'معلق'),
        ('closed', 'مغلق'),
    ]

    # Basic Information
    name = models.CharField(max_length=200, verbose_name='اسم النادي')
    slug = models.SlugField(max_length=220, unique=True, verbose_name='الرابط')
    category = models.ForeignKey(GymCategory, on_delete=models.PROTECT, related_name='gyms', verbose_name='التصنيف')
    country = models.ForeignKey(GlobalGymCountry, on_delete=models.PROTECT, related_name='gyms', verbose_name='الدولة')
    city = models.ForeignKey(GlobalGymCity, on_delete=models.PROTECT, related_name='gyms', verbose_name='المدينة')
    
    # Location Details
    address = models.CharField(max_length=300, verbose_name='العنوان')
    district = models.CharField(max_length=100, blank=True, verbose_name='الحي/المنطقة')
    postal_code = models.CharField(max_length=20, blank=True, verbose_name='الرمز البريدي')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name='خط العرض')
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name='خط الطول')
    
    # Contact Information
    phone = models.CharField(max_length=30, verbose_name='رقم الهاتف')
    phone_secondary = models.CharField(max_length=30, blank=True, verbose_name='رقم هاتف ثانوي')
    email = models.EmailField(blank=True, verbose_name='البريد الإلكتروني')
    website = models.URLField(blank=True, verbose_name='الموقع الإلكتروني')
    
    # Social Media
    facebook_url = models.URLField(blank=True, verbose_name='فيسبوك')
    instagram_url = models.URLField(blank=True, verbose_name='إنستغرام')
    twitter_url = models.URLField(blank=True, verbose_name='تويتر/X')
    youtube_url = models.URLField(blank=True, verbose_name='يوتيوب')
    tiktok_url = models.URLField(blank=True, verbose_name='تيك توك')
    
    # Description
    description = models.TextField(verbose_name='نبذة تعريفية')
    about_us = models.TextField(blank=True, verbose_name='من نحن')
    
    # Logo and Images
    logo = models.ImageField(upload_to=gym_logo_path, null=True, blank=True, verbose_name='شعار النادي')
    cover_image = models.ImageField(upload_to=gym_image_path, null=True, blank=True, verbose_name='صورة الغلاف')
    
    # Operating Hours
    opening_hours = models.JSONField(default=dict, blank=True, verbose_name='أوقات العمل')
    is_24_7 = models.BooleanField(default=False, verbose_name='مفتوح 24/7')
    
    # Services and Facilities
    services = models.JSONField(default=list, blank=True, verbose_name='الخدمات')
    facilities = models.JSONField(default=list, blank=True, verbose_name='المرافق')
    
    # Pricing (Optional - only if provided by gym)
    has_pricing = models.BooleanField(default=False, verbose_name='لديه أسعار')
    pricing_info = models.JSONField(default=dict, blank=True, verbose_name='معلومات الأسعار')
    currency = models.CharField(max_length=3, blank=True, verbose_name='العملة')
    
    # Capacity and Type
    gym_type = models.CharField(
        max_length=20,
        choices=[('chain', 'سلسلة'), ('independent', 'مستقل'), ('franchise', 'امتياز')],
        default='independent',
        verbose_name='نوع النادي'
    )
    capacity = models.PositiveIntegerField(null=True, blank=True, verbose_name='السعة')
    
    # Owner/Manager Information
    owner_name = models.CharField(max_length=100, blank=True, verbose_name='اسم المالك')
    manager_name = models.CharField(max_length=100, blank=True, verbose_name='اسم المدير')
    
    # Verification and Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='الحالة')
    is_verified = models.BooleanField(default=False, verbose_name='موثق')
    is_featured = models.BooleanField(default=False, verbose_name='مميز')
    verification_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ التوثيق')
    
    # Reviews and Ratings
    rating = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True, verbose_name='التقييم')
    reviews_count = models.PositiveIntegerField(default=0, verbose_name='عدد التقييمات')
    
    # Statistics
    views_count = models.PositiveIntegerField(default=0, verbose_name='عدد المشاهدات')
    favorites_count = models.PositiveIntegerField(default=0, verbose_name='عدد المفضلات')
    contacts_count = models.PositiveIntegerField(default=0, verbose_name='عدد التواصل')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    last_active = models.DateTimeField(null=True, blank=True, verbose_name='آخر نشاط')
    
    # Metadata
    meta_title = models.CharField(max_length=200, blank=True, verbose_name='عنوان SEO')
    meta_description = models.CharField(max_length=300, blank=True, verbose_name='وصف SEO')
    keywords = models.CharField(max_length=500, blank=True, verbose_name='كلمات مفتاحية')

    class Meta:
        verbose_name = 'نادي رياضي عالمي'
        verbose_name_plural = 'الأندية الرياضية العالمية'
        ordering = ['-is_featured', '-is_verified', '-rating', '-created_at']
        indexes = [
            models.Index(fields=['country', 'city']),
            models.Index(fields=['category']),
            models.Index(fields=['status']),
            models.Index(fields=['is_verified']),
            models.Index(fields=['rating']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f'{self.name} - {self.city.name_ar}'

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f'{self.name}-{self.city.name_ar}', allow_unicode=True)
            self.slug = base
            counter = 1
            while GlobalGym.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f'{base}-{counter}'
                counter += 1
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('global_gym_detail', kwargs={'slug': self.slug})

    @property
    def full_address(self):
        parts = []
        if self.address:
            parts.append(self.address)
        if self.district:
            parts.append(self.district)
        if self.city:
            parts.append(self.city.name_ar)
        if self.country:
            parts.append(self.country.name_ar)
        return '، '.join(parts)

    @property
    def rating_display(self):
        if self.rating:
            return f'{self.rating:.1f}'
        return 'غير مقيم بعد'

    def increment_views(self):
        GlobalGym.objects.filter(pk=self.pk).update(views_count=models.F('views_count') + 1)


class GymImage(models.Model):
    """صور الأندية الرياضية"""
    gym = models.ForeignKey(GlobalGym, on_delete=models.CASCADE, related_name='images', verbose_name='النادي')
    image = models.ImageField(upload_to=gym_image_path, verbose_name='الصورة')
    caption = models.CharField(max_length=200, blank=True, verbose_name='التعليق')
    is_cover = models.BooleanField(default=False, verbose_name='صورة الغلاف')
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name='الترتيب')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'صورة نادي'
        verbose_name_plural = 'صور الأندية'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'صورة {self.gym.name} #{self.id}'


class GymReview(models.Model):
    """تقييمات ومراجعات الأندية الرياضية"""
    gym = models.ForeignKey(GlobalGym, on_delete=models.CASCADE, related_name='reviews', verbose_name='النادي')
    user_name = models.CharField(max_length=100, verbose_name='اسم المستخدم')
    user_email = models.EmailField(blank=True, null=True, verbose_name='البريد الإلكتروني')
    rating = models.PositiveSmallIntegerField(verbose_name='التقييم', validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=200, verbose_name='عنوان المراجعة')
    content = models.TextField(verbose_name='محتوى المراجعة')
    
    # Pros and Cons
    pros = models.TextField(blank=True, verbose_name='نقاط القوة')
    cons = models.TextField(blank=True, verbose_name='نقاط الضعف')
    
    # Media
    images = models.JSONField(default=list, blank=True, verbose_name='الصور')
    
    # Verification
    is_verified_purchase = models.BooleanField(default=False, verbose_name='تجربة موثقة')
    
    # Status
    is_approved = models.BooleanField(default=False, verbose_name='موافق')
    is_flagged = models.BooleanField(default=False, verbose_name='مبلغ عنه')
    flag_reason = models.CharField(max_length=200, blank=True, verbose_name='سبب البلاغ')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        verbose_name = 'تقييم نادي'
        verbose_name_plural = 'تقييمات الأندية'
        ordering = ['-created_at']
        unique_together = [['gym', 'user_email']]

    def __str__(self):
        return f'تقييم {self.gym.name} - {self.rating}⭐'


class GymFavorite(models.Model):
    """المفضلات - المستخدمين الذين يفضلون نادياً معيناً"""
    gym = models.ForeignKey(GlobalGym, on_delete=models.CASCADE, related_name='favorites', verbose_name='النادي')
    session_key = models.CharField(max_length=100, verbose_name='مفتاح الجلسة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')

    class Meta:
        verbose_name = 'مفضلة نادي'
        verbose_name_plural = 'مفضلات الأندية'
        unique_together = [['gym', 'session_key']]

    def __str__(self):
        return f'{self.gym.name} - {self.session_key}'
