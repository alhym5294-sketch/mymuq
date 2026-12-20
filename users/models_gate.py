"""
 models_gate.py - نظام البوابات الإلكترونية
 التحكم بالأبواب والبوابات الإلكترونية
"""

from django.db import models
from django.utils import timezone
from accounts.models import User


class ElectronicGate(models.Model):
    """
    نموذج البوابة الإلكترونية
    """
    GATE_TYPES = [
        ('turnstile', 'باب دوار (Turnstile)'),
        ('sliding', 'باب منزلق (Sliding)'),
        ('swing', 'باب شباك (Swing)'),
        ('flap_barrier', 'حاجز رفرف (Flap Barrier)'),
        ('tripod', 'بوابة ثلاثية (Tripod)'),
    ]
    
    STATUS_CHOICES = [
        ('online', 'متصل'),
        ('offline', 'غير متصل'),
        ('maintenance', 'صيانة'),
        ('error', 'خطأ'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='اسم البوابة')
    gate_id = models.CharField(max_length=50, unique=True, verbose_name='معرف البوابة')
    gate_type = models.CharField(
        max_length=20,
        choices=GATE_TYPES,
        default='turnstile',
        verbose_name='نوع البوابة'
    )
    location = models.CharField(max_length=200, verbose_name='الموقع')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='عنوان IP')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='offline',
        verbose_name='الحالة'
    )
    
    # إعدادات البوابة
    auto_close_delay = models.IntegerField(
        default=5,
        verbose_name='مدة الفتح (ثواني)',
        help_text='الوقت بالثواني قبل الإغلاق التلقائي'
    )
    max_open_time = models.IntegerField(
        default=30,
        verbose_name='أقصى وقت فتح (ثواني)',
        help_text='أقصى وقت مسموح للبقاء مفتوحاً'
    )
    
    # الإحصائيات
    total_openings = models.IntegerField(default=0, verbose_name='إجمالي الفتحات')
    last_opened_at = models.DateTimeField(null=True, blank=True, verbose_name='آخر فتح')
    last_checked_at = models.DateTimeField(null=True, blank=True, verbose_name='آخر فحص')
    
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'بوابة إلكترونية'
        verbose_name_plural = 'البوابات الإلكترونية'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.gate_id})"
    
    def open_gate(self, trainee=None, triggered_by='barcode'):
        """
        فتح البوابة
        """
        self.status = 'online'
        self.last_opened_at = timezone.now()
        self.total_openings += 1
        self.save()
        
        # تسجيل عملية الفتح
        return GateLog.objects.create(
            gate=self,
            trainee=trainee,
            action='open',
            triggered_by=triggered_by,
            status='success'
        )
    
    def close_gate(self, triggered_by='auto'):
        """
        إغلاق البوابة
        """
        return GateLog.objects.create(
            gate=self,
            action='close',
            triggered_by=triggered_by,
            status='success'
        )
    
    def check_status(self):
        """
        تحديث حالة البوابة
        """
        self.last_checked_at = timezone.now()
        self.save()


class GateLog(models.Model):
    """
    سجل عمليات البوابة
    """
    ACTION_CHOICES = [
        ('open', 'فتح'),
        ('close', 'إغلاق'),
        ('forced_open', 'فتح قسري'),
        ('forced_close', 'إغلاق قسري'),
        ('error', 'خطأ'),
    ]
    
    TRIGGER_CHOICES = [
        ('barcode', 'باركود'),
        ('qr_code', 'QR Code'),
        ('rfid', 'RFID'),
        ('fingerprint', 'بصمة'),
        ('face', 'تعرف وجه'),
        ('manual', 'يدوي'),
        ('auto', 'تلقائي'),
        ('remote', 'عن بعد'),
    ]
    
    STATUS_CHOICES = [
        ('success', 'نجاح'),
        ('failed', 'فشل'),
        ('timeout', 'انتهاء وقت'),
        ('blocked', 'محظور'),
    ]
    
    gate = models.ForeignKey(
        ElectronicGate,
        on_delete=models.CASCADE,
        related_name='logs',
        verbose_name='البوابة'
    )
    trainee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gate_logs',
        verbose_name='المتدرب'
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name='العملية'
    )
    triggered_by = models.CharField(
        max_length=20,
        choices=TRIGGER_CHOICES,
        default='barcode',
        verbose_name='طريقة التفعيل'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='success',
        verbose_name='الحالة'
    )
    barcode_data = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='بيانات الباركود'
    )
    error_message = models.TextField(blank=True, verbose_name='رسالة الخطأ')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='عنوان IP')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')
    
    class Meta:
        verbose_name = 'سجل البوابة'
        verbose_name_plural = 'سجلات البوابات'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.gate.name} - {self.get_action_display()} - {self.created_at}"


