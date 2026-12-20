"""الصحة المدرسية والسلوك — سجلات محدودة الوصول (health.* وbehavior.*).

الرسائل التي تصف حالة طبية أو سلوكية حساسة: قراءتها محجولة بمن يملك رمز
الوحدة نفسه، ولا يُشتق أي مستوى أو مجموع من جسم الطلب بل من القاعدة.
"""
from django.core.validators import MinValueValidator
from django.db import models

from schoolx.common.models import SchoolScopedModel, TimeStampedModel


class HealthRecord(SchoolScopedModel, TimeStampedModel):
    """الملف الصحي للطالب — ملف واحد لكل طالب لا أكثر."""

    student = models.OneToOneField('sx_students.Student', on_delete=models.CASCADE,
                                   related_name='health_record', verbose_name='الطالب')
    blood_type = models.CharField('فصيلة الدم', max_length=4, blank=True)
    allergies = models.CharField('الحساسية', max_length=255, blank=True)
    chronic_conditions = models.CharField('أمراض مزمنة', max_length=255, blank=True)
    emergency_contact = models.CharField('جهة اتصال طارئة', max_length=180, blank=True)
    emergency_phone = models.CharField('هاتف الطوارئ', max_length=11, blank=True)
    height_cm = models.DecimalField('الطول (سم)', max_digits=5, decimal_places=1,
                                    null=True, blank=True, validators=[MinValueValidator(30)])
    weight_kg = models.DecimalField('الوزن (كغ)', max_digits=5, decimal_places=1,
                                    null=True, blank=True, validators=[MinValueValidator(5)])
    vision = models.CharField('النظر', max_length=64, blank=True)
    hearing = models.CharField('السمع', max_length=64, blank=True)
    dental = models.CharField('الأسنان', max_length=64, blank=True)
    family_doctor = models.CharField('الطبيب المشرف', max_length=180, blank=True)
    doctor_phone = models.CharField('هاتف الطبيب', max_length=11, blank=True)
    insurance_provider = models.CharField('شركة التأمين', max_length=180, blank=True)
    insurance_policy = models.CharField('رقم الوثيقة', max_length=64, blank=True)
    last_checkup = models.DateField('آخر فحص', null=True, blank=True)

    class Meta:
        verbose_name = 'ملف صحي'
        verbose_name_plural = 'الملفات الصحية'
        db_table = 'wellness_health_record'
        ordering = ['student__full_name']
        indexes = [models.Index(fields=['school', 'last_checkup'], name='idx_health_school_checkup')]

    def __str__(self):
        return f'ملف صحي — {self.student}'

    @property
    def has_alerts(self):
        """تنبيه صحي عند وجود حساسية أو مرض مزمن — يُحسب ولا يُقبل من الطلب."""
        def present(value):
            return bool(value) and value.strip().lower() not in ('none', 'لا شيء')
        return present(self.allergies) or present(self.chronic_conditions)

    @property
    def bmi(self):
        if self.height_cm and self.weight_kg:
            return round(float(self.weight_kg) / (float(self.height_cm) / 100) ** 2, 1)
        return None


class HealthVisit(SchoolScopedModel, TimeStampedModel):
    """زيارة عيادة — التاريخ والمسؤول الصحي يُسندانه من القاعدة لا من الواجهة."""

    class Kind(models.TextChoices):
        ROUTINE = 'routine', 'فحص دوري'
        ILLNESS = 'illness', 'مرض'
        INJURY = 'injury', 'إصابة'
        MEDICATION = 'medication', 'علاج دوائي'
        FOLLOW_UP = 'follow_up', 'متابعة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='health_visits', verbose_name='الطالب')
    kind = models.CharField('نوع الزيارة', max_length=16, choices=Kind.choices,
                            default=Kind.ROUTINE)
    symptoms = models.CharField('الأعراض', max_length=255, blank=True)
    diagnosis = models.CharField('التشخيص', max_length=255, blank=True)
    treatment = models.CharField('العلاج', max_length=255, blank=True)
    visit_date = models.DateField('تاريخ الزيارة')
    follow_up_date = models.DateField('موعد المتابعة', null=True, blank=True)
    staff = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='health_visits',
                              verbose_name='المسؤول الصحي')
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'زيارة صحية'
        verbose_name_plural = 'الزيارات الصحية'
        db_table = 'wellness_health_visit'
        ordering = ['-visit_date', '-id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(follow_up_date__isnull=True)
                          | models.Q(follow_up_date__gte=models.F('visit_date')),
                name='ck_visit_followup_after_visit'),
        ]
        indexes = [models.Index(fields=['school', 'visit_date'], name='idx_visit_school_date')]

    def __str__(self):
        return f'{self.student} — {self.visit_date}'


