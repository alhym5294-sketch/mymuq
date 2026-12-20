"""نماذج نظام المكافآت والنقاط (Gamification)."""
from django.db import models
from django.contrib.auth import get_user_model

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel

User = get_user_model()


class PointsSystem(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """نظام النقاط للمدرسة."""

    name = models.CharField('اسم النظام', max_length=100)
    description = models.TextField('الوصف', blank=True)
    points_per_attendance = models.PositiveIntegerField('نقاط الحضور', default=1)
    points_per_assignment = models.PositiveIntegerField('نقاط الواجب', default=5)
    points_per_exam = models.PositiveIntegerField('نقاط الامتحان', default=10)
    points_per_achievement = models.PositiveIntegerField('نقاط الإنجاز', default=20)
    deduction_for_absence = models.PositiveIntegerField('خصم الغياب', default=2)
    deduction_for_late = models.PositiveIntegerField('خصم التأخر', default=1)
    level_1_threshold = models.PositiveIntegerField('حد المستوى 1', default=100)
    level_2_threshold = models.PositiveIntegerField('حد المستوى 2', default=500)
    level_3_threshold = models.PositiveIntegerField('حد المستوى 3', default=1000)
    level_4_threshold = models.PositiveIntegerField('حد المستوى 4', default=2000)
    level_5_threshold = models.PositiveIntegerField('حد المستوى 5', default=5000)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'نظام نقاط'
        verbose_name_plural = 'أنظمة النقاط'
        db_table = 'wellness_points_system'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class StudentPoints(TimeStampedModel):
    """رصيد نقاط الطالب."""

    student = models.OneToOneField('sx_students.Student', on_delete=models.CASCADE,
                                    related_name='points_balance', verbose_name='الطالب')
    total_points = models.PositiveIntegerField('إجمالي النقاط', default=0)
    available_points = models.PositiveIntegerField('النقاط المتاحة', default=0)
    spent_points = models.PositiveIntegerField('النقاط المستهلكة', default=0)
    current_level = models.PositiveIntegerField('المستوى الحالي', default=1)
    level_progress = models.PositiveIntegerField('تقدم المستوى (%)', default=0)

    class Meta:
        verbose_name = 'رصيد نقاط'
        verbose_name_plural = 'أرصدة النقاط'
        db_table = 'wellness_student_points'

    def __str__(self):
        return f'{self.student}: {self.available_points} نقطة'


class PointsTransaction(TimeStampedModel):
    """معاملة نقاط."""

    class TransactionType(models.TextChoices):
        EARNED = 'earned', 'مكتسبة'
        SPENT = 'spent', 'مستهلكة'
        DEDUCTED = 'deducted', 'مخصومة'
        BONUS = 'bonus', 'مكافأة'
        REFUNDED = 'refunded', 'مُستردة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='points_transactions', verbose_name='الطالب')
    transaction_type = models.CharField('نوع المعاملة', max_length=20,
                                        choices=TransactionType.choices)
    points = models.IntegerField('النقاط')
    description = models.CharField('الوصف', max_length=200)
    related_to = models.CharField('مرتبط بـ', max_length=100, blank=True)
    related_id = models.PositiveIntegerField('معرف المرتبط', null=True, blank=True)

    class Meta:
        verbose_name = 'معاملة نقاط'
        verbose_name_plural = 'معاملات النقاط'
        db_table = 'wellness_points_transaction'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['student', 'created_at'],
                                name='idx_transaction_student_date')]

    def __str__(self):
        return f'{self.student}: {self.points} ({self.get_transaction_type_display()})'


class Badge(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """شارة (Badge)."""

    class Rarity(models.TextChoices):
        COMMON = 'common', 'عادية'
        RARE = 'rare', 'نادرة'
        EPIC = 'epic', 'أسطورية'
        LEGENDARY = 'legendary', 'أسطورية فريدة'

    name = models.CharField('اسم الشارة', max_length=100)
    description = models.TextField('الوصف')
    icon = models.ImageField('الأيقونة', upload_to='badges/', null=True, blank=True)
    rarity = models.CharField('الندرة', max_length=20, choices=Rarity.choices,
                              default=Rarity.COMMON)
    points_required = models.PositiveIntegerField('النقاط المطلوبة', default=0)
    conditions = models.JSONField('الشروط', default=dict)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'شارة'
        verbose_name_plural = 'الشارات'
        db_table = 'wellness_badge'
        ordering = ['-rarity', 'name']

    def __str__(self):
        return self.name


class StudentBadge(TimeStampedModel):
    """شارة حصل عليها طالب."""

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='badges', verbose_name='الطالب')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE,
                               related_name='awarded_to', verbose_name='الشارة')
    earned_at = models.DateTimeField('تاريخ الحصول', auto_now_add=True)
    is_displayed = models.BooleanField('معروضة', default=True)

    class Meta:
        verbose_name = 'شارة طالب'
        verbose_name_plural = 'شارات الطلاب'
        db_table = 'wellness_student_badge'
        ordering = ['-earned_at']
        constraints = [
            models.UniqueConstraint(fields=['student', 'badge'], name='uniq_student_badge'),
        ]

    def __str__(self):
        return f'{self.student} - {self.badge}'


