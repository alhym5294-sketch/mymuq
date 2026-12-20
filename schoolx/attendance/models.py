"""حضور الطلاب — سجل واحد لكل طالب في حصة من يوم."""
from django.core.validators import MinValueValidator
from django.db import models

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel
from schoolx.schools.models import AcademicYear


class AttendancePeriod(TimeStampedModel, AuditFieldsModel):
    """الحصص المعتمدة في المدرسة: رقم الحصة ووقتها."""

    school = models.ForeignKey('sx_schools.School', on_delete=models.CASCADE,
                               related_name='attendance_periods', verbose_name='المدرسة')
    number = models.PositiveSmallIntegerField('رقم الحصة', validators=[MinValueValidator(1)])
    label = models.CharField('التسمية', max_length=48, blank=True)
    start_time = models.TimeField('بداية الحصة')
    end_time = models.TimeField('نهاية الحصة')
    is_break = models.BooleanField('استراحة', default=False)

    class Meta:
        verbose_name = 'حصة'
        verbose_name_plural = 'الحصص'
        db_table = 'attendance_period'
        ordering = ['number']
        constraints = [
            models.UniqueConstraint(fields=['school', 'number'], name='uniq_period_number_per_school'),
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F('start_time')),
                                   name='ck_period_end_after_start'),
        ]

    def __str__(self):
        return f'الحصة {self.number}'


class AttendanceEntry(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """سجل حضور طالب — الحالة لاتينية والواجهة تعرّبها عند العرض."""

    class Status(models.TextChoices):
        PRESENT = 'present', 'حاضر'
        ABSENT = 'absent', 'غائب'
        LATE = 'late', 'متأخر'
        EXCUSED = 'excused', 'بعذر'

    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT,
                                      related_name='attendance_entries',
                                      verbose_name='السنة الدراسية')
    enrollment = models.ForeignKey('sx_academics.Enrollment', on_delete=models.PROTECT,
                                   related_name='attendance_entries', verbose_name='الانتساب')
    date = models.DateField('التاريخ')
    period = models.ForeignKey(AttendancePeriod, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name='entries',
                               verbose_name='الحصة')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'سجل حضور'
        verbose_name_plural = 'سجلات الحضور'
        db_table = 'attendance_entry'
        ordering = ['-date', 'period__number']
        constraints = [
            # Postgres يرى NULL قيمًا متمايزة — القيد الثلاثي وحده كان يترك
            # تكرار سجل اليوم الكامل (period=None) بلا نهاية
            models.UniqueConstraint(fields=['enrollment', 'date'],
                                    condition=models.Q(period__isnull=True),
                                    name='uniq_attendance_per_day'),
            models.UniqueConstraint(fields=['enrollment', 'date', 'period'],
                                    condition=models.Q(period__isnull=False),
                                    name='uniq_attendance_per_slot'),
        ]
        indexes = [models.Index(fields=['school', 'date', 'status'], name='idx_attend_school_date')]

    def __str__(self):
        return f'{self.enrollment.student} — {self.date} — {self.get_status_display()}'
