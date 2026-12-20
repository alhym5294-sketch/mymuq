from django.db import models
from accounts.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class InventoryItem(models.Model):
    """العناصر في المخزون"""
    CATEGORY_CHOICES = [
        ('books', 'كتب'),
        ('equipment', 'معدات'),
        ('devices', 'أجهزة'),
        ('supplements', 'مكملات'),
        ('clothing', 'ملابس'),
        ('accessories', 'إكسسوارات'),
        ('other', 'أخرى'),
    ]
    
    STATUS_CHOICES = [
        ('available', 'متوفر'),
        ('low_stock', 'مخزون منخفض'),
        ('out_of_stock', 'نفذ المخزون'),
        ('discontinued', 'متوقف'),
    ]
    
    name = models.CharField(max_length=255, verbose_name='اسم العنصر')
    code = models.CharField(max_length=50, unique=True, verbose_name='كود العنصر')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='الفئة')
    description = models.TextField(blank=True, null=True, verbose_name='الوصف')
    quantity = models.PositiveIntegerField(default=0, verbose_name='الكمية', validators=[MinValueValidator(0)])
    minimum_quantity = models.PositiveIntegerField(default=10, verbose_name='الحد الأدنى', validators=[MinValueValidator(0)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='سعر الوحدة (د.ع)', validators=[MinValueValidator(Decimal('0'))])
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name='الموقع')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'عنصر مخزون'
        verbose_name_plural = 'عناصر المخزون'
        ordering = ['category', 'name']
    
    def __str__(self):
        return f'{self.name} ({self.code})'
    
    def save(self, *args, **kwargs):
        """حفظ العنصر مع تحديث الحالة تلقائياً"""
        self.update_status()
        super().save(*args, **kwargs)
        self.sync_stock_alerts()
    
    def update_status(self):
        """تحديث حالة المخزون"""
        if self.quantity == 0:
            self.status = 'out_of_stock'
        elif self.quantity <= self.minimum_quantity:
            self.status = 'low_stock'
        else:
            self.status = 'available'
    
    def is_low_stock(self):
        """التحقق من انخفاض المخزون"""
        return self.quantity <= self.minimum_quantity

    def sync_stock_alerts(self):
        """إنشاء/تحديث تنبيه المخزون المنخفض أو النافذ، وإغلاق التنبيهات القديمة تلقائياً"""
        from django.utils import timezone
        relevant_types = ('low_stock', 'out_of_stock')
        open_alerts = self.alerts.filter(alert_type__in=relevant_types,
                                         status__in=('pending', 'acknowledged'))
        if self.status in relevant_types:
            existing = open_alerts.filter(alert_type=self.status).first()
            if existing:
                existing.current_quantity = self.quantity
                existing.minimum_quantity = self.minimum_quantity
                existing.save(update_fields=['current_quantity', 'minimum_quantity'])
            else:
                message = (f'نفذ مخزون {self.name} ({self.code})' if self.status == 'out_of_stock'
                           else f'مخزون {self.name} ({self.code}) منخفض: الكمية {self.quantity}، الحد الأدنى {self.minimum_quantity}')
                StockAlert.objects.create(item=self, alert_type=self.status,
                                          current_quantity=self.quantity,
                                          minimum_quantity=self.minimum_quantity,
                                          message=message)
            open_alerts.exclude(alert_type=self.status).update(
                status='resolved', resolved_at=timezone.now())
        else:
            open_alerts.update(status='resolved', resolved_at=timezone.now())


