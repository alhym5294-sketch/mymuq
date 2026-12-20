"""الصفوف والشعب والمواد والتدريس — البنية الأكاديمية داخل كل مدرسة."""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from schoolx.common.models import SchoolScopedModel, TimeStampedModel
from schoolx.schools.models import AcademicYear, Stage


class Subject(SchoolScopedModel, TimeStampedModel):
    """مادة دراسية; الرمز لاتيني ثابت ويُعرَّب في الواجهة عند العرض."""

    code = models.CharField('رمز المادة', max_length=16)
    name = models.CharField('اسم المادة', max_length=120)
    stage = models.ForeignKey(Stage, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name='subjects', verbose_name='المرحلة')
    weekly_hours = models.PositiveSmallIntegerField('الحصص الأسبوعية', default=4,
                                                    validators=[MinValueValidator(0),
                                                                MaxValueValidator(40)])

    class Meta:
        verbose_name = 'مادة'
        verbose_name_plural = 'المواد الدراسية'
        db_table = 'academics_subject'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_subject_code_per_school'),
        ]

    def __str__(self):
        return self.name


class Section(SchoolScopedModel, TimeStampedModel):
    """الشعبة داخل صف: A، B، C … بسعة محدودة."""

    name = models.CharField('اسم الشعبة', max_length=16)
    capacity = models.PositiveSmallIntegerField('السعة', default=35,
                                                validators=[MinValueValidator(1),
                                                            MaxValueValidator(200)])

    class Meta:
        verbose_name = 'شعبة'
        verbose_name_plural = 'الشعب'
        db_table = 'academics_section'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'], name='uniq_section_name_per_school'),
        ]

    def __str__(self):
        return self.name


class SchoolClass(SchoolScopedModel, TimeStampedModel):
    """صف دراسي بشعبة واحدة: السابع / A — المرجع الذي يُسجَّل فيه الطلاب."""

    label = models.CharField('التسمية', max_length=32, help_text='مثال: 7-A')
    grade_number = models.PositiveSmallIntegerField('رقم الصف',
                                                    validators=[MinValueValidator(1),
                                                                MaxValueValidator(12)])
    stage = models.ForeignKey(Stage, on_delete=models.PROTECT, related_name='classes',
                              verbose_name='المرحلة')
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name='classes',
                                verbose_name='الشعبة')
    room = models.CharField('القاعة', max_length=60, blank=True)
    capacity = models.PositiveSmallIntegerField('السعة', default=35,
                                                validators=[MinValueValidator(1),
                                                            MaxValueValidator(200)])

    class Meta:
        verbose_name = 'صف دراسي'
        verbose_name_plural = 'الصفوف الدراسية'
        db_table = 'academics_school_class'
        ordering = ['grade_number', 'section__name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'grade_number', 'section'],
                                    name='uniq_grade_section_per_school'),
            models.UniqueConstraint(fields=['school', 'label'], name='uniq_class_label_per_school'),
        ]

    def __str__(self):
        return self.label

    def count_active_enrollments(self):
        """عدّ انتسابات هذا الصف — للسطر الوحيد؛ القوائم تعتمد التجميع في المسلسل."""
        return self.enrollments.filter(status=Enrollment.Status.ACTIVE,
                                       is_archived=False,
                                       academic_year__status='active').count()


class TeachingAssignment(SchoolScopedModel, TimeStampedModel):
    """تكليف معلم بمادة في صف ضمن سنة دراسية — ممنوع التكرار لنفس الفترة."""

    teacher = models.ForeignKey('sx_hr.StaffProfile', on_delete=models.CASCADE,
                                related_name='teaching_assignments', verbose_name='المعلم')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='assignments',
                                verbose_name='المادة')
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE,
                                     related_name='assignments', verbose_name='الصف')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE,
                                      related_name='teaching_assignments',
                                      verbose_name='السنة الدراسية')

    class Meta:
        verbose_name = 'تكليف تدريس'
        verbose_name_plural = 'تكاليف التدريس'
        db_table = 'academics_teaching_assignment'
        constraints = [
            models.UniqueConstraint(fields=['teacher', 'subject', 'school_class', 'academic_year'],
                                    name='uniq_teaching_assignment'),
        ]

    def __str__(self):
        return f'{self.teacher} — {self.subject} — {self.school_class}'


class Enrollment(SchoolScopedModel, TimeStampedModel):
    """انتساب طالب إلى صف في سنة دراسية — يسمح بالتاريخ دون حذف السجلات."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'مستمر'
        PENDING = 'pending', 'قيد القبول'
        TRANSFERRED = 'transferred', 'منقول'
        WITHDRAWN = 'withdrawn', 'منسحب'
        GRADUATED = 'graduated', 'متخرج'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='enrollments', verbose_name='الطالب')
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT,
                                     related_name='enrollments', verbose_name='الصف')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT,
                                      related_name='enrollments', verbose_name='السنة الدراسية')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)
    enrolled_on = models.DateField('تاريخ الانتساب')
    left_on = models.DateField('تاريخ المغادرة', null=True, blank=True)

    class Meta:
        verbose_name = 'انتساب'
        verbose_name_plural = 'الانتسابات'
        db_table = 'academics_enrollment'
        ordering = ['-enrolled_on']
        constraints = [
            # فردي فقط للانتساب الحي: منسحب/مؤرشف لا يمنع إعادة تسجيل في نفس السنة
            models.UniqueConstraint(fields=['student', 'academic_year'],
                                    condition=models.Q(status='active', is_archived=False),
                                    name='uniq_enrollment_student_year'),
        ]
        indexes = [models.Index(fields=['school_class', 'status'], name='idx_enroll_class_status')]

    def __str__(self):
        return f'{self.student} — {self.school_class}'
