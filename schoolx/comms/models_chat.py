"""نماذج نظام الدردشة المباشرة."""
from django.db import models
from django.contrib.auth import get_user_model

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel

User = get_user_model()


class ChatRoom(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """غرفة دردشة — يمكن أن تكون بين شخصين أو مجموعة."""

    class RoomType(models.TextChoices):
        DIRECT = 'direct', 'مباشر'
        GROUP = 'group', 'مجموعة'
        CLASS = 'class', 'صف دراسي'
        ANNOUNCEMENT = 'announcement', 'إعلان'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        ARCHIVED = 'archived', 'مؤرشف'
        CLOSED = 'closed', 'مغلق'

    name = models.CharField('اسم الغرفة', max_length=200, blank=True)
    room_type = models.CharField('نوع الغرفة', max_length=20, choices=RoomType.choices,
                                   default=RoomType.DIRECT)
    status = models.CharField('الحالة', max_length=20, choices=Status.choices,
                              default=Status.ACTIVE)
    description = models.TextField('الوصف', blank=True)
    avatar = models.ImageField('الصورة', upload_to='chat_rooms/', null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                    related_name='created_chat_rooms', verbose_name='أنشأ بواسطة')

    class Meta:
        verbose_name = 'غرفة دردشة'
        verbose_name_plural = 'غرف الدردشة'
        db_table = 'comms_chat_room'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['school', 'room_type', 'status'],
                                name='idx_chat_room_type_status')]

    def __str__(self):
        return self.name or f'{self.get_room_type_display()} ({self.id})'


class ChatParticipant(TimeStampedModel):
    """مشارك في غرفة الدردشة."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'مدير'
        MODERATOR = 'moderator', 'مشرف'
        MEMBER = 'member', 'عضو'

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE,
                              related_name='participants', verbose_name='الغرفة')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='chat_participations', verbose_name='المستخدم')
    role = models.CharField('الدور', max_length=20, choices=Role.choices,
                            default=Role.MEMBER)
    last_read_at = models.DateTimeField('آخر قراءة', null=True, blank=True)
    is_muted = models.BooleanField('مكتوم', default=False)
    mute_until = models.DateTimeField('مكتوم حتى', null=True, blank=True)

    class Meta:
        verbose_name = 'مشارك دردشة'
        verbose_name_plural = 'مشاركو الدردشة'
        db_table = 'comms_chat_participant'
        ordering = ['room', 'role', 'user']
        constraints = [
            models.UniqueConstraint(fields=['room', 'user'], name='uniq_room_user'),
        ]

    def __str__(self):
        return f'{self.user} in {self.room}'


class ChatMessage(TimeStampedModel):
    """رسالة دردشة."""

    class MessageType(models.TextChoices):
        TEXT = 'text', 'نص'
        IMAGE = 'image', 'صورة'
        FILE = 'file', 'ملف'
        AUDIO = 'audio', 'صوت'
        VIDEO = 'video', 'فيديو'
        SYSTEM = 'system', 'نظام'

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE,
                              related_name='messages', verbose_name='الغرفة')
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                               related_name='sent_chat_messages', verbose_name='المرسل')
    message_type = models.CharField('نوع الرسالة', max_length=20, choices=MessageType.choices,
                                     default=MessageType.TEXT)
    content = models.TextField('المحتوى', blank=True)
    file = models.FileField('الملف', upload_to='chat_files/', null=True, blank=True)
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='replies', verbose_name='رد على')
    is_edited = models.BooleanField('معدلة', default=False)
    edited_at = models.DateTimeField('عُدلت في', null=True, blank=True)
    is_deleted = models.BooleanField('محذوفة', default=False)
    deleted_at = models.DateTimeField('حُذفت في', null=True, blank=True)
    reactions = models.JSONField('التفاعلات', default=dict, blank=True)

    class Meta:
        verbose_name = 'رسالة دردشة'
        verbose_name_plural = 'رسائل الدردشة'
        db_table = 'comms_chat_message'
        ordering = ['created_at']
        indexes = [models.Index(fields=['room', 'created_at'], name='idx_message_room_time')]

    def __str__(self):
        return f'{self.sender}: {self.content[:50]}'


class MessageRead(TimeStampedModel):
    """سجل قراءة الرسائل."""

    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE,
                                 related_name='read_receipts', verbose_name='الرسالة')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='read_messages', verbose_name='المستخدم')
    read_at = models.DateTimeField('وقت القراءة', auto_now_add=True)

    class Meta:
        verbose_name = 'قراءة رسالة'
        verbose_name_plural = 'قراءات الرسائل'
        db_table = 'comms_message_read'
        ordering = ['-read_at']
        constraints = [
            models.UniqueConstraint(fields=['message', 'user'], name='uniq_message_user_read'),
        ]

    def __str__(self):
        return f'{self.user} read {self.message}'


class TypingIndicator(TimeStampedModel):
    """مؤشر الكتابة — يُحذف تلقائياً بعد دقيقة."""

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE,
                              related_name='typing_indicators', verbose_name='الغرفة')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='typing_indicators', verbose_name='المستخدم')

    class Meta:
        verbose_name = 'مؤشر كتابة'
        verbose_name_plural = 'مؤشرات الكتابة'
        db_table = 'comms_typing_indicator'
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user} typing in {self.room}'
