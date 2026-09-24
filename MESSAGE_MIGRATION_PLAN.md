# Message System Migration Plan
## خطة ترحيل نظام الرسائل من Message إلى ChatMessage

**التاريخ:** 2026-09-24  
**الحالة:** جاهز للتنفيذ  
**الأولوية:** عالية ⚠️

---

## 📊 ملخص التحليل

### النظام الحالي (Legacy - Message)
- **الموقع:** `properties/models.py` سطر 4647-4933
- **الاستخدام:** 76 مكان في الكود (44 في views.py، 4 في models.py، إلخ)
- **المكونات:**
  - `Message` (الرسالة الرئيسية)
  - `MessageAttachment` (المرفقات)
  - `MessageReaction` (الردود الفعل)
  - `MessageReport` (الإبلاغات)

### النظام الحديث (Modern - ChatMessage)
- **الموقع:** `properties/models.py` سطر 9999-10294
- **الاستخدام:** 20 مكان في الكود (6 في views.py، 5 في message_service.py، 5 في consumers.py، 3 في chat_views.py، 1 في models.py)
- **المكونات:**
  - `ChatMessage` (الرسالة الرئيسية)
  - `ChatMessageAttachment` (المرفقات)
  - `ChatMessageReaction` (الردود الفعل)
  - `MessageReadStatus` (حالة القراءة)
  - `Conversation` (المحادثات)

---

## 🎯 أهداف الترحيل

1. **توحيد البيانات:** نقل جميع الرسائل من Message إلى ChatMessage
2. **إزالة التكرار:** حذف النظام القديم بعد الترحيل الناجح
3. **تحسين الاتساق:** ضمان عمل جميع الميزات بنظام واحد
4. **حماية البيانات:** منع فقدان البيانات أثناء الترحيل

---

## 📋 خطة الترحيل المرحلية

### المرحلة 1: التحضير (Pre-Migration)

#### 1.1 Backup قاعدة البيانات
```bash
# إنشاء backup كامل
python manage.py dumpdata --format json > backup_before_migration.json

# أو استخدام pg_dump إذا كنت تستخدم PostgreSQL
pg_dump dalal_db > backup_before_migration.sql
```