class GateAccessRule(models.Model):
    """
    قواعد الوصول للبوابات
    """
    gate = models.ForeignKey(
        ElectronicGate,
        on_delete=models.CASCADE,
        related_name='access_rules',
        verbose_name='البوابة'
    )
    name = models.CharField(max_length=100, verbose_name='اسم القاعدة')
    
    # شروط الوصول
    allowed_from_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='وقت البدء'
    )
    allowed_to_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='وقت الانتهاء'
    )
    allowed_days = models.CharField(
        max_length=50,
        default='0,1,2,3,4,5,6',
        verbose_name='الأيام المسموحة',
        help_text='0=الأحد, 1=الاثنين, ..., 6=السبت'
    )
    
    # قيود
    max_entries_per_day = models.IntegerField(
        default=10,
        verbose_name='أقصى عدد دخول يومي'
    )
    require_active_subscription = models.BooleanField(
        default=True,
        verbose_name='يتطلب اشتراك نشط'
    )
    block_if_overdue = models.BooleanField(
        default=True,
        verbose_name='حظر إذا متأخر'
    )
    
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'قاعدة وصول'
        verbose_name_plural = 'قواعد الوصول'
    
    def __str__(self):
        return f"{self.name} - {self.gate.name}"
    
    def is_time_allowed(self, current_time=None):
        """
        التحقق من السماح بالوقت الحالي
        """
        if not current_time:
            current_time = timezone.now().time()
        
        if self.allowed_from_time and self.allowed_to_time:
            if self.allowed_from_time <= current_time <= self.allowed_to_time:
                return True
        return False
    
    def is_day_allowed(self, current_date=None):
        """
        التحقق من السماح باليوم الحالي
        """
        if not current_date:
            current_date = timezone.now()
        
        allowed_days_list = [int(d) for d in self.allowed_days.split(',')]
        return current_date.weekday() in allowed_days_list


class GateEmergencyMode(models.Model):
    """
    نظام الطوارئ للبوابات
    """
    EMERGENCY_TYPES = [
        ('fire', 'حريق'),
        ('earthquake', 'زلزال'),
        ('lockdown', 'إغلاق أمني'),
        ('evacuation', 'إخلاء'),
        ('maintenance', 'صيانة طارئة'),
    ]
    
    gate = models.ForeignKey(
        ElectronicGate,
        on_delete=models.CASCADE,
        related_name='emergency_modes',
        verbose_name='البوابة'
    )
    emergency_type = models.CharField(
        max_length=20,
        choices=EMERGENCY_TYPES,
        verbose_name='نوع الطوارئ'
    )
    action = models.CharField(
        max_length=20,
        choices=[('open_all', 'فتح الكل'), ('lock_all', 'قفل الكل')],
        default='open_all',
        verbose_name='الإجراء'
    )
    is_active = models.BooleanField(default=False, verbose_name='نشط')
    activated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activated_emergencies',
        verbose_name='تم التفعيل بواسطة'
    )
    activated_at = models.DateTimeField(auto_now_add=True, verbose_name='وقت التفعيل')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='وقت الإنهاء')
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    
    class Meta:
        verbose_name = 'وضع طوارئ'
        verbose_name_plural = 'أوضاع الطوارئ'
        ordering = ['-activated_at']
    
    def __str__(self):
        return f"{self.get_emergency_type_display()} - {self.gate.name}"
    
    def resolve(self, resolved_by=None):
        """
        إنهاء حالة الطوارئ
        """
        self.is_active = False
        self.resolved_at = timezone.now()
        self.save()
        
        # إنشاء سجل
        GateLog.objects.create(
            gate=self.gate,
            action='close',
            triggered_by='manual',
            status='success'
        )