class Reward(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """مكافأة قابلة للاستبدال."""

    class Category(models.TextChoices):
        PHYSICAL = 'physical', 'مادية'
    DIGITAL = 'digital', 'رقمية'
    PRIVILEGE = 'privilege', 'امتياز'

    name = models.CharField('اسم المكافأة', max_length=200)
    description = models.TextField('الوصف')
    category = models.CharField('الفئة', max_length=20, choices=Category.choices)
    image = models.ImageField('الصورة', upload_to='rewards/', null=True, blank=True)
    points_cost = models.PositiveIntegerField('تكلفة النقاط')
    quantity_available = models.PositiveIntegerField('الكمية المتاحة', null=True, blank=True)
    is_active = models.BooleanField('نشط', default=True)
    is_limited = models.BooleanField('محدودة', default=False)

    class Meta:
        verbose_name = 'مكافأة'
        verbose_name_plural = 'المكافآت'
        db_table = 'wellness_reward'
        ordering = ['-is_active', 'points_cost']

    def __str__(self):
        return f'{self.name} ({self.points_cost} نقطة)'


class RewardRedemption(TimeStampedModel):
    """استبدال مكافأة."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد الانتظار'
        APPROVED = 'approved', 'موافق عليه'
        REJECTED = 'rejected', 'مرفوض'
        COMPLETED = 'completed', 'مكتمل'

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='reward_redemptions', verbose_name='الطالب')
    reward = models.ForeignKey(Reward, on_delete=models.PROTECT,
                               related_name='redemptions', verbose_name='المكافأة')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.PENDING)
    points_spent = models.PositiveIntegerField('النقاط المستهلكة')
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                      related_name='processed_redemptions', verbose_name='عالج بواسطة')
    processed_at = models.DateTimeField('تاريخ المعالجة', null=True, blank=True)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'استبدال مكافأة'
        verbose_name_plural = 'استبدالات المكافآت'
        db_table = 'wellness_reward_redemption'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student} - {self.reward}'


class Leaderboard(TimeStampedModel):
    """لوحة المتصدرين."""

    class Period(models.TextChoices):
        DAILY = 'daily', 'يومي'
        WEEKLY = 'weekly', 'أسبوعي'
        MONTHLY = 'monthly', 'شهري'
        ALL_TIME = 'all_time', 'كل الأوقات'

    school = models.ForeignKey('sx_schools.School', on_delete=models.CASCADE,
                               related_name='leaderboards', verbose_name='المدرسة')
    name = models.CharField('اسم اللوحة', max_length=100)
    period = models.CharField('الفترة', max_length=20, choices=Period.choices)
    start_date = models.DateField('تاريخ البداية', null=True, blank=True)
    end_date = models.DateField('تاريخ النهاية', null=True, blank=True)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'لوحة متصدرين'
        verbose_name_plural = 'لوحات المتصدرين'
        db_table = 'wellness_leaderboard'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.get_period_display()})'


class LeaderboardEntry(TimeStampedModel):
    """إدخال في لوحة المتصدرين."""

    leaderboard = models.ForeignKey(Leaderboard, on_delete=models.CASCADE,
                                    related_name='entries', verbose_name='اللوحة')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='leaderboard_entries', verbose_name='الطالب')
    points = models.PositiveIntegerField('النقاط', default=0)
    rank = models.PositiveIntegerField('الترتيب', default=0)

    class Meta:
        verbose_name = 'إدخال لوحة'
        verbose_name_plural = 'إدخالات اللوحة'
        db_table = 'wellness_leaderboard_entry'
        ordering = ['leaderboard', 'rank']
        constraints = [
            models.UniqueConstraint(fields=['leaderboard', 'student'], name='uniq_leaderboard_student'),
        ]

    def __str__(self):
        return f'{self.student}: #{self.rank} ({self.points} نقطة)'


class Challenge(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تحدي."""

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
    description = models.TextField('الوصف')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.DRAFT)
    challenge_type = models.CharField('نوع التحدي', max_length=20, choices=ChallengeType.choices)
    start_date = models.DateTimeField('تاريخ البداية')
    end_date = models.DateTimeField('تاريخ النهاية')
    points_reward = models.PositiveIntegerField('مكافأة النقاط', default=100)
    badge_reward = models.ForeignKey(Badge, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='challenges', verbose_name='شارة المكافأة')
    target_value = models.PositiveIntegerField('القيمة المستهدفة')
    conditions = models.JSONField('الشروط', default=dict)
    max_participants = models.PositiveIntegerField('الحد الأقصى للمشاركين', null=True, blank=True)

    class Meta:
        verbose_name = 'تحدي'
        verbose_name_plural = 'التحديات'
        db_table = 'wellness_challenge'
        ordering = ['-start_date']
        indexes = [models.Index(fields=['school', 'status', 'start_date'],
                                name='idx_challenge_status_start')]

    def __str__(self):
        return self.name


class ChallengeParticipation(TimeStampedModel):
    """مشاركة في تحدي."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        COMPLETED = 'completed', 'مكتمل'
        FAILED = 'failed', 'فشل'

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE,
                                  related_name='participations', verbose_name='التحدي')
    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='challenge_participations', verbose_name='الطالب')
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.ACTIVE)
    current_value = models.PositiveIntegerField('القيمة الحالية', default=0)
    joined_at = models.DateTimeField('تاريخ الانضمام', auto_now_add=True)
    completed_at = models.DateTimeField('تاريخ الإكمال', null=True, blank=True)

    class Meta:
        verbose_name = 'مشاركة تحدي'
        verbose_name_plural = 'مشاركات التحديات'
        db_table = 'wellness_challenge_participation'
        ordering = ['challenge', '-current_value']
        constraints = [
            models.UniqueConstraint(fields=['challenge', 'student'], name='uniq_challenge_student'),
        ]

    def __str__(self):
        return f'{self.student} in {self.challenge}'