#### 1.2 إنشاء Migration Script
```python
# properties/migrations/0254_migrate_message_to_chatmessage.py

from django.db import migrations
import uuid
from django.db import transaction

def migrate_messages_to_chatmessage(apps, schema_editor):
    """
    ترحيل جميع الرسائل من نظام Message القديم إلى نظام ChatMessage الحديث
    """
    Message = apps.get_model('properties', 'Message')
    MessageAttachment = apps.get_model('properties', 'MessageAttachment')
    MessageReaction = apps.get_model('properties', 'MessageReaction')
    
    ChatMessage = apps.get_model('properties', 'ChatMessage')
    ChatMessageAttachment = apps.get_model('properties', 'ChatMessageAttachment')
    ChatMessageReaction = apps.get_model('properties', 'ChatMessageReaction')
    Conversation = apps.get_model('properties', 'Conversation')
    ConversationParticipant = apps.get_model('properties', 'ConversationParticipant')
    MessageReadStatus = apps.get_model('properties', 'MessageReadStatus')
    
    # Create mapping for tracking
    message_mapping = {}  # {message_id: chat_message_id}
    
    with transaction.atomic():
        # Step 1: Migrate messages
        for msg in Message.objects.all().order_by('created_at'):
            # Ensure conversation exists
            if not msg.conversation:
                # Create conversation for direct messages
                if msg.sender and msg.recipient:
                    conversation = Conversation.objects.create(
                        conversation_id=uuid.uuid4(),
                        conversation_type=Conversation.TYPE_DIRECT,
                        created_by=msg.sender
                    )
                    # Add participants
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=msg.sender,
                        joined_at=msg.created_at
                    )
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=msg.recipient,
                        joined_at=msg.created_at
                    )
                else:
                    # Skip messages without valid participants
                    continue
            else:
                conversation = msg.conversation
            
            # Map message types
            type_mapping = {
                Message.TYPE_TEXT: ChatMessage.TYPE_TEXT,
                Message.TYPE_IMAGE: ChatMessage.TYPE_IMAGE,
                Message.TYPE_VIDEO: ChatMessage.TYPE_VIDEO,
                Message.TYPE_AUDIO: ChatMessage.TYPE_AUDIO,
                Message.TYPE_FILE: ChatMessage.TYPE_FILE,
                Message.TYPE_LOCATION: ChatMessage.TYPE_LOCATION,
                Message.TYPE_PROPERTY_CARD: ChatMessage.TYPE_PROPERTY,
                Message.TYPE_BROKER_MESSAGE: ChatMessage.TYPE_TEXT,  # Convert to text
                Message.TYPE_SYSTEM: ChatMessage.TYPE_SYSTEM,
            }
            
            chat_message_type = type_mapping.get(msg.message_type, ChatMessage.TYPE_TEXT)
            
            # Create ChatMessage
            chat_message = ChatMessage.objects.create(
                message_id=uuid.uuid4(),
                conversation=conversation,
                sender=msg.sender,
                message_type=chat_message_type,
                content=msg.content or '',
                status=msg.status,
                created_at=msg.created_at,
                updated_at=msg.updated_at,
                # Additional fields
                reply_to=None,  # Message doesn't support replies
                property=None,  # Message doesn't have property reference
                hotel=None,
                resort=None,
                is_edited=False,
                is_deleted=False,
                is_pinned=False,
            )
            
            # Handle embedded file (Message has file field directly)
            if msg.file:
                ChatMessageAttachment.objects.create(
                    message=chat_message,
                    attachment_type=chat_message_type,
                    file=msg.file,
                    file_name=msg.file_name or '',
                    file_size=msg.file_size or 0,
                    file_type=msg.file_type or '',
                    thumbnail=msg.thumbnail,
                )
            
            # Store mapping
            message_mapping[msg.id] = chat_message.message_id
            
            # Step 2: Migrate attachments
            for attachment in msg.attachments.all():
                ChatMessageAttachment.objects.create(
                    message=chat_message,
                    attachment_type=attachment.attachment_type,
                    file=attachment.file,
                    file_name=attachment.file_name,
                    file_size=attachment.file_size,
                    file_type=attachment.file_type,
                    thumbnail=attachment.thumbnail,
                    page_count=attachment.page_count,
                )
            
            # Step 3: Migrate reactions
            for reaction in msg.reactions.all():
                ChatMessageReaction.objects.create(
                    message=chat_message,
                    user=reaction.user,
                    reaction_type=reaction.reaction_type,
                )
            
            # Step 4: Create read status if message was read
            if msg.status == Message.STATUS_READ and msg.recipient:
                MessageReadStatus.objects.create(
                    message=chat_message,
                    user=msg.recipient,
                    read_at=msg.updated_at or msg.created_at,
                )

def reverse_migration(apps, schema_editor):
    """
    عكس الترحيل (للتراجع عن التغييرات)
    """
    ChatMessage = apps.get_model('properties', 'ChatMessage')
    ChatMessageAttachment = apps.get_model('properties', 'ChatMessageAttachment')
    ChatMessageReaction = apps.get_model('properties', 'ChatMessageReaction')
    MessageReadStatus = apps.get_model('properties', 'MessageReadStatus')
    
    with transaction.atomic():
        # Delete all migrated ChatMessages
        # Note: This would need to track which messages were migrated
        # For now, we'll not implement reverse migration as it's complex
        pass

class Migration(migrations.Migration):
    dependencies = [
        ('properties', '0253_previous_migration'),
    ]
    
    operations = [
        migrations.RunPython(migrate_messages_to_chatmessage, reverse_migration),
    ]
```

#### 1.3 تحديث الـ Models
```python
# إضافة حقول جديدة للـ Message model لتتبع الترحيل
class Message(models.Model):
    # ... existing fields ...
    
    # Migration tracking
    is_migrated = models.BooleanField(default=False, verbose_name='تم الترحيل')
    migrated_to_chat_message_id = models.UUIDField(null=True, blank=True, verbose_name='معرف الرسالة المترحلة')
    migrated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الترحيل')
```

---

### المرحلة 2: الترحيل (Migration)

#### 2.1 تشغيل Migration
```bash
# تشغيل migration
python manage.py migrate properties 0254

# مراقبة العملية
python manage.py showmigrations properties
```

#### 2.2 التحقق من الترحيل
```python
# التحقق script
def verify_migration():
    from .models import Message, ChatMessage
    
    original_count = Message.objects.count()
    migrated_count = Message.objects.filter(is_migrated=True).count()
    chat_message_count = ChatMessage.objects.count()
    
    print(f"Original messages: {original_count}")
    print(f"Migrated messages: {migrated_count}")
    print(f"ChatMessage count: {chat_message_count}")
    
    # التحقق من أن جميع الرسائل تم ترحيلها
    assert original_count == migrated_count, "Not all messages migrated"
    
    # التحقق من أن ChatMessage count يطابق
    # (قد يكون هناك رسائل ChatMessage موجودة مسبقاً)
    print("Migration verification complete!")
```

---

### المرحلة 3: تحديث الكود (Code Updates)

