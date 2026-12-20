"""نماذج الأنظمة الإضافية: التنقيط والشارات والتحديات والمكافآت والمعدات واستطلاعات الرأي والشكاوى."""
from django.conf import settings
from django.db import models

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel


class GamificationPoint(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """رصيد نقاط الطالب في نظام التنقيط."""

    student = models.OneToOneField('sx_students.Student', on_delete=models.CASCADE,
                                   related_name='gamification_points', verbose_name='الطالب')
    total_points = models.PositiveIntegerField('إجمالي النقاط', default=0)
    level = models.PositiveIntegerField('المستوى', default=1)

    class Meta:
        verbose_name = 'رصيد تنقيط'
        verbose_name_plural = 'أرصدة التنقيط'
        db_table = 'extras_gamification_point'

    def __str__(self):
        return f'{self.student}: {self.total_points} نقطة'


class PointsTransaction(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """معاملة نقاط (كسب/صرف/خصم)."""

    class TransactionType(models.TextChoices):
        EARNED = 'earned', 'مكتسبة'
        SPENT = 'spent', 'مستهلكة'
        DEDUCTED = 'deducted', 'مخصومة'
        BONUS = 'bonus', 'مكافأة'
        REFUNDED = 'refunded', 'مُستردة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='extras_points_transactions',
                                verbose_name='الطالب')
    transaction_type = models.CharField('نوع المعاملة', max_length=20,
                                        choices=TransactionType.choices)
    points = models.IntegerField('النقاط')
    description = models.CharField('الوصف', max_length=200, blank=True)
    related_to = models.CharField('مرتبط بـ', max_length=100, blank=True)
    related_id = models.PositiveIntegerField('معرف المرتبط', null=True, blank=True)

    class Meta:
        verbose_name = 'معاملة نقاط'
        verbose_name_plural = 'معاملات النقاط'
        db_table = 'extras_points_transaction'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student}: {self.points} ({self.get_transaction_type_display()})'


class Badge(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """شارة تُمنح للطلاب."""

    class Rarity(models.TextChoices):
        COMMON = 'common', 'عادية'
        RARE = 'rare', 'نادرة'
        EPIC = 'epic', 'ملحمية'
        LEGENDARY = 'legendary', 'أسطورية'

    name = models.CharField('اسم الشارة', max_length=100)
    description = models.TextField('الوصف', blank=True)
    icon = models.ImageField('الأيقونة', upload_to='extras/badges/', null=True, blank=True)
    rarity = models.CharField('الندرة', max_length=20, choices=Rarity.choices,
                              default=Rarity.COMMON)
    points_required = models.PositiveIntegerField('النقاط المطلوبة', default=0)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'شارة'
        verbose_name_plural = 'الشارات'
        db_table = 'extras_badge'
        ordering = ['-rarity', 'name']

    def __str__(self):
        return self.name


class StudentBadge(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """شارة حصل عليها طالب."""

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='extras_badges', verbose_name='الطالب')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE,
                              related_name='student_badges', verbose_name='الشارة')
    earned_at = models.DateTimeField('تاريخ الحصول', auto_now_add=True)
    is_displayed = models.BooleanField('معروضة', default=True)

    class Meta:
        verbose_name = 'شارة طالب'
        verbose_name_plural = 'شارات الطلاب'
        db_table = 'extras_student_badge'
        ordering = ['-earned_at']
        constraints = [
            models.UniqueConstraint(fields=['student', 'badge'],
                                    name='uniq_extras_student_badge'),
        ]

    def __str__(self):
        return f'{self.student} - {self.badge}'


