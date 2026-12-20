"""الإعلانات والمراسلات الداخلية والإشعارات والاجتماعات والفعاليات والاستبيانات والدردشة.

كل الجداول مدرسية النطاق: عمود school إلزامي عبر SchoolScopedModel،
والكتابة محجوبة برمز comms.manage على الخادم.
"""
from django.conf import settings
from django.db import models

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel


class Announcement(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """إعلان مدرسي — المسودة لا تظهر للقوائم المنشورة."""

    class Audience(models.TextChoices):
        ALL = 'all', 'الكل'
        STUDENTS = 'students', 'الطلاب'
        TEACHERS = 'teachers', 'المعلمون'
        GUARDIANS = 'guardians', 'أولياء الأمور'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        PUBLISHED = 'published', 'منشور'

    title = models.CharField('العنوان', max_length=160)
    body = models.TextField('النص')
    audience = models.CharField('الجمهور', max_length=16, choices=Audience.choices,
                                default=Audience.ALL)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.DRAFT)
    publish_on = models.DateField('تاريخ النشر', null=True, blank=True)
    expire_on = models.DateField('انتهاء الصلاحية', null=True, blank=True)

    class Meta:
        verbose_name = 'إعلان'
        verbose_name_plural = 'الإعلانات'
        db_table = 'comms_announcement'
        ordering = ['-publish_on', '-created_at']
        indexes = [models.Index(fields=['school', 'status'], name='idx_announce_school_status')]
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(expire_on__isnull=True) |
                           models.Q(expire_on__gte=models.F('publish_on'))),
                name='ck_announce_expire_after_publish'),
        ]

    def __str__(self):
        return self.title


class InternalMessage(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """رسالة داخلية بين منتسبي المدرسة — الإلغاء أرشفة لا حذف."""

    sender = models.ForeignKey('sx_accounts.User', on_delete=models.PROTECT,
                               related_name='sent_messages', verbose_name='المرسل')
    recipient = models.ForeignKey('sx_accounts.User', on_delete=models.PROTECT,
                                  related_name='received_messages', verbose_name='المستلم')
    subject = models.CharField('الموضوع', max_length=160)
    body = models.TextField('النص')
    read_at = models.DateTimeField('قُرئت في', null=True, blank=True)
    thread = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE,
                               related_name='replies', verbose_name='الخيط')

    class Meta:
        verbose_name = 'رسالة'
        verbose_name_plural = 'الرسائل'
        db_table = 'comms_internal_message'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'recipient', 'read_at'],
                                name='idx_msg_school_recipient')]
        constraints = [
            models.CheckConstraint(condition=~models.Q(sender=models.F('recipient')),
                                   name='ck_msg_not_self'),
        ]

    def __str__(self):
        return f'{self.sender} ← {self.recipient}: {self.subject}'


class Notification(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """إشعار لمستلم واحد — الفتح يُقرأ من read_at لا من المتصفح."""

    class Category(models.TextChoices):
        ACADEMIC = 'academic', 'أكاديمي'
        ATTENDANCE = 'attendance', 'حضور'
        FINANCE = 'finance', 'مالي'
        BEHAVIOR = 'behavior', 'سلوك'
        GENERAL = 'general', 'عام'

    recipient = models.ForeignKey('sx_accounts.User', on_delete=models.CASCADE,
                                  related_name='notifications', verbose_name='المستلم')
    title = models.CharField('العنوان', max_length=160)
    body = models.CharField('النص', max_length=500, blank=True)
    category = models.CharField('النوع', max_length=16, choices=Category.choices,
                                default=Category.GENERAL)
    read_at = models.DateTimeField('قُرئ في', null=True, blank=True)

    class Meta:
        verbose_name = 'إشعار'
        verbose_name_plural = 'الإشعارات'
        db_table = 'comms_notification'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'recipient', 'read_at'],
                                name='idx_notif_school_recipient')]

    def __str__(self):
        return f'{self.title} → {self.recipient}'