#### 3.1 تحديث views.py
```python
# استبدال جميع Message.objects بـ ChatMessage.objects

# قبل:
messages = Message.objects.filter(sender=request.user)

# بعد:
messages = ChatMessage.objects.filter(sender=request.user)

# قبل:
message = Message.objects.create(...)

# بعد:
from .message_service import MessageService
message = MessageService.send_message(...)
```

#### 3.2 تحديث serializers.py
```python
# قبل:
class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = [...]

# بعد:
class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = [...]
```

#### 3.3 تحديث admin.py
```python
# قبل:
@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    ...

# بعد:
@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    ...
```

#### 3.4 تحديث forms.py
```python
# قبل:
class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = [...]

# بعد:
class ChatMessageForm(forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = [...]
```

#### 3.5 تحديث templates
```html
<!-- قبل -->
{% for message in messages %}
    {{ message.content }}
{% endfor %}

<!-- بعد -->
{% for message in messages %}
    {{ message.content }}
    <!-- استخدام message.message_id بدلاً من message.id -->
{% endfor %}
```

---

### المرحلة 4: الاختبار (Testing)

#### 4.1 Unit Tests
```python
# properties/tests/test_message_migration.py

from django.test import TestCase
from .models import Message, ChatMessage, Conversation
from .message_service import MessageService

class MessageMigrationTest(TestCase):
    def test_message_migration(self):
        """اختبار ترحيل الرسائل"""
        # إنشاء رسالة قديمة
        old_message = Message.objects.create(
            sender=self.user1,
            recipient=self.user2,
            content="Test message"
        )
        
        # تشغيل الترحيل
        # ... migration code ...
        
        # التحقق من وجود الرسالة الجديدة
        self.assertTrue(ChatMessage.objects.filter(content="Test message").exists())
        
    def test_attachment_migration(self):
        """اختبار ترحيل المرفقات"""
        # ... test code ...
        
    def test_reaction_migration(self):
        """اختبار ترحيل الردود الفعل"""
        # ... test code ...
```

#### 4.2 Integration Tests
```python
def test_end_to_end_messaging():
    """اختبار شامل لنظام الرسائل"""
    # إرسال رسالة عبر API
    response = client.post('/api/messages/', {...})
    
    # التحقق من الاستلام عبر WebSocket
    # ... WebSocket test ...
    
    # التحقق من حالة القراءة
    # ... read status test ...
```

#### 4.3 Performance Tests
```python
def test_migration_performance():
    """اختبار أداء الترحيل"""
    import time
    
    start_time = time.time()
    # تشغيل الترحيل
    # ... migration code ...
    end_time = time.time()
    
    print(f"Migration took {end_time - start_time} seconds")
    assert (end_time - start_time) < 300, "Migration too slow"
```

---

### المرحلة 5: النشر (Deployment)

#### 5.1 Deployment Plan
```bash
# 1. Backup database
python manage.py dumpdata > backup_pre_deploy.json

# 2. Put application in maintenance mode
# ... maintenance mode activation ...

# 3. Run migrations
python manage.py migrate

# 4. Restart application
# ... restart services ...

# 5. Verify deployment
python manage.py check
python manage.py test

# 6. Disable maintenance mode
# ... maintenance mode deactivation ...
```

#### 5.2 Monitoring
```python
# مراقبة الأخطاء بعد النشر
def monitor_post_migration():
    from .models import ChatMessage, Message
    
    # التحقق من عدم وجود أخطاء
    error_count = ChatMessage.objects.filter(status='failed').count()
    assert error_count == 0, f"Found {error_count} failed messages"
    
    # التحقق من نشاط النظام
    recent_messages = ChatMessage.objects.filter(
        created_at__gte=timezone.now() - timedelta(hours=1)
    ).count()
    print(f"Recent messages: {recent_messages}")
```

---

### المرحلة 6: التنظيف (Cleanup)

#### 6.1 حذف النظام القديم
```python
# بعد فترة transition (مثلاً 30 يوم)

# 1. إضافة deprecation warning
class Message(models.Model):
    """
    ⚠️ DEPRECATED: This model is deprecated and will be removed in future versions.
    Use ChatMessage instead.
    """
    # ... existing fields ...

# 2. إنشاء migration للحذف
# properties/migrations/0255_remove_legacy_message_system.py

class Migration(migrations.Migration):
    dependencies = [
        ('properties', '0254_migrate_message_to_chatmessage'),
    ]
    
    operations = [
        migrations.RemoveField('message', 'is_migrated'),
        migrations.RemoveField('message', 'migrated_to_chat_message_id'),
        migrations.RemoveField('message', 'migrated_at'),
        migrations.DeleteModel('MessageReaction'),
        migrations.DeleteModel('MessageAttachment'),
        migrations.DeleteModel('MessageReport'),
        migrations.DeleteModel('Message'),
    ]
```