class Vaccination(SchoolScopedModel, TimeStampedModel):
    """سجل تطعيم — الجرعة اللاحقة لا تسبق السابقة."""

    class Status(models.TextChoices):
        COMPLETE = 'complete', 'مكتمل'
        DUE = 'due', 'مستحقة'
        OVERDUE = 'overdue', 'متأخرة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='vaccinations', verbose_name='الطالب')
    vaccine = models.CharField('اللقاح', max_length=160)
    dose = models.CharField('الجرعة', max_length=64, blank=True)
    administered_date = models.DateField('تاريخ الإعطاء')
    next_dose = models.DateField('الجرعة القادمة', null=True, blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.COMPLETE)

    class Meta:
        verbose_name = 'تطعيم'
        verbose_name_plural = 'التطعيمات'
        db_table = 'wellness_vaccination'
        ordering = ['-administered_date']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(next_dose__isnull=True)
                          | models.Q(next_dose__gte=models.F('administered_date')),
                name='ck_vaccination_next_after_administered'),
        ]

    def __str__(self):
        return f'{self.student} — {self.vaccine}'


class MedicationOrder(SchoolScopedModel, TimeStampedModel):
    """وصفة دوائية نشطة — نهاية فارغة تعني علاجاً مستمراً."""

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='medications', verbose_name='الطالب')
    medication = models.CharField('الدواء', max_length=160)
    dosage = models.CharField('الجرعة', max_length=64)
    frequency = models.CharField('التكرار', max_length=64)
    start_date = models.DateField('من')
    end_date = models.DateField('إلى', null=True, blank=True)
    prescribed_by = models.CharField('واصف الدواء', max_length=180, blank=True)
    notes = models.CharField('ملاحظات', max_length=255, blank=True)

    class Meta:
        verbose_name = 'وصفة دوائية'
        verbose_name_plural = 'الوصفات الدوائية'
        db_table = 'wellness_medication_order'
        ordering = ['-start_date']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__isnull=True)
                          | models.Q(end_date__gte=models.F('start_date')),
                name='ck_medication_end_after_start'),
        ]

    def __str__(self):
        return f'{self.student} — {self.medication}'


class BehaviorIncident(SchoolScopedModel, TimeStampedModel):
    """حادث سلوكي — إشار النقاط تُطابق نوعه ولا تُقبل بخلافها."""

    class Type(models.TextChoices):
        POSITIVE = 'positive', 'إيجابي'
        NEGATIVE = 'negative', 'سلبي'

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد المعالجة'
        RESOLVED = 'resolved', 'معالَج'

    class Action(models.TextChoices):
        NONE = 'none', 'بلا إجراء'
        VERBAL_WARNING = 'verbal_warning', 'تنبيه شفهي'
        WRITTEN_WARNING = 'written_warning', 'إنذار كتابي'
        DETENTION = 'detention', 'احتجاز'
        REWARD = 'reward', 'مكافأة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='behavior_incidents', verbose_name='الطالب')
    type = models.CharField('النوع', max_length=8, choices=Type.choices)
    category = models.CharField('التصنيف', max_length=64)
    points = models.SmallIntegerField('النقاط')
    date = models.DateField('التاريخ')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    description = models.CharField('الوصف', max_length=255)
    action_taken = models.CharField('الإجراء', max_length=20, choices=Action.choices,
                                    default=Action.NONE)
    reported_by = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='reported_incidents',
                                    verbose_name='المبلِّغ')

    class Meta:
        verbose_name = 'حادث سلوكي'
        verbose_name_plural = 'الحوادث السلوكية'
        db_table = 'wellness_behavior_incident'
        ordering = ['-date', '-id']
        constraints = [
            models.CheckConstraint(condition=~models.Q(points=0), name='ck_incident_points_nonzero'),
            models.CheckConstraint(
                condition=(models.Q(type='positive', points__gt=0)
                           | models.Q(type='negative', points__lt=0)),
                name='ck_incident_points_sign_matches_type'),
        ]
        indexes = [models.Index(fields=['school', 'date'], name='idx_incident_school_date')]

    def __str__(self):
        return f'{self.student} — {self.category} ({self.points})'