class Meeting(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """اجتماع مع حضور مسجلين — الوقتان بالتوقيت المحلي للعرض فقط."""

    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'مجدول'
        DONE = 'done', 'عُقد'
        CANCELED = 'canceled', 'ملغي'

    title = models.CharField('العنوان', max_length=160)
    starts_at = models.DateTimeField('البداية')
    ends_at = models.DateTimeField('النهاية')
    location = models.CharField('المكان', max_length=160, blank=True)
    agenda = models.TextField('جدول الأعمال', blank=True)
    minutes = models.TextField('المحضر', blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.SCHEDULED)
    attendees = models.ManyToManyField('sx_accounts.User', blank=True,
                                       related_name='attended_meetings',
                                       verbose_name='الحاضرون')

    class Meta:
        verbose_name = 'اجتماع'
        verbose_name_plural = 'الاجتماعات'
        db_table = 'comms_meeting'
        ordering = ['-starts_at']
        indexes = [models.Index(fields=['school', 'starts_at'], name='idx_meeting_school_start')]
        constraints = [
            models.CheckConstraint(condition=models.Q(ends_at__gt=models.F('starts_at')),
                                   name='ck_meeting_end_after_start'),
        ]

    def __str__(self):
        return self.title


class SchoolEvent(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """فعالية مدرسية — مستقلة عن الاجتماعات الداخلية."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        PUBLISHED = 'published', 'منشورة'
        DONE = 'done', 'انتهت'
        CANCELED = 'canceled', 'ملغية'

    title = models.CharField('العنوان', max_length=160)
    description = models.TextField('الوصف', blank=True)
    date = models.DateField('التاريخ')
    location = models.CharField('المكان', max_length=160, blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.DRAFT)

    class Meta:
        verbose_name = 'فعالية'
        verbose_name_plural = 'الفعاليات'
        db_table = 'comms_school_event'
        ordering = ['-date']
        indexes = [models.Index(fields=['school', 'date', 'status'],
                                name='idx_event_school_date_status')]

    def __str__(self):
        return self.title


class Survey(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """استبيان بأسئلة مرتبة — الإجابات لا تُحذف بل تُقفل بإغلاق الاستبيان."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'مسودة'
        ACTIVE = 'active', 'مفتوح'
        CLOSED = 'closed', 'مغلق'

    title = models.CharField('العنوان', max_length=160)
    description = models.TextField('الوصف', blank=True)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.DRAFT)
    due_on = models.DateField('آخر مهلة', null=True, blank=True)

    class Meta:
        verbose_name = 'استبيان'
        verbose_name_plural = 'الاستبيانات'
        db_table = 'comms_survey'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class SurveyQuestion(SchoolScopedModel, TimeStampedModel):
    """سؤال ضمن استبيان — ترتيب فريد داخل استبيانه."""

    class Kind(models.TextChoices):
        TEXT = 'text', 'نص حر'
        SINGLE = 'single', 'اختيار واحد'
        RATING = 'rating', 'تقييم'

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name='questions',
                               verbose_name='الاستبيان')
    prompt = models.CharField('النص', max_length=255)
    kind = models.CharField('النوع', max_length=8, choices=Kind.choices,
                            default=Kind.TEXT)
    choices = models.JSONField('الخيارات', default=list, blank=True)
    order = models.PositiveSmallIntegerField('الترتيب', default=1)

    class Meta:
        verbose_name = 'سؤال'
        verbose_name_plural = 'الأسئلة'
        db_table = 'comms_survey_question'
        ordering = ['survey', 'order']
        constraints = [
            models.UniqueConstraint(fields=['survey', 'order'], name='uniq_question_order'),
        ]

    def __str__(self):
        return self.prompt


class SurveyResponse(SchoolScopedModel, TimeStampedModel):
    """رد مشارك واحد على استبيان — المشارك قد يكون مستخدمًا أو وليًّا مسجل الدخول."""

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name='responses',
                               verbose_name='الاستبيان')
    respondent = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='survey_responses',
                                   verbose_name='المشارك')
    answered_at = models.DateTimeField('وقت الإجابة', auto_now_add=True)

    class Meta:
        verbose_name = 'رد'
        verbose_name_plural = 'الردود'
        db_table = 'comms_survey_response'
        ordering = ['-answered_at']
        constraints = [
            models.UniqueConstraint(fields=['survey', 'respondent'],
                                    name='uniq_response_per_participant'),
        ]

    def __str__(self):
        return f'رد {self.respondent} على {self.survey}'


class SurveyAnswer(TimeStampedModel):
    """جواب سؤال ضمن رد — القيمة نص موحّد مهما كان نوع السؤال."""

    response = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE,
                                 related_name='answers', verbose_name='الرد')
    question = models.ForeignKey(SurveyQuestion, on_delete=models.PROTECT,
                                 related_name='answers', verbose_name='السؤال')
    value = models.CharField('الجواب', max_length=500, blank=True)

    class Meta:
        verbose_name = 'جواب'
        verbose_name_plural = 'الجوابات'
        db_table = 'comms_survey_answer'
        ordering = ['question__order']
        constraints = [
            models.UniqueConstraint(fields=['response', 'question'],
                                    name='uniq_survey_answer_per_response'),
        ]

    def __str__(self):
        return f'{self.question}: {self.value}'


