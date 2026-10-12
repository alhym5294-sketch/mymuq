"""AI feature models.

These back the /ai/property-agent/, /ai/price-watch/ and /ai/smart-alerts/
views and their templates, which referenced models that were never defined.
"""

from django.db import models
from django.db.models import Case, F, IntegerField, Q, Value, When


class AIPropertyAgent(models.Model):
    """وكيل عقارات ذكي يتابع معايير بحث ويبلغ عن العقارات المطابقة"""

    NOTIFY_FREQUENCY_CHOICES = [
        ('instant', 'فوري'),
        ('daily', 'يومي'),
        ('weekly', 'أسبوعي'),
    ]

    user = models.ForeignKey(
        'auth.User', on_delete=models.CASCADE,
        related_name='ai_property_agents', verbose_name='المستخدم')
    search_criteria = models.TextField(verbose_name='معايير البحث')
    preferences = models.TextField(blank=True, verbose_name='التفضيلات')
    budget_min = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, verbose_name='أقل ميزانية')
    budget_max = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, verbose_name='أعلى ميزانية')
    locations = models.JSONField(blank=True, default=list, verbose_name='المواقع')
    property_types = models.JSONField(blank=True, default=list, verbose_name='أنواع العقارات')
    min_area = models.IntegerField(null=True, blank=True, verbose_name='أقل مساحة')
    max_area = models.IntegerField(null=True, blank=True, verbose_name='أعلى مساحة')
    bedrooms = models.IntegerField(null=True, blank=True, verbose_name='عدد غرف النوم')
    notify_frequency = models.CharField(
        max_length=10, choices=NOTIFY_FREQUENCY_CHOICES, default='daily',
        verbose_name='تكرار الإشعارات')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    last_checked = models.DateTimeField(null=True, blank=True, verbose_name='آخر فحص')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'وكيل عقارات ذكي'
        verbose_name_plural = 'وكلاء العقارات الذكيين'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} - {self.search_criteria[:40]}'

    def find_matching_properties(self):
        from .models import Property
        from .utils import get_public_properties

        queryset = get_public_properties(Property.objects.all())
        if self.budget_min is not None:
            queryset = queryset.filter(price__gte=self.budget_min)
        if self.budget_max is not None:
            queryset = queryset.filter(price__lte=self.budget_max)
        if self.min_area is not None:
            queryset = queryset.filter(area__gte=self.min_area)
        if self.max_area is not None:
            queryset = queryset.filter(area__lte=self.max_area)
        if self.bedrooms is not None:
            queryset = queryset.filter(bedrooms=self.bedrooms)
        if self.property_types:
            queryset = queryset.filter(category__in=self.property_types)
        for location in (self.locations or []):
            queryset = queryset.filter(
                Q(governorate__icontains=location) | Q(city__icontains=location)
            )
        if self.search_criteria:
            queryset = queryset.filter(
                Q(title__icontains=self.search_criteria)
                | Q(description__icontains=self.search_criteria)
            )
        return queryset.distinct()


class AIPriceWatch(models.Model):
    """مراقبة سعر عقار محدد"""

    user = models.ForeignKey(
        'auth.User', on_delete=models.CASCADE,
        related_name='ai_price_watches', verbose_name='المستخدم')
    property = models.ForeignKey(
        'properties.Property', on_delete=models.CASCADE,
        related_name='ai_price_watches', verbose_name='العقار')
    target_price = models.DecimalField(max_digits=14, decimal_places=2, verbose_name='السعر المستهدف')
    notify_on_drop = models.BooleanField(default=True, verbose_name='إشعار عند الانخفاض')
    notify_on_rise = models.BooleanField(default=False, verbose_name='إشعار عند الارتفاع')
    threshold_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=5, verbose_name='نسبة التغير (%)')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    last_checked = models.DateTimeField(null=True, blank=True, verbose_name='آخر فحص')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'مراقبة سعر ذكية'
        verbose_name_plural = 'مراقبة الأسعار الذكية'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['property', 'is_active']),
        ]

    def __str__(self):
        return f'{self.user} - {self.property} @ {self.target_price}'


class SmartAlert(models.Model):
    """إعداد التنبيهات الذكية للمستخدم"""

    ALERT_TYPE_CHOICES = [
        ('new_properties', 'عقارات جديدة'),
        ('price_changes', 'تغير الأسعار'),
        ('market_trends', 'اتجاهات السوق'),
        ('all', 'كل التنبيهات'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'منخفضة'),
        ('normal', 'عادية'),
        ('high', 'عالية'),
        ('urgent', 'عاجلة'),
    ]

    user = models.ForeignKey(
        'auth.User', on_delete=models.CASCADE,
        related_name='smart_alerts', verbose_name='المستخدم')
    alert_type = models.CharField(
        max_length=20, choices=ALERT_TYPE_CHOICES, default='new_properties',
        verbose_name='نوع التنبيه')
    priority_threshold = models.CharField(
        max_length=10, choices=PRIORITY_CHOICES, default='high',
        verbose_name='حد الأولوية')
    categories = models.JSONField(blank=True, default=list, verbose_name='الفئات')
    location_based = models.BooleanField(default=True, verbose_name='قائم على الموقع')
    price_alerts = models.BooleanField(default=True, verbose_name='تنبيهات الأسعار')
    market_trends = models.BooleanField(default=True, verbose_name='اتجاهات السوق')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')

    class Meta:
        verbose_name = 'تنبيه ذكي'
        verbose_name_plural = 'التنبيهات الذكية'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} - {self.get_alert_type_display()}'

    @classmethod
    def get_prioritized_notifications(cls, user):
        from .models import NotificationRecipient

        priority_rank = Case(
            When(notification__priority='urgent', then=Value(4)),
            When(notification__priority='high', then=Value(3)),
            When(notification__priority='normal', then=Value(2)),
            default=Value(1),
            output_field=IntegerField(),
        )
        return NotificationRecipient.objects.filter(
            user=user, is_read=False, is_archived=False
        ).select_related('notification').annotate(
            alert_priority=priority_rank, priority=F('notification__priority')
        ).order_by('-alert_priority', '-created_at')[:50]