def behavior_level(total_points):
    """عتبات المستويات نفسها التي تعرفها الواجهة — مصدرها الخادم الآن."""
    if total_points >= 50:
        return 'platinum', 'بلاتيني'
    if total_points >= 30:
        return 'gold', 'ذهبي'
    if total_points >= 15:
        return 'silver', 'فضي'
    if total_points >= 5:
        return 'bronze', 'برونزي'
    return 'beginner', 'مبتدئ'


class BehaviorProfile(SchoolScopedModel, TimeStampedModel):
    """لوحة سلوك الطالب — الشارات والاتجاه هنا، والمجموع يُجمَّع من الحوادث."""

    class Trend(models.TextChoices):
        IMPROVING = 'improving', 'متحسن'
        STABLE = 'stable', 'مستقر'
        DECLINING = 'declining', 'متراجع'

    student = models.OneToOneField('sx_students.Student', on_delete=models.CASCADE,
                                   related_name='behavior_profile', verbose_name='الطالب')
    badges = models.JSONField('الشارات', default=list, blank=True)
    trend = models.CharField('الاتجاه', max_length=16, choices=Trend.choices,
                             default=Trend.STABLE)

    class Meta:
        verbose_name = 'لوحة سلوك'
        verbose_name_plural = 'لوحات السلوك'
        db_table = 'wellness_behavior_profile'
        ordering = ['student__full_name']

    def __str__(self):
        return f'سلوك {self.student}'


class BehaviorCertificate(SchoolScopedModel, TimeStampedModel):
    """شهادة تقدير سلوكية — المُصدِر يُنسَب من الجلسة لا من الجسم المرسل."""

    class Type(models.TextChoices):
        EXCELLENT = 'excellent', 'تميز'
        HELPFUL = 'helpful', 'مساعدة'
        PARTICIPATION = 'participation', 'مشاركة'
        OTHER = 'other', 'أخرى'

    class Status(models.TextChoices):
        ISSUED = 'issued', 'منوحة'
        REVOKED = 'revoked', 'مسحوبة'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='behavior_certificates', verbose_name='الطالب')
    type = models.CharField('نوع الشهادة', max_length=16, choices=Type.choices,
                            default=Type.EXCELLENT)
    issue_date = models.DateField('تاريخ الإصدار')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.ISSUED)
    issued_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name='issued_certificates',
                                  verbose_name='أصدرتها')

    class Meta:
        verbose_name = 'شهادة سلوكية'
        verbose_name_plural = 'الشهادات السلوكية'
        db_table = 'wellness_behavior_certificate'
        ordering = ['-issue_date', '-id']

    def __str__(self):
        return f'{self.student} — {self.type} ({self.issue_date})'


class GuardianNotification(SchoolScopedModel, TimeStampedModel):
    """إشعار ولي الأمر بسلوك الطالب — تاريخ الإرسال يتولى الخادم ضبطه."""

    class Type(models.TextChoices):
        POSITIVE = 'positive', 'إيجابي'
        NEGATIVE = 'negative', 'سلبي'

    class Method(models.TextChoices):
        SMS = 'sms', 'رسالة نصية'
        EMAIL = 'email', 'بريد'
        APP = 'app', 'تطبيق'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='guardian_notifications', verbose_name='الطالب')
    guardian = models.ForeignKey('sx_students.Guardian', null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='notifications',
                                 verbose_name='الوليّ')
    type = models.CharField('النوع', max_length=8, choices=Type.choices)
    message = models.CharField('النص', max_length=500)
    method = models.CharField('الوسيلة', max_length=8, choices=Method.choices,
                              default=Method.SMS)
    sent_date = models.DateField('تاريخ الإرسال', null=True, blank=True)

    class Meta:
        verbose_name = 'إشعار ولي أمر'
        verbose_name_plural = 'إشعارات أولياء الأمور'
        db_table = 'wellness_guardian_notification'
        ordering = ['-id']
        indexes = [models.Index(fields=['school', 'sent_date'], name='idx_notif_school_sent')]

    def __str__(self):
        return f'{self.student} — {self.get_type_display()}'


