"""الطلاب وأولياء الأمور وطلبات القبول."""
from django.core.validators import RegexValidator, ValidationError
from django.db import models
from django.utils import timezone

from schoolx.common.models import SchoolScopedModel, TimeStampedModel
from schoolx.schools.models import Stage

iraq_phone_validator = RegexValidator(
    regex=r'^07[3-9]\d{8}$',
    message='رقم هاتف عراقي غير صالح — يجب أن يبدأ بـ07 وأن يتكون من 11 رقماً.',
)
BLOOD_GROUPS = [('O+', 'O+'), ('O-', 'O-'), ('A+', 'A+'), ('A-', 'A-'),
                ('B+', 'B+'), ('B-', 'B-'), ('AB+', 'AB+'), ('AB-', 'AB-')]


def validate_iraqi_national_id(value):
    """الجنسية العراقية: 9 أرقام تبدأ بـ1 — تُخزّن مشفّرة في الإنتاج عند الحاجة."""
    digits = ''.join(ch for ch in str(value) if ch.isdigit())
    if digits and (len(digits) != 9 or not digits.startswith('1')):
        raise ValidationError('رقم الجنسية يجب أن يكون 9 أرقام ويبدأ بـ1.')


class Student(SchoolScopedModel, TimeStampedModel):
    """طالب واحد لكل مدرسة؛ الرمز المدرسي فريد داخل المدرسة لا عالمياً."""

    class Gender(models.TextChoices):
        MALE = 'M', 'ذكر'
        FEMALE = 'F', 'أنثى'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        PENDING = 'pending', 'قيد القبول'
        TRANSFERRED = 'transferred', 'منقول'
        WITHDRAWN = 'withdrawn', 'منسحب'
        GRADUATED = 'graduated', 'متخرج'

    code = models.CharField('الرمز المدرسي', max_length=24,
                            help_text='مثال: ST-2024-0847')
    full_name = models.CharField('الاسم الكامل', max_length=180)
    gender = models.CharField('الجنس', max_length=1, choices=Gender.choices)
    birth_date = models.DateField('تاريخ الميلاد')
    blood_group = models.CharField('فصيلة الدم', max_length=3, choices=BLOOD_GROUPS, blank=True)
    nationality = models.CharField('الجنسية', max_length=60, default='عراقي')
    national_id = models.CharField('رقم الجنسية', max_length=16, blank=True,
                                   validators=[validate_iraqi_national_id])
    governorate = models.CharField('المحافظة', max_length=60, blank=True)
    address = models.CharField('العنوان', max_length=255, blank=True)
    primary_phone = models.CharField('هاتف وليّ الأمر', max_length=11, blank=True,
                                     validators=[iraq_phone_validator])
    email = models.EmailField('البريد', blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ACTIVE)
    stage = models.ForeignKey(Stage, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name='students', verbose_name='المرحلة')
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'طالب'
        verbose_name_plural = 'الطلاب'
        db_table = 'students_student'
        ordering = ['full_name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'code'], name='uniq_student_code_per_school'),
            models.UniqueConstraint(fields=['school', 'national_id'],
                                    condition=~models.Q(national_id=''),
                                    name='uniq_student_national_id_per_school'),
        ]
        indexes = [models.Index(fields=['school', 'status'], name='idx_student_school_status')]

    def __str__(self):
        return f'{self.full_name} ({self.code})'

    def clean(self):
        super().clean()
        if self.birth_date and self.birth_date > timezone.localdate():
            raise ValidationError({'birth_date': 'تاريخ الميلاد لا يمكن أن يكون في المستقبل.'})

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.localdate()
        years = today.year - self.birth_date.year
        if (today.month, today.day) < (self.birth_date.month, self.birth_date.day):
            years -= 1
        return years

    @property
    def active_enrollment(self):
        """الانتساب الجاري: من القائمة المحمّلة إن وُجدت، وإلا باستعلام واحد.

        قائمة الطلاب تحمّل `current_enrollments` بجلب واحد مشروط بانتساب نشط في
        سنة نشطة، فيبقى عدد الاستعلامات ثابتاً مع كبر الجدول.
        """
        cached = getattr(self, 'current_enrollments', None)
        if cached is not None:
            return cached[0] if cached else None
        return (self.enrollments.select_related('school_class__section')
                .filter(status='active', is_archived=False,
                        academic_year__status='active')
                .order_by('-academic_year__start_date').first())