class Device(models.Model):
    """الأجهزة والمعدات"""
    CONDITION_CHOICES = [
        ('new', 'جديد'),
        ('good', 'جيد'),
        ('fair', 'متوسط'),
        ('poor', 'سيء'),
        ('broken', 'معطل'),
    ]
    
    STATUS_CHOICES = [
        ('available', 'متوفر'),
        ('in_use', 'قيد الاستخدام'),
        ('maintenance', 'صيانة'),
        ('retired', 'متقاعد'),
    ]
    
    name = models.CharField(max_length=255, verbose_name='اسم الجهاز')
    serial_number = models.CharField(max_length=100, unique=True, verbose_name='الرقم التسلسلي')
    device_type = models.CharField(max_length=100, verbose_name='نوع الجهاز')
    brand = models.CharField(max_length=100, blank=True, null=True, verbose_name='العلامة التجارية')
    model = models.CharField(max_length=100, blank=True, null=True, verbose_name='الموديل')
    purchase_date = models.DateField(blank=True, null=True, verbose_name='تاريخ الشراء')
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, verbose_name='سعر الشراء (د.ع)')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='new', verbose_name='الحالة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name='الحالة الحالية')
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name='الموقع')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='assigned_devices', verbose_name='معين لـ', blank=True, null=True)
    assigned_date = models.DateField(blank=True, null=True, verbose_name='تاريخ التعيين')
    last_maintenance = models.DateField(blank=True, null=True, verbose_name='آخر صيانة')
    next_maintenance = models.DateField(blank=True, null=True, verbose_name='الصيانة القادمة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'جهاز'
        verbose_name_plural = 'الأجهزة'
        ordering = ['device_type', 'name']
    
    def __str__(self):
        return f'{self.name} - {self.serial_number}'
    
    def is_maintenance_due(self):
        """التحقق من موعد الصيانة"""
        if self.next_maintenance:
            from django.utils import timezone
            return self.next_maintenance <= timezone.now().date()
        return False


class StockAlert(models.Model):
    """تنبيهات انخفاض المخزون"""
    ALERT_TYPE_CHOICES = [
        ('low_stock', 'مخزون منخفض'),
        ('out_of_stock', 'نفذ المخزون'),
        ('expiring', 'تاريخ انتهاء قريب'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('acknowledged', 'تم الاعتراف'),
        ('resolved', 'تم الحل'),
    ]
    
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='alerts', verbose_name='العنصر')
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES, verbose_name='نوع التنبيه')
    current_quantity = models.PositiveIntegerField(verbose_name='الكمية الحالية')
    minimum_quantity = models.PositiveIntegerField(verbose_name='الحد الأدنى')
    message = models.TextField(verbose_name='رسالة التنبيه')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    acknowledged_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الاعتراف')
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='acknowledged_alerts', verbose_name='اعترف بواسطة', blank=True, null=True)
    resolved_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الحل')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='resolved_alerts', verbose_name='حل بواسطة', blank=True, null=True)
    
    class Meta:
        verbose_name = 'تنبيه مخزون'
        verbose_name_plural = 'تنبيهات المخزون'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.item.name} - {self.get_alert_type_display()}'


class PurchaseRequest(models.Model):
    """طلبات الشراء"""
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('approved', 'تمت الموافقة'),
        ('rejected', 'مرفوض'),
        ('ordered', 'تم الطلب'),
        ('received', 'تم الاستلام'),
        ('cancelled', 'ملغي'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('urgent', 'عاجل'),
    ]
    
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='purchase_requests', verbose_name='العنصر')
    requested_quantity = models.PositiveIntegerField(verbose_name='الكمية المطلوبة', validators=[MinValueValidator(1)])
    estimated_cost = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='التكلفة المقدرة (د.ع)', validators=[MinValueValidator(Decimal('0'))])
    reason = models.TextField(verbose_name='السبب')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name='الأولوية')
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchase_requests', verbose_name='طلب بواسطة')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='approved_requests', verbose_name='وافق بواسطة', blank=True, null=True)
    approved_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الموافقة')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'طلب شراء'
        verbose_name_plural = 'طلبات الشراء'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.item.name} - {self.requested_quantity} - {self.get_status_display()}'


class InventoryTransaction(models.Model):
    """سجل حركات المخزون"""
    TRANSACTION_TYPE_CHOICES = [
        ('in', 'إدخال'),
        ('out', 'إخراج'),
        ('adjustment', 'تعديل'),
        ('transfer', 'نقل'),
    ]
    
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='transactions', verbose_name='العنصر')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name='نوع الحركة')
    quantity = models.IntegerField(verbose_name='الكمية', validators=[MinValueValidator(0)])
    previous_quantity = models.PositiveIntegerField(verbose_name='الكمية السابقة')
    new_quantity = models.PositiveIntegerField(verbose_name='الكمية الجديدة')
    reason = models.TextField(verbose_name='السبب')
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='inventory_transactions', verbose_name='نفذ بواسطة', blank=True, null=True)
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')
    
    class Meta:
        verbose_name = 'حركة مخزون'
        verbose_name_plural = 'حركات المخزون'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.item.name} - {self.get_transaction_type_display()} - {self.quantity}'
