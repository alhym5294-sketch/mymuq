"""الرسوم والأقساط والمدفوعات والمصروفات — المال يُحسب على الخادم لا في المتصفح.

الحالات (مدفوع/جزئي/متأخر) ليست حقولاً مخزَّنة تُترك للعميل، بل تُشتق من
مجاميع الدفعات غير الملغاة وتاريخ الاستحقاق؛ فلا يتناقض «مدفوع» مع رصيد قائم.
الإلغاء (is_voided) يحلّ محل حذف الدفعة: سجل المال لا يُمحى.
"""
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel

MONEY = dict(max_digits=13, decimal_places=2, validators=[MinValueValidator(0)])


class StudentFee(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """رسوم طالب في انتسابه — سطر واحد لكل انتساب، والخصم يقلّص المستحق."""

    enrollment = models.ForeignKey('sx_academics.Enrollment', on_delete=models.PROTECT,
                                   related_name='fees', verbose_name='الانتساب')
    total_amount = models.DecimalField('المبلغ الإجمالي', default=0, **MONEY)
    discount = models.DecimalField('الخصم', default=0, **MONEY)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'رسوم طالب'
        verbose_name_plural = 'رسوم الطلاب'
        db_table = 'finance_student_fee'
        ordering = ['enrollment__student__full_name']
        constraints = [
            models.UniqueConstraint(fields=['enrollment'], name='uniq_fee_per_enrollment'),
            models.CheckConstraint(condition=models.Q(discount__lte=models.F('total_amount')),
                                   name='ck_fee_discount_within_total'),
        ]
        indexes = [models.Index(fields=['school', 'is_archived'], name='idx_fee_school_active')]

    def __str__(self):
        return f'رسوم {self.enrollment.student}'

    @property
    def payable(self):
        return (self.total_amount or 0) - (self.discount or 0)

    def collected(self):
        """المحصَّل فعلياً على أقساط هذه الرسوم — الدفعات الملغاة لا تُحتسب."""
        from django.db.models import Sum
        return self.payments_queryset().aggregate(total=Sum('amount'))['total'] or 0

    def payments_queryset(self):
        # الدفعة المؤرشفة كالملغاة: خرجت من الحساب، وإلا بقي المحصَّل يعدّ سقفاً مؤرشف
        return Payment.objects.filter(installment__fee=self, is_voided=False,
                                      is_archived=False)

    def balance(self):
        return (self.payable or 0) - self.collected()

    def has_overdue_installment(self):
        """أقساط تجاوزت استحقاقها وبقي عليها رصيد — تُستعمل عند غياب التجميع المفرد."""
        return any(installment.is_overdue() for installment in self.installments.all())


class Installment(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """قسط على رسوم طالب — رقم الترتيب فريد داخل الرسوم ومجموع الأقساط لا يتجاوز المستحق."""

    fee = models.ForeignKey(StudentFee, on_delete=models.CASCADE, related_name='installments',
                            verbose_name='الرسوم')
    sequence = models.PositiveSmallIntegerField('ترتيب القسط', validators=[MinValueValidator(1)])
    due_date = models.DateField('تاريخ الاستحقاق')
    amount = models.DecimalField('المبلغ', **MONEY)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'قسط'
        verbose_name_plural = 'الأقساط'
        db_table = 'finance_installment'
        ordering = ['due_date', 'sequence']
        constraints = [
            models.UniqueConstraint(fields=['fee', 'sequence'], name='uniq_installment_sequence'),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='ck_installment_amount_positive'),
        ]
        indexes = [models.Index(fields=['school', 'due_date'], name='idx_installment_school_due')]

    def __str__(self):
        return f'قسط {self.sequence} — {self.due_date}'

    def paid(self):
        """مجموع الدفعات الحيّة على هذا القسط — الملغاة والمؤرشفة لا تُحتسب."""
        from django.db.models import Sum
        return self.payments.filter(is_voided=False, is_archived=False).aggregate(
            total=Sum('amount'))['total'] or 0

    def remaining(self):
        return (self.amount or 0) - self.paid()

    def is_overdue(self):
        return self.due_date < timezone.localdate() and self.remaining() > 0


class Payment(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """دفعة على قسط — رقم الإيصال فريد داخل المدرسة، والإلغاء يعيد الرصيد ولا يمحو الأثر."""

    class Method(models.TextChoices):
        CASH = 'cash', 'نقدًا'
        BANK = 'bank', 'تحويل بنكي'
        ZAIN_CASH = 'zain_cash', 'زين كاش'
        CHEQUE = 'cheque', 'شيك'

    installment = models.ForeignKey(Installment, on_delete=models.PROTECT,
                                    related_name='payments', verbose_name='القسط')
    amount = models.DecimalField('المبلغ', validators=[MinValueValidator(0.01)],
                                 max_digits=13, decimal_places=2)
    method = models.CharField('الطريقة', max_length=16, choices=Method.choices,
                              default=Method.CASH)
    paid_on = models.DateField('تاريخ الدفع')
    receipt_no = models.CharField('رقم الإيصال', max_length=32)
    is_voided = models.BooleanField('ملغاة', default=False)
    void_reason = models.CharField('سبب الإلغاء', max_length=255, blank=True)

    class Meta:
        verbose_name = 'دفعة'
        verbose_name_plural = 'الدفعات'
        db_table = 'finance_payment'
        ordering = ['-paid_on', '-id']
        constraints = [
            models.UniqueConstraint(fields=['school', 'receipt_no'],
                                    name='uniq_receipt_per_school'),
        ]
        indexes = [models.Index(fields=['school', 'paid_on', 'is_voided'],
                                name='idx_payment_school_date')]

    def __str__(self):
        return f'{self.receipt_no} — {self.amount}'


class Expense(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مصروف تشغيلي — لا يُخصم من رسوم الطالب؛ هو دفتر المدرسة."""

    category = models.CharField('الفئة', max_length=48)
    amount = models.DecimalField('المبلغ', **MONEY)
    spent_on = models.DateField('التاريخ')
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'مصروف'
        verbose_name_plural = 'المصروفات'
        db_table = 'finance_expense'
        ordering = ['-spent_on', '-id']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gte=0), name='ck_expense_amount_positive'),
        ]
        indexes = [models.Index(fields=['school', 'spent_on'], name='idx_expense_school_date')]

    def __str__(self):
        return f'{self.category} — {self.spent_on}'


def live_payments():
    """الدفعات المعتمدة — الملغاة والمؤرشفة لا تُحتسب لا تحصيلاً ولا رصيداً."""
    return Payment.objects.filter(is_voided=False, is_archived=False)


def today():
    return timezone.localdate()
