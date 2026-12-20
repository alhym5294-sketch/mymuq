from django.db import models
from django.utils import timezone
from accounts.models import User


# TrainerEarning model moved to models.py to avoid conflicts
# Use: from .models import TrainerEarning


class MonthlyEarningSummary(models.Model):
    """ملخص الأرباح الشهري للمدرب"""
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='monthly_summaries', verbose_name='المدرب')
    month = models.DateField(verbose_name='الشهر')
    total_earnings = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='إجمالي الأرباح')
    total_withdrawals = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='إجمالي المسحوبات')
    net_earnings = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='صافي الأرباح')
    subscription_count = models.PositiveIntegerField(default=0, verbose_name='عدد الاشتراكات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'ملخص الأرباح الشهري'
        verbose_name_plural = 'ملخصات الأرباح الشهرية'
        unique_together = ['trainer', 'month']
        ordering = ['-month']
    
    def __str__(self):
        return f'{self.trainer.username} - {self.month.strftime("%Y-%m")}'


class EarningWithdrawal(models.Model):
    """طلب سحب الأرباح"""
    STATUS_CHOICES = [
        ('pending', 'قيد المراجعة'),
        ('approved', 'موافق عليه'),
        ('rejected', 'مرفوض'),
        ('completed', 'مكتمل'),
    ]
    
    trainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals', verbose_name='المدرب')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='المبلغ (د.ع)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='الحالة')
    bank_account = models.CharField(max_length=50, blank=True, null=True, verbose_name='الحساب البنكي')
    notes = models.TextField(blank=True, null=True, verbose_name='ملاحظات')
    rejection_reason = models.TextField(blank=True, null=True, verbose_name='سبب الرفض')
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='processed_withdrawals', verbose_name='تمت المعالجة بواسطة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الطلب')
    processed_at = models.DateTimeField(blank=True, null=True, verbose_name='تاريخ المعالجة')
    
    class Meta:
        verbose_name = 'طلب سحب الأرباح'
        verbose_name_plural = 'طلبات سحب الأرباح'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.trainer.username} - {self.amount} ({self.status})'


class TrainerCommission(models.Model):
    """عمولات المدرب"""
    subscription_type = models.CharField(max_length=20, verbose_name='نوع الاشتراك')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='نسبة العمولة (%)')
    is_active = models.BooleanField(default=True, verbose_name='نشط')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'عمولة المدرب'
        verbose_name_plural = 'عمولات المدربين'
        ordering = ['subscription_type']
    
    def __str__(self):
        return f'{self.subscription_type} - {self.commission_rate}%'

    @classmethod
    def active_rate_for(cls, subscription_type):
        """نسبة العمولة المفعّلة لنوع الاشتراك، أو None إن لم يجهّزها المالك"""
        return (
            cls.objects.filter(subscription_type=subscription_type, is_active=True)
            .order_by('-updated_at', '-created_at')
            .values_list('commission_rate', flat=True)
            .first()
        )


class SystemRevenue(models.Model):
    """إيرادات النظام"""
    date = models.DateField(verbose_name='التاريخ')
    total_subscriptions = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='إجمالي اشتراكات')
    total_commissions = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='إجمالي عمولات')
    net_revenue = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='صافي الإيرادات')
    subscription_count = models.PositiveIntegerField(default=0, verbose_name='عدد الاشتراكات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'إيرادات النظام'
        verbose_name_plural = 'إيرادات النظام'
        unique_together = ['date']
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.date} - {self.net_revenue}'
