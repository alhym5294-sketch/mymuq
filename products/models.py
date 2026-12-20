from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _
from accounts.models import User


class Store(models.Model):
    """
    نموذج المتجر
    """
    class StoreType(models.TextChoices):
        RETAIL = 'RETAIL', _('تجزئة')
        WHOLESALE = 'WHOLESALE', _('جملة')
        BOTH = 'BOTH', _('تجزئة وجملة')

    class Status(models.TextChoices):
        PENDING = 'PENDING', _('قيد الانتظار')
        APPROVED = 'APPROVED', _('موافق عليه')
        REJECTED = 'REJECTED', _('مرفوض')
        SUSPENDED = 'SUSPENDED', _('موقوف')

    name = models.CharField(
        max_length=200,
        verbose_name=_('اسم المتجر')
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_stores',
        verbose_name=_('المالك')
    )
    store_type = models.CharField(
        max_length=20,
        choices=StoreType.choices,
        default=StoreType.RETAIL,
        verbose_name=_('نوع المتجر')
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
        verbose_name=_('رقم الهاتف')
    )
    whatsapp = models.CharField(
        max_length=11,
        blank=True,
        verbose_name=_('رقم الواتساب')
    )
    logo = models.ImageField(
        upload_to='stores/logos/',
        verbose_name=_('شعار المتجر'),
        blank=True,
        null=True
    )
    cover_image = models.ImageField(
        upload_to='stores/covers/',
        verbose_name=_('صورة الغلاف'),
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
        verbose_name=_('متجر مميز')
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
        verbose_name = _('متجر')
        verbose_name_plural = _('المتاجر')
        ordering = ['-is_featured', '-rating', '-created_at']

    def __str__(self):
        return self.name

    def update_rating(self):
        """تحديث التقييم"""
        reviews = self.reviews.aggregate(
            avg_rating=models.Avg('rating'),
            count=models.Count('id')
        )
        self.rating = reviews['avg_rating'] or 0
        self.review_count = reviews['count'] or 0
        self.save(update_fields=['rating', 'review_count'])


class Category(models.Model):
    """
    نموذج تصنيف المنتجات
    """
    name = models.CharField(
        max_length=100,
        verbose_name=_('اسم التصنيف')
    )
    description = models.TextField(
        verbose_name=_('الوصف'),
        blank=True
    )
    icon = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_('الأيقونة')
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name=_('التصنيف الرئيسي')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء')
    )

    class Meta:
        verbose_name = _('تصنيف')
        verbose_name_plural = _('التصنيفات')
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """
    نموذج المنتج
    """
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', _('مسودة')
        ACTIVE = 'ACTIVE', _('نشط')
        OUT_OF_STOCK = 'OUT_OF_STOCK', _('نفذت الكمية')
        DISCONTINUED = 'DISCONTINUED', _('متوقف')

    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name=_('المتجر')
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name=_('التصنيف')
    )
    name = models.CharField(
        max_length=200,
        verbose_name=_('اسم المنتج')
    )
    description = models.TextField(
        verbose_name=_('الوصف'),
        blank=True
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(0)],
        verbose_name=_('السعر (دينار عراقي)')
    )
    discount_price = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name=_('سعر الخصم')
    )
    stock = models.PositiveIntegerField(
        default=0,
        verbose_name=_('الكمية المتوفرة')
    )
    sku = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_('رمز المنتج')
    )
    brand = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('العلامة التجارية')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('الحالة')
    )
    is_featured = models.BooleanField(
        default=False,
        verbose_name=_('منتج مميز')
    )
    views_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_('عدد المشاهدات')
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
        verbose_name = _('منتج')
        verbose_name_plural = _('المنتجات')
        ordering = ['-is_featured', '-created_at']

    def __str__(self):
        return f"{self.name} - {self.store.name}"

    def get_final_price(self):
        """الحصول على السعر النهائي"""
        return self.discount_price if self.discount_price else self.price

    def get_discount_percentage(self):
        """حساب نسبة الخصم"""
        if self.discount_price and self.price > 0:
            return int(((self.price - self.discount_price) / self.price) * 100)
        return 0


class ProductImage(models.Model):
    """
    صور المنتج
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name=_('المنتج')
    )
    image = models.ImageField(
        upload_to='products/images/',
        verbose_name=_('الصورة')
    )
    is_primary = models.BooleanField(
        default=False,
        verbose_name=_('صورة رئيسية')
    )
    order = models.PositiveIntegerField(
        default=0,
        verbose_name=_('الترتيب')
    )

    class Meta:
        verbose_name = _('صورة منتج')
        verbose_name_plural = _('صور المنتجات')
        ordering = ['order']

    def __str__(self):
        return f"{self.product.name} - صورة {self.order}"


class ProductReview(models.Model):
    """
    تقييمات المنتجات
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name=_('المنتج')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='product_reviews',
        verbose_name=_('المستخدم')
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
        verbose_name = _('تقييم منتج')
        verbose_name_plural = _('تقييمات المنتجات')
        unique_together = ['product', 'user']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.product.name} - {self.rating}/5"


class StoreReview(models.Model):
    """
    تقييمات المتاجر
    """
    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name=_('المتجر')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='store_reviews',
        verbose_name=_('المستخدم')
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
        verbose_name = _('تقييم متجر')
        verbose_name_plural = _('تقييمات المتاجر')
        unique_together = ['store', 'user']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.store.name} - {self.rating}/5"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.store.update_rating()