class Guardian(SchoolScopedModel, TimeStampedModel):
    """وليّ أمر — قد يلي أكثر من طالب في نفس المدرسة."""

    class Relation(models.TextChoices):
        FATHER = 'father', 'الأب'
        MOTHER = 'mother', 'الأم'
        BROTHER = 'brother', 'الأخ'
        SISTER = 'sister', 'الأخت'
        GRANDFATHER = 'grandfather', 'الجد'
        GRANDMOTHER = 'grandmother', 'الجدة'
        OTHER = 'other', 'أخرى'

    full_name = models.CharField('اسم الوليّ', max_length=180)
    relation = models.CharField('صلة القرابة', max_length=16, choices=Relation.choices,
                                default=Relation.FATHER)
    phone = models.CharField('الهاتف', max_length=11, validators=[iraq_phone_validator])
    alt_phone = models.CharField('هاتف بديل', max_length=11, blank=True,
                                 validators=[iraq_phone_validator])
    email = models.EmailField('البريد', blank=True)
    occupation = models.CharField('المهنة', max_length=120, blank=True)
    address = models.CharField('العنوان', max_length=255, blank=True)
    is_primary_contact = models.BooleanField('جهة الاتصال الأساسية', default=True)

    class Meta:
        verbose_name = 'وليّ أمر'
        verbose_name_plural = 'أولياء الأمور'
        db_table = 'students_guardian'
        ordering = ['full_name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'full_name', 'phone'],
                                    name='uniq_guardian_per_school'),
        ]

    def __str__(self):
        return self.full_name


class StudentGuardian(SchoolScopedModel, TimeStampedModel):
    """ربط الطالب بوليّه (أكثر من وليّ للطالب الواحد) مع تحديد المخوّلة."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='guardians',
                                verbose_name='الطالب')
    guardian = models.ForeignKey(Guardian, on_delete=models.CASCADE, related_name='students',
                                 verbose_name='وليّ الأمر')
    is_primary = models.BooleanField('الجهة الأساسية', default=False)
    pickup_allowed = models.BooleanField('مخوّل بالاستلام', default=True)

    class Meta:
        verbose_name = 'علاقة طالب بوليّ'
        verbose_name_plural = 'علاقات الطلاب بأوليائهم'
        db_table = 'students_student_guardian'
        constraints = [
            models.UniqueConstraint(fields=['student', 'guardian'], name='uniq_student_guardian'),
            models.UniqueConstraint(fields=['student'], condition=models.Q(is_primary=True),
                                    name='uniq_primary_guardian_per_student'),
        ]

    def __str__(self):
        return f'{self.student.full_name} — {self.guardian.full_name}'


class Admission(SchoolScopedModel, TimeStampedModel):
    """طلب قبول مستقل عن الانتساب — يبقى في مسار القبول حتى قرار نهائي."""

    class Stage_(models.TextChoices):
        NEW = 'new', 'جديد'
        REVIEW = 'review', 'قيد المراجعة'
        INTERVIEW = 'interview', 'مقابلة'
        ACCEPTED = 'accepted', 'مقبول'
        REJECTED = 'rejected', 'مرفوض'

    reference = models.CharField('رقم الطلب', max_length=24)
    applicant_name = models.CharField('اسم المتقدم', max_length=180)
    gender = models.CharField('الجنس', max_length=1, choices=Student.Gender.choices)
    birth_date = models.DateField('تاريخ الميلاد')
    requested_grade = models.PositiveSmallIntegerField('الصف المطلوب')
    stage = models.CharField('مرحلة الطلب', max_length=16, choices=Stage_.choices,
                             default=Stage_.NEW)
    applied_on = models.DateField('تاريخ الطلب')
    guardian_name = models.CharField('اسم الوليّ', max_length=180)
    guardian_phone = models.CharField('هاتف الوليّ', max_length=11,
                                      validators=[iraq_phone_validator])
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name='admissions', verbose_name='الطالب الناتج')

    class Meta:
        verbose_name = 'طلب قبول'
        verbose_name_plural = 'طلبات القبول'
        db_table = 'students_admission'
        ordering = ['-applied_on']
        constraints = [
            models.UniqueConstraint(fields=['school', 'reference'], name='uniq_admission_ref_per_school'),
        ]

    def __str__(self):
        return f'{self.reference} — {self.applicant_name}'