class Challenge(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تحدٍّ جماعي أو فردي."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        ACTIVE = 'active', 'نشط'
        COMPLETED = 'completed', 'مكتمل'
        CANCELED = 'canceled', 'ملغي'

    class ChallengeType(models.TextChoices):
        INDIVIDUAL = 'individual', 'فردي'
        GROUP = 'group', 'جماعي'
        CLASS = 'class', 'صف دراسي'

    name = models.CharField('اسم التحدي', max_length=200)
    description = models.TextField('الوصف', blank=True)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    challenge_type = models.CharField('نوع التحدي', max_length=20,
                                      choices=ChallengeType.choices,
                                      default=ChallengeType.INDIVIDUAL)
    start_date = models.DateTimeField('تاريخ البداية', null=True, blank=True)
    end_date = models.DateTimeField('تاريخ النهاية', null=True, blank=True)
    points_reward = models.PositiveIntegerField('مكافأة النقاط', default=0)
    target_value = models.PositiveIntegerField('القيمة المستهدفة', default=0)
    max_participants = models.PositiveIntegerField('الحد الأقصى للمشاركين',
                                                   null=True, blank=True)

    class Meta:
        verbose_name = 'تحدٍّ'
        verbose_name_plural = 'التحديات'
        db_table = 'extras_challenge'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class GamificationReward(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مكافأة تُستبدل بالنقاط."""

    class Category(models.TextChoices):
        PHYSICAL = 'physical', 'مادية'
        DIGITAL = 'digital', 'رقمية'
        PRIVILEGE = 'privilege', 'امتياز'

    name = models.CharField('اسم المكافأة', max_length=200)
    description = models.TextField('الوصف', blank=True)
    category = models.CharField('الفئة', max_length=20, choices=Category.choices,
                                default=Category.PHYSICAL)
    points_cost = models.PositiveIntegerField('تكلفة النقاط')
    quantity_available = models.PositiveIntegerField('الكمية المتاحة',
                                                     null=True, blank=True)
    is_limited = models.BooleanField('محدودة', default=False)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'مكافأة تنقيط'
        verbose_name_plural = 'مكافآت التنقيط'
        db_table = 'extras_reward'
        ordering = ['points_cost', 'name']

    def __str__(self):
        return f'{self.name} ({self.points_cost} نقطة)'


class Equipment(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """معدة/جهاز مدرسي قابل للإعارة."""

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'متاح'
        RENTED = 'rented', 'معار'
        MAINTENANCE = 'maintenance', 'صيانة'
        RETIRED = 'retired', 'خارج الخدمة'

    name = models.CharField('اسم المعدة', max_length=160)
    code = models.CharField('الرمز', max_length=50, blank=True)
    category = models.CharField('الفئة', max_length=80, blank=True)
    quantity = models.PositiveIntegerField('الكمية', default=1)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.AVAILABLE)
    location = models.CharField('الموقع', max_length=160, blank=True)
    purchase_date = models.DateField('تاريخ الشراء', null=True, blank=True)
    unit_price = models.DecimalField('سعر الوحدة', max_digits=12, decimal_places=2,
                                     default=0)

    class Meta:
        verbose_name = 'معدة'
        verbose_name_plural = 'المعدات'
        db_table = 'extras_equipment'
        ordering = ['name']

    def __str__(self):
        return self.name


class EquipmentRental(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """عقد إعارة معدة."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        RETURNED = 'returned', 'مُعاد'
        OVERDUE = 'overdue', 'متأخر'
        CANCELLED = 'cancelled', 'ملغي'

    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE,
                                  related_name='rentals', verbose_name='المعدة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.SET_NULL,
                                null=True, blank=True,
                                related_name='equipment_rentals', verbose_name='الطالب')
    renter_name = models.CharField('اسم المستعير', max_length=160, blank=True)
    start_date = models.DateField('تاريخ البداية')
    end_date = models.DateField('تاريخ الإرجاع المتوقع', null=True, blank=True)
    returned_at = models.DateField('تاريخ الإرجاع الفعلي', null=True, blank=True)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.ACTIVE)
    deposit_amount = models.DecimalField('مبلغ التأمين', max_digits=12,
                                         decimal_places=2, default=0)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'إعارة معدة'
        verbose_name_plural = 'إعارات المعدات'
        db_table = 'extras_equipment_rental'
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.equipment} - {self.renter_name or self.student}'


