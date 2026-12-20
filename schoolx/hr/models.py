"""الملفات الوظيفية: المعلمون والإداريون، الحضور الوظيفي، الرواتب."""
from django.core.validators import MaxValueValidator
from django.db import models

from schoolx.common.models import SchoolScopedModel, TimeStampedModel
from schoolx.students.models import iraq_phone_validator


class StaffProfile(SchoolScopedModel, TimeStampedModel):
    """معلم أو إداري — الرمز فريد داخل المدرسة، والمادة التخصصية اختيارية."""

    class Kind(models.TextChoices):
        TEACHER = 'teacher', 'معلم'
        ADMIN = 'admin', 'إداري'
        SERVICE = 'service', 'خدمي'
        MEDICAL = 'medical', 'طبي'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'على رأس العمل'
        ON_LEAVE = 'on_leave', 'في إجازة'
        INACTIVE = 'inactive', 'غير نشط'
        TERMINATED = 'terminated', 'منتهي العقد'

    code = models.CharField('الرقم الوظيفي', max_length=24)
    full_name = models.CharField('الاسم الكامل', max_length=180)
    kind = models.CharField('النوع', max_length=16, choices=Kind.choices, default=Kind.TEACHER)
    subject = models.ForeignKey('sx_academics.Subject', null=True, blank=True,
                                on_delete=models.SET_NULL, related_name='teaching_staff',
                                verbose_name='التخصص')
    phone = models.CharField('الهاتف', max_length=11, blank=True, validators=[iraq_phone_validator])
    email = models.EmailField('البريد', blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)
    hired_on = models.DateField('تاريخ المباشرة')
    base_salary = models.DecimalField('الراتب الأساسي', max_digits=12, decimal_places=2,
                                      default=0)
    max_weekly_periods = models.PositiveSmallIntegerField('الحد الأسبوعي للحصص', default=24,
                                                          validators=[MaxValueValidator(60)])

    class Meta:
        verbose_name = 'ملف وظيفي'
        verbose_name_plural = 'الملفات الوظيفية'
        db_table = 'hr_staff_profile'
        ordering = ['full_name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_staff_code_per_school'),
            models.UniqueConstraint(fields=['school', 'email'], condition=~models.Q(email=''),
                                    name='uniq_staff_email_per_school'),
        ]
        indexes = [models.Index(fields=['school', 'kind', 'status'], name='idx_staff_school_kind')]

    def __str__(self):
        return f'{self.full_name} ({self.code})'


class LeaveRequest(SchoolScopedModel, TimeStampedModel):
    """طلب إجازة — لا يُعتمد إلا بقرار من جهة مخوّلة."""

    class Decision(models.TextChoices):
        PENDING = 'pending', 'بانتظار القرار'
        APPROVED = 'approved', 'معتمد'
        REJECTED = 'rejected', 'مرفوض'

    staff = models.ForeignKey(StaffProfile, on_delete=models.CASCADE, related_name='leaves',
                              verbose_name='الموظف')
    kind = models.CharField('نوع الإجازة', max_length=32)
    start_date = models.DateField('من')
    end_date = models.DateField('إلى')
    days = models.PositiveSmallIntegerField('عدد الأيام')
    reason = models.CharField('السبب', max_length=255, blank=True)
    decision = models.CharField('القرار', max_length=16, choices=Decision.choices,
                                default=Decision.PENDING)
    decided_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='leave_decisions',
                                   verbose_name='الجهة المقرِّرة')

    class Meta:
        verbose_name = 'طلب إجازة'
        verbose_name_plural = 'طلبات الإجازة'
        db_table = 'hr_leave_request'
        ordering = ['-start_date']
        constraints = [
            models.CheckConstraint(condition=models.Q(end_date__gte=models.F('start_date')),
                                   name='ck_leave_end_after_start'),
        ]

    def __str__(self):
        return f'{self.staff} — {self.kind} ({self.start_date}→{self.end_date})'


class PayrollRun(SchoolScopedModel, TimeStampedModel):
    """مسير راتب لشهر واحد — مكرر ممنوع داخل المدرسة."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'غير معالج'
        PROCESSED = 'processed', 'معالج'
        PAID = 'paid', 'مدفوع'

    period = models.DateField('الشهر', help_text='يُخزَّن أول الشهر للتوحيد.')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    processed_on = models.DateField('تاريخ المعالجة', null=True, blank=True)

    class Meta:
        verbose_name = 'مسير راتب'
        verbose_name_plural = 'مسايير الرواتب'
        db_table = 'hr_payroll_run'
        ordering = ['-period']
        constraints = [
            models.UniqueConstraint(fields=['school', 'period'], name='uniq_payroll_period_per_school'),
        ]

    def __str__(self):
        return f'مسير {self.period:%Y-%m}'


class PayrollEntry(SchoolScopedModel, TimeStampedModel):
    """سطر راتب موظف ضمن مسير — يجمّع البدلات والخصومات بدل حقول متكررة."""

    payroll = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name='entries',
                                verbose_name='المسير')
    staff = models.ForeignKey(StaffProfile, on_delete=models.PROTECT, related_name='payroll_entries',
                              verbose_name='الموظف')
    basic_salary = models.DecimalField('الأساسي', max_digits=12, decimal_places=2)
    allowances = models.DecimalField('البدلات', max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField('الخصومات', max_digits=12, decimal_places=2, default=0)
    net_salary = models.DecimalField('الصافي', max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'سطر راتب'
        verbose_name_plural = 'أسطر الرواتب'
        db_table = 'hr_payroll_entry'
        # بلا ترتيب افتراضي تُعطي الترقيم نتائج غير متسقة بين صفحة وأخرى
        ordering = ['-payroll__period', 'staff__full_name']
        constraints = [
            models.UniqueConstraint(fields=['payroll', 'staff'], name='uniq_staff_per_payroll'),
            models.CheckConstraint(condition=models.Q(net_salary__gte=0),
                                   name='ck_net_salary_positive'),
        ]

    def __str__(self):
        return f'{self.staff} — {self.net_salary}'


class AttendanceLog(SchoolScopedModel, TimeStampedModel):
    """حضور الموظفين — يوم واحد لكل موظف لا أكثر."""

    class Status(models.TextChoices):
        PRESENT = 'present', 'حاضر'
        ABSENT = 'absent', 'غائب'
        LATE = 'late', 'متأخر'
        LEAVE = 'leave', 'إجازة'

    staff = models.ForeignKey(StaffProfile, on_delete=models.CASCADE, related_name='attendance_logs',
                              verbose_name='الموظف')
    date = models.DateField('التاريخ')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'سجل حضور وظيفي'
        verbose_name_plural = 'سجلات الحضور الوظيفي'
        db_table = 'hr_attendance_log'
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['staff', 'date'], name='uniq_staff_attendance_date'),
        ]

    def __str__(self):
        return f'{self.staff} — {self.date}'