class NotificationTemplate(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """قالب إشعار قابل لإعادة الاستخدام — يدعم المتغيرات ديناميكية."""

    class Channel(models.TextChoices):
        WEB = 'web', 'الويب'
        EMAIL = 'email', 'البريد الإلكتروني'
        SMS = 'sms', 'الرسائل النصية'
        PUSH = 'push', 'الإشعارات المباشرة'

    name = models.CharField('اسم القالب', max_length=100, unique=True)
    title_template = models.CharField('قالب العنوان', max_length=160)
    body_template = models.TextField('قالب النص')
    channels = models.JSONField('القنوات', default=list)
    variables = models.JSONField('المتغيرات المتاحة', default=list,
                                 help_text='قائمة بأسماء المتغيرات المتاحة في القالب')

    class Meta:
        verbose_name = 'قالب إشعار'
        verbose_name_plural = 'قوالب الإشعارات'
        db_table = 'comms_notification_template'
        ordering = ['name']

    def __str__(self):
        return self.name


class NotificationRule(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """قاعدة إشعار آلية — تُشغّل عند حدث معين."""

    class TriggerType(models.TextChoices):
        ATTENDANCE_ABSENT = 'attendance_absent', 'غياب طالب'
        ATTENDANCE_LATE = 'attendance_late', 'تأخر طالب'
        GRADE_LOW = 'grade_low', 'درجة منخفضة'
        GRADE_HIGH = 'grade_high', 'درجة عالية'
        BEHAVIOR_ISSUE = 'behavior_issue', 'مشكلة سلوكية'
        BEHAVIOR_ACHIEVEMENT = 'behavior_achievement', 'إنجاز سلوكي'
        PAYMENT_DUE = 'payment_due', 'موعد دفع'
        PAYMENT_OVERDUE = 'payment_overdue', 'تأخير دفع'
        ANNOUNCEMENT_PUBLISHED = 'announcement_published', 'نشر إعلان'

    class Priority(models.TextChoices):
        LOW = 'low', 'منخفض'
        NORMAL = 'normal', 'عادي'
        HIGH = 'high', 'عالي'
        URGENT = 'urgent', 'عاجل'

    name = models.CharField('اسم القاعدة', max_length=100)
    trigger_type = models.CharField('نوع المشغل', max_length=32, choices=TriggerType.choices)
    template = models.ForeignKey(NotificationTemplate, on_delete=models.PROTECT,
                                 related_name='rules', verbose_name='القالب')
    priority = models.CharField('الأولوية', max_length=16, choices=Priority.choices,
                                default=Priority.NORMAL)
    conditions = models.JSONField('الشروط', default=dict,
                                  help_text='شروط إضافية لتفعيل القاعدة')
    recipients = models.JSONField('المستلمين', default=dict,
                                   help_text='قواعد تحديد المستلمين')
    is_active = models.BooleanField('نشط', default=True)

    class Meta:
        verbose_name = 'قاعدة إشعار'
        verbose_name_plural = 'قواعد الإشعارات'
        db_table = 'comms_notification_rule'
        ordering = ['-priority', 'name']
        indexes = [models.Index(fields=['school', 'trigger_type', 'is_active'],
                                name='idx_rule_trigger_active')]

    def __str__(self):
        return self.name


class ScheduledNotification(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """إشعار مجدول مسبقاً — يُرسل في وقت محدد."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد الانتظار'
        SENT = 'sent', 'أُرسل'
        FAILED = 'failed', 'فشل'
        CANCELED = 'canceled', 'ملغي'

    template = models.ForeignKey(NotificationTemplate, on_delete=models.PROTECT,
                                 related_name='scheduled', verbose_name='القالب')
    scheduled_for = models.DateTimeField('موعد الإرسال')
    variables = models.JSONField('المتغيرات', default=dict)
    recipients = models.JSONField('المستلمين', default=list)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    sent_at = models.DateTimeField('أُرسل في', null=True, blank=True)
    error_message = models.TextField('رسالة الخطأ', blank=True)
    retry_count = models.PositiveSmallIntegerField('عدد المحاولات', default=0)

    class Meta:
        verbose_name = 'إشعار مجدول'
        verbose_name_plural = 'الإشعارات المجدولة'
        db_table = 'comms_scheduled_notification'
        ordering = ['scheduled_for']
        indexes = [models.Index(fields=['school', 'scheduled_for', 'status'],
                                name='idx_scheduled_date_status')]

    def __str__(self):
        return f'{self.template} - {self.scheduled_for}'


class NotificationDelivery(SchoolScopedModel, TimeStampedModel):
    """سجل توصيل الإشعار عبر القنوات المختلفة."""

    class Channel(models.TextChoices):
        WEB = 'web', 'الويب'
        EMAIL = 'email', 'البريد الإلكتروني'
        SMS = 'sms', 'الرسائل النصية'
        PUSH = 'push', 'الإشعارات المباشرة'

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد الانتظار'
        SENT = 'sent', 'أُرسل'
        DELIVERED = 'delivered', 'وصل'
        FAILED = 'failed', 'فشل'
        OPENED = 'opened', 'فُتح'

    notification = models.ForeignKey(Notification, on_delete=models.CASCADE,
                                     related_name='deliveries', verbose_name='الإشعار')
    channel = models.CharField('القناة', max_length=16, choices=Channel.choices)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.PENDING)
    delivered_at = models.DateTimeField('وصل في', null=True, blank=True)
    opened_at = models.DateTimeField('فُتح في', null=True, blank=True)
    error_message = models.TextField('رسالة الخطأ', blank=True)
    metadata = models.JSONField('بيانات إضافية', default=dict, blank=True)

    class Meta:
        verbose_name = 'سجل توصيل'
        verbose_name_plural = 'سجلات التوصيل'
        db_table = 'comms_notification_delivery'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['notification', 'channel', 'status'],
                                name='idx_delivery_chan_status')]

    def __str__(self):
        return f'{self.notification} - {self.channel} - {self.status}'
