"""
IRAQ GYM - Enhanced Chat System Models
Models for file sharing, voice messages, typing indicators, and message reactions
"""
from django.db import models
from django.contrib.auth import get_user_model
import os

User = get_user_model()


class ChatAttachment(models.Model):
    """مرفقات الدردشة (صور، ملفات، إلخ)"""
    ATTACHMENT_TYPES = [
        ('image', 'صورة'),
        ('video', 'فيديو'),
        ('document', 'ملف'),
        ('audio', 'صوت'),
    ]
    
    chat_message = models.ForeignKey('ChatMessage', on_delete=models.CASCADE, related_name='attachments', verbose_name='الرسالة')
    file = models.FileField(upload_to='chat_attachments/%Y/%m/', verbose_name='الملف')
    file_type = models.CharField(max_length=20, choices=ATTACHMENT_TYPES, verbose_name='نوع الملف')
    file_name = models.CharField(max_length=255, verbose_name='اسم الملف')
    file_size = models.PositiveIntegerField(verbose_name='حجم الملف (بايت)')
    thumbnail = models.ImageField(upload_to='chat_thumbnails/%Y/%m/', blank=True, null=True, verbose_name='الصورة المصغرة')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الرفع')
    
    class Meta:
        verbose_name = 'مرفق دردشة'
        verbose_name_plural = 'مرفقات الدردشة'
    
    def __str__(self):
        return f'{self.file_name}'
    
    def delete(self, *args, **kwargs):
        """حذف الملف عند حذف النموذج"""
        if self.file:
            if os.path.isfile(self.file.path):
                os.remove(self.file.path)
        if self.thumbnail:
            if os.path.isfile(self.thumbnail.path):
                os.remove(self.thumbnail.path)
        super().delete(*args, **kwargs)


class VoiceMessage(models.Model):
    """الرسائل الصوتية"""
    chat_message = models.OneToOneField('ChatMessage', on_delete=models.CASCADE, related_name='voice', verbose_name='الرسالة')
    audio_file = models.FileField(upload_to='voice_messages/%Y/%m/', verbose_name='ملف الصوت')
    duration = models.PositiveIntegerField(verbose_name='المدة (ثانية)')
    is_played = models.BooleanField(default=False, verbose_name='تم الاستماع')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'رسالة صوتية'
        verbose_name_plural = 'الرسائل الصوتية'
    
    def __str__(self):
        return f'رسالة صوتية - {self.duration} ثانية'
    
    def delete(self, *args, **kwargs):
        """حذف ملف الصوت عند حذف النموذج"""
        if self.audio_file:
            if os.path.isfile(self.audio_file.path):
                os.remove(self.audio_file.path)
        super().delete(*args, **kwargs)


class TypingIndicator(models.Model):
    """مؤشرات الكتابة"""
    room = models.ForeignKey('ChatRoom', on_delete=models.CASCADE, related_name='typing_indicators', verbose_name='الغرفة')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    is_typing = models.BooleanField(default=False, verbose_name='يكتب')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='آخر تحديث')
    
    class Meta:
        verbose_name = 'مؤشر كتابة'
        verbose_name_plural = 'مؤشرات الكتابة'
        unique_together = ['room', 'user']
    
    def __str__(self):
        return f'{self.user.username} - {self.is_typing}'
    
    @classmethod
    def set_typing(cls, room, user, is_typing=True):
        """تعيين حالة الكتابة"""
        indicator, created = cls.objects.get_or_create(
            room=room,
            user=user,
            defaults={'is_typing': is_typing}
        )
        if not created:
            indicator.is_typing = is_typing
            indicator.save()
        return indicator
    
    @classmethod
    def get_typing_users(cls, room, exclude_user=None):
        """الحصول على المستخدمين الذين يكتبون"""
        queryset = cls.objects.filter(room=room, is_typing=True)
        if exclude_user:
            queryset = queryset.exclude(user=exclude_user)
        return [indicator.user for indicator in queryset]


class MessageReaction(models.Model):
    """تفاعلات الرسائل (React)"""
    REACTION_TYPES = [
        ('like', '👍'),
        ('love', '❤️'),
        ('laugh', '😂'),
        ('fire', '🔥'),
        ('clap', '👏'),
    ]
    
    chat_message = models.ForeignKey('ChatMessage', on_delete=models.CASCADE, related_name='reactions', verbose_name='الرسالة')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    reaction_type = models.CharField(max_length=20, choices=REACTION_TYPES, verbose_name='نوع التفاعل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    
    class Meta:
        verbose_name = 'تفاعل رسالة'
        verbose_name_plural = 'تفاعلات الرسائل'
        unique_together = ['chat_message', 'user', 'reaction_type']
    
    def __str__(self):
        return f'{self.user.username} {self.get_reaction_type_display()}'


class MessageReadReceipt(models.Model):
    """إيصالات قراءة الرسائل"""
    chat_message = models.ForeignKey('ChatMessage', on_delete=models.CASCADE, related_name='read_receipts', verbose_name='الرسالة')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='المستخدم')
    read_at = models.DateTimeField(auto_now_add=True, verbose_name='وقت القراءة')
    
    class Meta:
        verbose_name = 'إيصال قراءة'
        verbose_name_plural = 'إيصالات القراءة'
        unique_together = ['chat_message', 'user']
    
    def __str__(self):
        return f'{self.user.username} قرأ في {self.read_at}'
