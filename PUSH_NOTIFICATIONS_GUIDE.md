# دليل نظام إشعارات المتصفح (Browser Push Notifications)

## نظرة عامة

نظام إشعارات المتصفح يسمح للمستخدمين باستقبال إشعارات فورية من منصة MUQANO حتى عند عدم فتح الموقع. يعمل النظام باستخدام Web Push API و VAPID (Voluntary Application Server Identification).

## المكونات الرئيسية

### 1. النماذج (Models)

#### PushSubscription
- يخزن اشتراكات المستخدمين في إشعارات Push
- يحتوي على: endpoint, p256dh, auth, user_agent, browser, platform
- موجود في: `properties/models.py`

### 2. الخدمات (Services)

#### WebPushService
- خدمة إرسال إشعارات Push
- توفر وظائف:
  - `send_push_notification()` - إرسال لمستخدم واحد
  - `send_bulk_push_notification()` - إرسال لمجموعة مستخدمين
  - `send_notification_to_user()` - إرسال لجميع اشتراكات مستخدم
  - `send_property_notification()` - إشعارات خاصة بالعقارات
- موجود في: `properties/web_push_service.py`

### 3. Views

#### vapid_public_key
- إرجاع المفتاح العام VAPID للواجهة الأمامية
- Endpoint: `/api/push/vapid-key/`

#### push_subscribe
- تسجيل اشتراك جديد
- Endpoint: `/api/push/subscribe/`
- Method: POST
- Requires: Authentication

#### push_unsubscribe
- إلغاء اشتراك
- Endpoint: `/api/push/unsubscribe/`
- Method: POST
- Requires: Authentication

### 4. الملفات الأمامية

#### push-notifications.js
- إدارة اشتراكات Push من جانب العميل
- موجود في: `static/js/push-notifications.js`

#### sw.js (Service Worker)
- التعامل مع الإشعارات الواردة
- موجود في: `static/js/sw.js`

## الإعداد الأولي

### 1. توليد مفاتيح VAPID

انتقل إلى: https://web-push-codelab.glitch.me/

واحصل على:
- Public Key
- Private Key

### 2. إضافة المفاتيح إلى متغيرات البيئة

في ملف `.env` أو إعدادات السيرفر:

```bash
VAPID_PUBLIC_KEY=your_public_key_here
VAPID_PRIVATE_KEY=your_private_key_here
VAPID_SUBJECT=mailto:admin@yourdomain.com
```

### 3. تشغيل Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

## الاستخدام

### للمستخدمين

1. **تفعيل الإشعارات**
   - اذهب إلى صفحة الإعدادات
   - اختر "إعدادات الإشعارات"
   - انقر على "تفعيل إشعارات المتصفح"
   - وافق على طلب الإذن من المتصفح

2. **اختبار الإشعارات**
   - بعد التفعيل، يمكنك استخدام زر "اختبار الإشعار"
   - سيظهر إشعار تجريبي للتأكد من عمل النظام

### للمطورين

#### إرسال إشعار برمجياً

```python
from properties.web_push_service import web_push_service

# إرسال لمستخدم محدد
result = web_push_service.send_notification_to_user(
    user_id=123,
    title='عنوان الإشعار',
    body='نص الإشعار',
    icon='/static/images/icon.png',
    data={'link': '/property/123'}
)

# إرسال إشعار عقار
result = web_push_service.send_property_notification(
    user_id=123,
    property_id=456,
    property_title='شقة في بغداد',
    notification_type='new_property'
)
```

#### التحقق من حالة الاشتراك

```python
from properties.models import PushSubscription

# الحصول على اشتراكات مستخدم
subscriptions = PushSubscription.objects.filter(
    user_id=123,
    is_active=True
)

# التحقق من وجود اشتراك
has_subscription = subscriptions.exists()
```

## المتصفحات المدعومة

- ✅ Chrome (Desktop & Android)
- ✅ Firefox (Desktop & Android)
- ✅ Edge (Desktop)
- ✅ Safari (macOS & iOS)
- ❌ Internet Explorer

## استكشاف الأخطاء

### الإشعارات لا تعمل

1. **تحقق من المفاتيح**
   ```bash
   # تأكد من وجود المفاتيح في متغيرات البيئة
   echo $VAPID_PUBLIC_KEY
   echo $VAPID_PRIVATE_KEY
   ```

2. **تحقق من إذن المتصفح**
   - افتح إعدادات المتصفح
   - تحقق من إعدادات الإشعارات للموقع
   - تأكد من أن الإذن هو "granted"

3. **تحقق من Service Worker**
   ```javascript
   // في Console
   navigator.serviceWorker.getRegistrations().then(registrations => {
     console.log('Service Workers:', registrations);
   });
   ```

4. **تحقق من السجلات**
   ```bash
   # سجلات Django
   tail -f logs/django.log

   # سجلات المتصفح
   # افتح Developer Tools > Console
   ```

### خطأ "VAPID keys not configured"

- تأكد من إضافة المفاتيح إلى متغيرات البيئة
- أعد تشغيل السيرفر بعد إضافة المفاتيح

### الإشعارات لا تظهر على iOS Safari

- iOS Safari يتطلب HTTPS
- تأكد من أن الموقع يستخدم HTTPS
- الإشعارات على iOS تعمل فقط من خلال PWA

## الأمان

### أفضل الممارسات

1. **حماية المفاتيح**
   - لا تضع المفاتيح في الكود المصدري
   - استخدم متغيرات البيئة فقط
   - المفتاح الخاص يجب أن يبقى سرياً

2. **التحقق من المستخدم**
   - فقط المستخدمين المسجلين يمكنهم الاشتراك
   - تأكد من المصادقة قبل تسجيل الاشتراك

3. **تقييد الإرسال**
   - لا ترسل إشعارات غير مرغوبة
   - وفر خيار إلغاء الاشتراك
   - احترم تفضيلات المستخدم

## الأداء

### تحسينات

1. **استخدام Redis** للكاش
   ```python
   # في settings.py
   CACHES = {
       'default': {
           'BACKEND': 'django_redis.cache.RedisCache',
           'LOCATION': 'redis://localhost:6379/1',
       }
   }
   ```

2. **إرسال مجمّع**
   - استخدم `send_bulk_push_notification()` لإرسال لمجموعة
   - أفضل من إرسال فردي لكل مستخدم

3. **TTL (Time To Live)**
   - اضبط TTL مناسب للإشعارات
   - الافتراضي: 3600 ثانية (ساعة واحدة)

## الميزات المستقبلية

- [ ] دعم الإشعارات المخصصة حسب الموقع
- [ ] جدولة الإشعارات
- [ ] تحليلات الإشعارات (فتح، نقر، إلغاء)
- [ ] قوالب إشعارات قابلة للتخصيص
- [ ] دعم الإشعارات الغنية (Rich Notifications)

## الدعم

للمساعدة والدعم الفني:
- راجع السجلات في `logs/`
- تحقق من وثائق Web Push API: https://developer.mozilla.org/en-US/docs/Web/API/Push_API
- تواصل مع فريق التطوير

## الترخيص

هذا النظام جزء من منصة MUQANO - جميع الحقوق محفوظة © 2026
