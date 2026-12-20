"""المدارس والسنون الدراسية — جذر العزل متعدد المدارس."""
from django.core.validators import RegexValidator
from django.db import models

from schoolx.common.models import AuditFieldsModel, TimeStampedModel

phone_validator = RegexValidator(
    regex=r'^\+?[0-9 ()-]{7,20}$',
    message='رقم هاتف غير صالح — أرقام ومسافات و+ فقط.',
)


class School(TimeStampedModel, AuditFieldsModel):
    """مدرسة مستقلة: كل جدول أعمال يشير إليها، ولا استعلام يعبر بينها."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشطة'
        SUSPENDED = 'suspended', 'موقوفة'
        ARCHIVED = 'archived', 'مؤرشفة'

    code = models.CharField('رمز المدرسة', max_length=16, unique=True,
                            help_text='رمز لاتيني قصير يُستخدم في المعرّفات، مثل RAWBA.')
    name = models.CharField('اسم المدرسة', max_length=180)
    name_en = models.CharField('الاسم بالإنجليزية (اختياري)', max_length=180, blank=True)
    address = models.CharField('العنوان', max_length=255, blank=True)
    governorate = models.CharField('المحافظة', max_length=60, blank=True)
    phone = models.CharField('الهاتف', max_length=20, blank=True, validators=[phone_validator])
    email = models.EmailField('البريد', blank=True)
    principal_name = models.CharField('اسم المدير', max_length=180, blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        verbose_name = 'مدرسة'
        verbose_name_plural = 'المدارس'
        db_table = 'schools_school'
        ordering = ['name']

    def __str__(self):
        return self.name


class AcademicYear(TimeStampedModel):
    """سنة دراسية ضمن مدرسة — مفتاح لكل عمليات الحضور والدرجات والفوترة."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'جارية'
        CLOSED = 'closed', 'مغلقة'
        PLANNED = 'planned', 'مخططة'

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='academic_years',
                               verbose_name='المدرسة')
    code = models.CharField('رمز السنة', max_length=16,
                            help_text='مثال: AY-2425')
    name = models.CharField('التسمية المعروضة', max_length=60, help_text='مثال: 2024 / 2025')
    start_date = models.DateField('بداية السنة')
    end_date = models.DateField('نهاية السنة')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        verbose_name = 'سنة دراسية'
        verbose_name_plural = 'السنون الدراسية'
        db_table = 'schools_academic_year'
        ordering = ['-start_date']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_academic_year_per_school'),
            models.UniqueConstraint(fields=['school'], condition=models.Q(status='active'),
                                    name='uniq_active_year_per_school'),
            models.CheckConstraint(
                condition=models.Q(end_date__gt=models.F('start_date')),
                name='ck_academic_year_end_after_start',
            ),
        ]

    def __str__(self):
        return f'{self.school.code} / {self.name}'


class Stage(TimeStampedModel):
    """المرحلة الدراسية: الابتدائية أو المتوسطة أو الإعدادية."""

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='stages',
                               verbose_name='المدرسة')
    name = models.CharField('اسم المرحلة', max_length=80)
    grade_from = models.PositiveSmallIntegerField('من صف')
    grade_to = models.PositiveSmallIntegerField('إلى صف')

    class Meta:
        verbose_name = 'مرحلة'
        verbose_name_plural = 'المراحل'
        db_table = 'schools_stage'
        ordering = ['grade_from']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'], name='uniq_stage_name_per_school'),
            models.CheckConstraint(condition=models.Q(grade_to__gte=models.F('grade_from')),
                                   name='ck_stage_grade_range'),
        ]

    def __str__(self):
        return self.name