class Achievement(SchoolScopedModel, TimeStampedModel):
    """إنجاز الطالب — النقاط موجبة دائماً."""

    class Category(models.TextChoices):
        ACADEMIC = 'academic', 'إنجاز أكاديمي'
        BEHAVIORAL = 'behavioral', 'سلوك ممتاز'
        LEADERSHIP = 'leadership', 'قيادة'
        HELPING = 'helping', 'مساعدة الآخرين'
        CREATIVITY = 'creativity', 'إبداع'
        SPORTS = 'sports', 'إنجاز رياضي'
        PARTICIPATION = 'participation', 'مشاركة فعالة'
        OTHER = 'other', 'أخرى'

    class RewardType(models.TextChoices):
        NONE = 'none', 'بدون مكافأة'
        CERTIFICATE = 'certificate', 'شهادة تقدير'
        BADGE = 'badge', 'شارة'
        PRIVILEGE = 'privilege', 'امتياز خاص'
        GIFT = 'gift', 'هدية'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='achievements', verbose_name='الطالب')
    category = models.CharField('التصنيف', max_length=16, choices=Category.choices)
    description = models.CharField('الوصف', max_length=255)
    date = models.DateField('التاريخ')
    points = models.PositiveSmallIntegerField('النقاط', default=10,
                                             validators=[MinValueValidator(1)])
    reward_type = models.CharField('نوع المكافأة', max_length=16, choices=RewardType.choices,
                                  default=RewardType.NONE)
    notes = models.TextField('ملاحظات', blank=True)
    recorded_by = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='recorded_achievements',
                                   verbose_name='المسجل')

    class Meta:
        verbose_name = 'إنجاز'
        verbose_name_plural = 'الإنجازات'
        db_table = 'wellness_achievement'
        ordering = ['-date', '-id']
        indexes = [models.Index(fields=['school', 'date'], name='idx_achievement_school_date')]

    def __str__(self):
        return f'{self.student} — {self.category} (+{self.points})'


class Reward(SchoolScopedModel, TimeStampedModel):
    """مكافأة يمكن استبدال النقاط بها."""

    class Type(models.TextChoices):
        CERTIFICATE = 'certificate', 'شهادة'
        BADGE = 'badge', 'شارة'
        PRIVILEGE = 'privilege', 'امتياز'
        GIFT = 'gift', 'هدية'
        TRIP = 'trip', 'رحلة'

    name = models.CharField('اسم المكافأة', max_length=120)
    description = models.CharField('الوصف', max_length=255, blank=True)
    points_required = models.PositiveSmallIntegerField('النقاط المطلوبة', default=50,
                                                     validators=[MinValueValidator(10)])
    reward_type = models.CharField('النوع', max_length=16, choices=Type.choices)
    image_url = models.URLField('رابط الصورة', blank=True)
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'مكافأة'
        verbose_name_plural = 'المكافآت'
        db_table = 'wellness_reward'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['school', 'name'],
                                    name='uniq_reward_name_per_school'),
        ]

    def __str__(self):
        return f'{self.name} ({self.points_required} نقطة)'


class RewardRedemption(SchoolScopedModel, TimeStampedModel):
    """استبدال مكافأة — النقاط تُخصم تلقائياً."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد المراجعة'
        APPROVED = 'approved', 'موافق عليه'
        REJECTED = 'rejected', 'مرفوض'
        COMPLETED = 'completed', 'مكتمل'

    student = models.ForeignKey('sx_students.Student', on_delete=models.PROTECT,
                                related_name='reward_redemptions', verbose_name='الطالب')
    reward = models.ForeignKey(Reward, on_delete=models.PROTECT,
                                related_name='redemptions', verbose_name='المكافأة')
    points_used = models.PositiveSmallIntegerField('النقاط المستخدمة')
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    approved_by = models.ForeignKey('sx_hr.StaffProfile', null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='approved_redemptions',
                                    verbose_name='وافق عليه')
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'استبدال مكافأة'
        verbose_name_plural = 'استبدالات المكافآت'
        db_table = 'wellness_reward_redemption'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'status'], name='idx_redemption_school_status')]

    def __str__(self):
        return f'{self.student} — {self.reward} ({self.status})'