class FeedbackSurvey(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """استطلاع رأي/تقييم ملاحظين."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        ACTIVE = 'active', 'نشط'
        CLOSED = 'closed', 'مغلق'
        ARCHIVED = 'archived', 'مؤرشف'

    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف', blank=True)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    start_date = models.DateTimeField('تاريخ البدء', null=True, blank=True)
    end_date = models.DateTimeField('تاريخ الانتهاء', null=True, blank=True)
    target_audience = models.CharField('الجمهور المستهدف', max_length=80,
                                       blank=True)

    class Meta:
        verbose_name = 'استطلاع رأي'
        verbose_name_plural = 'استطلاعات الرأي'
        db_table = 'extras_feedback_survey'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class FeedbackQuestion(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """سؤال داخل استطلاع."""

    class QuestionType(models.TextChoices):
        TEXT = 'text', 'نص حر'
        RATING = 'rating', 'تقييم بالنجوم'
        MULTIPLE_CHOICE = 'multiple_choice', 'اختيار متعدد'
        YES_NO = 'yes_no', 'نعم/لا'

    survey = models.ForeignKey(FeedbackSurvey, on_delete=models.CASCADE,
                               related_name='questions', verbose_name='الاستطلاع')
    question_text = models.TextField('نص السؤال')
    question_type = models.CharField('نوع السؤال', max_length=20,
                                     choices=QuestionType.choices,
                                     default=QuestionType.TEXT)
    options = models.JSONField('الخيارات', default=list, blank=True)
    order = models.PositiveSmallIntegerField('الترتيب', default=0)
    is_required = models.BooleanField('إلزامي', default=True)

    class Meta:
        verbose_name = 'سؤال استطلاع'
        verbose_name_plural = 'أسئلة الاستطلاعات'
        db_table = 'extras_feedback_question'
        ordering = ['survey', 'order']

    def __str__(self):
        return f'{self.survey} - {self.question_text[:50]}'


class Feedback(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """إجابة/ملاحظة مُدخلة على استطلاع."""

    survey = models.ForeignKey(FeedbackSurvey, on_delete=models.CASCADE,
                               related_name='responses', null=True, blank=True,
                               verbose_name='الاستطلاع')
    student = models.ForeignKey('sx_students.Student', on_delete=models.SET_NULL,
                                null=True, blank=True,
                                related_name='extras_feedback', verbose_name='الطالب')
    respondent_name = models.CharField('اسم المُقيّم', max_length=160, blank=True)
    rating = models.PositiveSmallIntegerField('التقييم', null=True, blank=True)
    comment = models.TextField('الملاحظة', blank=True)
    answers = models.JSONField('الإجابات', default=dict, blank=True)
    submitted_at = models.DateTimeField('تاريخ الإرسال', null=True, blank=True)

    class Meta:
        verbose_name = 'ملاحظة تقييم'
        verbose_name_plural = 'ملاحظات التقييم'
        db_table = 'extras_feedback'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.respondent_name or self.student} - {self.rating}'


class Complaint(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """شكوى أو مقترح."""

    class Category(models.TextChoices):
        ACADEMIC = 'academic', 'أكاديمي'
        FACILITY = 'facility', 'مرافق'
        STAFF = 'staff', 'كادر'
        OTHER = 'other', 'أخرى'

    class Priority(models.TextChoices):
        LOW = 'low', 'منخفضة'
        MEDIUM = 'medium', 'متوسطة'
        HIGH = 'high', 'عالية'
        CRITICAL = 'critical', 'حرجة'

    class Status(models.TextChoices):
        OPEN = 'open', 'مفتوحة'
        IN_PROGRESS = 'in_progress', 'قيد المعالجة'
        RESOLVED = 'resolved', 'محلولة'
        CLOSED = 'closed', 'مغلقة'

    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف')
    category = models.CharField('الفئة', max_length=20, choices=Category.choices,
                                default=Category.OTHER)
    priority = models.CharField('الأولوية', max_length=20, choices=Priority.choices,
                                default=Priority.MEDIUM)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.OPEN)
    student = models.ForeignKey('sx_students.Student', on_delete=models.SET_NULL,
                                null=True, blank=True,
                                related_name='extras_complaints', verbose_name='الطالب')
    reported_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='+',
                                    verbose_name='مقدّم الشكوى')
    resolution = models.TextField('الحل', blank=True)
    resolved_at = models.DateTimeField('تاريخ الحل', null=True, blank=True)

    class Meta:
        verbose_name = 'شكوى'
        verbose_name_plural = 'الشكاوى'
        db_table = 'extras_complaint'
        ordering = ['-created_at']

    def __str__(self):
        return self.title