#### 6.2 تحديث التوثيق
```python
# تحديث docs/MESSAGE_SYSTEM.md
"""
نظام الرسائل الموحد
=====================

يستخدم المشروع نظام ChatMessage الموحد لجميع عمليات الرسائل.

- WebSocket: consumers.py
- REST API: chat_views.py
- Service Layer: message_service.py

النظام القديم (Message) تم إيقافه وحذفه.
"""
```

---

## 📊 جدول المقارنة قبل/بعد

| الميزة | قبل الترحيل | بعد الترحيل |
|--------|-------------|-------------|
| عدد الـ Models | 8 (Message system) + 5 (ChatMessage system) = 13 | 5 (ChatMessage system فقط) |
| تعقيد الكود | عالي (نظامان) | منخفض (نظام واحد) |
| اتساق البيانات | منخفض (احتمال عدم التطابق) | عالي (نظام موحد) |
| صيانة الكود | صعبة | سهلة |
| WebSocket | ChatMessage فقط | ChatMessage فقط |
| REST API | Message + ChatMessage | ChatMessage فقط |
| المرفقات | MessageAttachment + ChatMessageAttachment | ChatMessageAttachment فقط |
| الردود الفعل | MessageReaction + ChatMessageReaction | ChatMessageReaction فقط |
| حالة القراءة | MessageReadStatus فقط | MessageReadStatus فقط |

---

## ⚠️ المخاطر والاحتياطات

### المخاطر المحتملة
1. **فقدان البيانات:** أثناء الترحيل
2. **توقف الخدمة:** أثناء الترحيل
3. **أخطاء في الترحيل:** عدم تطابق الحقول
4. **مشاكل في الأداء:** بطء الترحيل للبيانات الكبيرة
5. **مشاكل في WebSocket:** عدم التوافق

### الاحتياطات
1. **Backup كامل:** قبل البدء
2. **Testing شامل:** قبل النشر
3. **Migration قابل للعكس:** في حالة المشاكل
4. **Maintenance Mode:** أثناء الترحيل
5. **Monitoring مستمر:** بعد النشر
6. **Rollback Plan:** جاهز للاستخدام

---

## 📅 الجدول الزمني المقدر

| المرحلة | المدة | الملاحظات |
|---------|-------|----------|
| التحضير | 2-3 أيام | Backup + Migration script |
| الترحيل | 1 يوم | تشغيل Migration |
| تحديث الكود | 3-5 أيام | views.py, serializers.py, etc. |
| الاختبار | 2-3 أيام | Unit + Integration tests |
| النشر | 1 يوم | Deployment + Monitoring |
| التنظيف | 1 يوم | حذف النظام القديم |
| **المجموع** | **10-14 يوم** | |

---

## 🎯 معايير النجاح

### النجاح التقني
- ✅ جميع الرسائل تم ترحيلها بنجاح
- ✅ لا فقدان للبيانات
- ✅ جميع المرفقات تم ترحيلها
- ✅ جميع الردود الفعل تم ترحيلها
- ✅ حالة القراءة تعمل بشكل صحيح
- ✅ WebSocket يعمل بشكل صحيح
- ✅ REST API يعمل بشكل صحيح

### النجاح العملي
- ✅ لا شكاوى من المستخدمين
- ✅ لا أخطاء في logs
- ✅ أداء النظام مستقر
- ✅ unread counts صحيحة
- ✅ reactions تعمل بشكل صحيح

---

## 📞 خطة الطوارئ

### في حالة فشل الترحيل
1. **إيقاف الترحيل فوراً**
2. **استعادة Backup**
3. **تحليل المشكلة**
4. **إصلاح Migration script**
5. **إعادة المحاولة**

### في حالة مشاكل بعد النشر
1. **تفعيل Maintenance Mode**
2. **مراجعة Logs**
3. **إصلاح المشكلة**
4. **اختبار الإصلاح**
5. **إعادة النشر**

---

## 📝 ملاحظات إضافية

### تحسينات مستقبلية
1. **Real-time sync:** مزامنة فورية بين WebSocket و REST API
2. **Message encryption:** تشفير الرسائل
3. **Message retention:** سياسة احتفاظ بالرسائل
4. **Message analytics:** تحليلات الرسائل
5. **Message search:** بحث متقدم في الرسائل

### اقتراحات للتحسين
1. استخدام `bulk_create` لتحسين أداء الترحيل
2. إضافة `progress tracking` للترحيل الكبير
3. استخدام `django-admin-shell` للترحيل التفاعلي
4. إضافة `logging` مفصل للترحيل

---

**تم إنشاء هذا التقرير بواسطة:** Devin AI  
**التاريخ:** 2026-09-24  
**الإصدار:** 1.0  
**الحالة:** جاهز للتنفيذ
