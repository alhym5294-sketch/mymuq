"""الامتحانات والدرجات والنتائج والشهادات — كل السجلات مدرسية النطاق."""
from django.core.validators import MinValueValidator
from django.db import models

from schoolx.common.models import SchoolScopedModel, TimeStampedModel


class Exam(SchoolScopedModel, TimeStampedModel):
    """امتحان ورقي أو إلكتروني لمادة في صف ضمن سنة دراسية."""

    class Kind(models.TextChoices):
        WRITTEN = 'written', 'ورقي'
        ONLINE = 'online', 'إلكتروني'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        SCHEDULED = 'scheduled', 'مجدول'
        ACTIVE = 'active', 'قيد الأداء'
        COMPLETED = 'completed', 'مكتمل'
        CANCELLED = 'cancelled', 'ملغى'

    name = models.CharField('اسم الامتحان', max_length=160)
    kind = models.CharField('النوع', max_length=8, choices=Kind.choices, default=Kind.ONLINE)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.SCHEDULED)
    subject = models.ForeignKey('sx_academics.Subject', on_delete=models.PROTECT,
                                related_name='exams', verbose_name='المادة')
    school_class = models.ForeignKey('sx_academics.SchoolClass', on_delete=models.PROTECT,
                                     related_name='exams', verbose_name='الصف')
    academic_year = models.ForeignKey('sx_schools.AcademicYear', on_delete=models.PROTECT,
                                      related_name='exams', verbose_name='السنة الدراسية')
    date = models.DateField('التاريخ')
    duration_minutes = models.PositiveSmallIntegerField('المدة بالدقائق', default=60,
                                                        validators=[MinValueValidator(5)])
    total_marks = models.DecimalField('الدرجة الكلية', max_digits=6, decimal_places=2,
                                       validators=[MinValueValidator(1)])
    passing_marks = models.DecimalField('درجة النجاح', max_digits=6, decimal_places=2,
                                        validators=[MinValueValidator(0)])
    instructions = models.TextField('التعليمات', blank=True)
    allow_retake = models.BooleanField('يسمح بإعادة المحاولة', default=False)
    max_attempts = models.PositiveSmallIntegerField('أقصى عدد محاولات', default=1,
                                                    validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = 'امتحان'
        verbose_name_plural = 'الامتحانات'
        db_table = 'assessments_exam'
        ordering = ['-date', 'name']
        constraints = [
            models.CheckConstraint(condition=models.Q(passing_marks__lte=models.F('total_marks')),
                                   name='ck_exam_passing_lte_total'),
        ]
        indexes = [models.Index(fields=['school', 'date', 'status'], name='idx_exam_school_date')]

    def __str__(self):
        return f'{self.name} — {self.school_class}'


class ExamQuestion(TimeStampedModel):
    """سؤال ضمن امتحان إلكتروني — خياراته JSON وحرف الإجابة الصحيحة لاتيني."""

    class Type(models.TextChoices):
        MULTIPLE_CHOICE = 'mcq', 'اختيار من متعدد'
        TRUE_FALSE = 'true_false', 'صح وخطأ'
        SHORT_ANSWER = 'short', 'إجابة قصيرة'

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions',
                             verbose_name='الامتحان')
    type = models.CharField('نوع السؤال', max_length=16, choices=Type.choices,
                            default=Type.MULTIPLE_CHOICE)
    text = models.CharField('نص السؤال', max_length=500)
    options = models.JSONField('الخيارات', default=list, blank=True)
    correct_answer = models.CharField('الإجابة الصحيحة', max_length=255)
    marks = models.DecimalField('الدرجة', max_digits=5, decimal_places=2,
                                 validators=[MinValueValidator(0.5)])
    order = models.PositiveSmallIntegerField('الترتيب', default=1,
                                              validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = 'سؤال'
        verbose_name_plural = 'أسئلة الامتحان'
        db_table = 'assessments_exam_question'
        ordering = ['order', 'pk']
        constraints = [
            models.UniqueConstraint(fields=['exam', 'order'], name='uniq_question_order_per_exam'),
        ]

    def __str__(self):
        return f'{self.exam} — س{self.order}'


class ExamAttempt(SchoolScopedModel, TimeStampedModel):
    """محاولة طالب على امتحان — التصحيح الذاتي يجمع درجات الأسئلة الموضوعية."""

    class Status(models.TextChoices):
        IN_PROGRESS = 'in_progress', 'قيد الأداء'
        SUBMITTED = 'submitted', 'مُرسَل'
        GRADED = 'graded', 'مصحَّح'

    exam = models.ForeignKey(Exam, on_delete=models.PROTECT, related_name='attempts',
                             verbose_name='الامتحان')
    enrollment = models.ForeignKey('sx_academics.Enrollment', on_delete=models.PROTECT,
                                   related_name='exam_attempts', verbose_name='الانتساب')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.IN_PROGRESS)
    started_at = models.DateTimeField('بداية المحاولة', auto_now_add=True)
    submitted_at = models.DateTimeField('وقت الإرسال', null=True, blank=True)
    auto_score = models.DecimalField('الدرجة الذاتية', max_digits=6, decimal_places=2,
                                      null=True, blank=True)

    class Meta:
        verbose_name = 'محاولة امتحان'
        verbose_name_plural = 'محاولات الامتحان'
        db_table = 'assessments_exam_attempt'
        ordering = ['-started_at']
        # لا قيد فريد هنا: الإعادة المشروطة تعني أكثر من محاولة، والعدّ يُفرض في المسلسل
        indexes = [models.Index(fields=['school', 'exam'], name='idx_attempt_school_exam')]

    def __str__(self):
        return f'{self.enrollment.student} — {self.exam}'

    def is_passed(self):
        return self.auto_score is not None and self.auto_score >= self.exam.passing_marks


class ExamAnswer(models.Model):
    """إجابة سؤال ضمن محاولة — تُكتب من الخادم بعد التصحيح لا من المتصفح."""

    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='answers',
                                verbose_name='المحاولة')
    question = models.ForeignKey(ExamQuestion, on_delete=models.PROTECT, related_name='answers',
                                 verbose_name='السؤال')
    answer = models.CharField('الإجابة', max_length=255, blank=True)
    is_correct = models.BooleanField('صحيحة', default=False)
    marks_awarded = models.DecimalField('الدرجة الممنوحة', max_digits=5, decimal_places=2,
                                         default=0)

    class Meta:
        verbose_name = 'إجابة'
        verbose_name_plural = 'إجابات المحاولة'
        db_table = 'assessments_exam_answer'
        constraints = [
            models.UniqueConstraint(fields=['attempt', 'question'], name='uniq_answer_per_question'),
        ]

    def __str__(self):
        return f'{self.attempt} — {self.question}'


class Grade(SchoolScopedModel, TimeStampedModel):
    """درجة مكتوبة لطالب في مادة وفصل — القيد الفريد يمنع ازدواج الرصد."""

    class Term(models.TextChoices):
        FIRST = 'T1', 'الفصل الأول'
        SECOND = 'T2', 'الفصل الثاني'
        THIRD = 'T3', 'الفصل الثالث'
        FINAL = 'final', 'الدور النهائي'

    enrollment = models.ForeignKey('sx_academics.Enrollment', on_delete=models.PROTECT,
                                   related_name='grades', verbose_name='الانتساب')
    subject = models.ForeignKey('sx_academics.Subject', on_delete=models.PROTECT,
                                related_name='grades', verbose_name='المادة')
    academic_year = models.ForeignKey('sx_schools.AcademicYear', on_delete=models.PROTECT,
                                      related_name='grades', verbose_name='السنة الدراسية')
    term = models.CharField('الفصل', max_length=8, choices=Term.choices)
    score = models.DecimalField('الدرجة', max_digits=6, decimal_places=2)
    max_score = models.DecimalField('الدرجة الكلية', max_digits=6, decimal_places=2, default=100)
    note = models.CharField('ملاحظة', max_length=255, blank=True)

    class Meta:
        verbose_name = 'درجة'
        verbose_name_plural = 'الدرجات'
        db_table = 'assessments_grade'
        ordering = ['-academic_year__start_date', 'subject__name']
        constraints = [
            models.UniqueConstraint(fields=['enrollment', 'subject', 'term'],
                                    name='uniq_grade_enrollment_subject_term'),
            models.CheckConstraint(condition=models.Q(score__gte=0, score__lte=models.F('max_score')),
                                   name='ck_grade_score_range'),
        ]
        indexes = [models.Index(fields=['school', 'academic_year', 'term'],
                                name='idx_grade_school_year_term')]

    def __str__(self):
        return f'{self.enrollment.student} — {self.subject} — {self.score}'


class Certificate(SchoolScopedModel, TimeStampedModel):
    """شهادة طالب — الرمز يُسلسَل على الخادم لا في المتصفح."""

    class Type(models.TextChoices):
        GRADUATION = 'graduation', 'تخرج'
        HONOR_ROLL = 'honor', 'لوحة الشرف'
        ATTENDANCE = 'attendance', 'حضور متميز'
        OTHER = 'other', 'أخرى'

    class Status(models.TextChoices):
        PENDING = 'pending', 'بانتظار الإصدار'
        ISSUED = 'issued', 'منوحة'
        REVOKED = 'revoked', 'مسحوبة'

    code = models.CharField('رمز الشهادة', max_length=32)
    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='certificates', verbose_name='الطالب')
    academic_year = models.ForeignKey('sx_schools.AcademicYear', null=True, blank=True,
                                      on_delete=models.PROTECT, related_name='certificates',
                                      verbose_name='السنة الدراسية')
    type = models.CharField('نوع الشهادة', max_length=16, choices=Type.choices,
                            default=Type.GRADUATION)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    issued_on = models.DateField('تاريخ الإصدار', null=True, blank=True)

    class Meta:
        verbose_name = 'شهادة'
        verbose_name_plural = 'الشهادات'
        db_table = 'assessments_certificate'
        ordering = ['-issued_on', '-id']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_certificate_code_per_school'),
            models.CheckConstraint(
                condition=(models.Q(status='pending') | models.Q(issued_on__isnull=False)),
                name='ck_issued_certificate_has_date'),
        ]

    def __str__(self):
        return f'{self.code} — {self.student}'
