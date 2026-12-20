# إعداد المهام المجدولة للحماية التلقائية

## نظرة عامة
يحتوي النظام على أوامر إدارة Django للتشغيل التلقائي لحماية المنشورات وإدارتها.

## الأوامر المتاحة

### 1. auto_freeze_expired
تجميد جميع المنشورات تلقائياً عند انتهاء اشتراك الدلال.

```bash
python manage.py auto_freeze_expired
```

### 2. cleanup_expired_properties
حذف المنشورات المنتهية والمجمدة بعد فترة زمنية محددة.

```bash
# تشغيل عادي (حذف المنشورات المجمدة لأكثر من 7 أيام)
python manage.py cleanup_expired_properties

# تشغيل بفترة زمنية مخصصة (30 يوم)
python manage.py cleanup_expired_properties --days=30

# تشغيل في وضع التجربة (بدون حذف فعلي)
python manage.py cleanup_expired_properties --dry-run
```

## إعداد المهام المجدولة

### على Windows (Task Scheduler)

#### 1. إعداد auto_freeze_expired (يومياً)

1. افتح Task Scheduler
2. أنشئ مهمة جديدة
3. الاسم: `Auto Freeze Expired Properties`
4. التشغيل: يومياً في الساعة 00:00
5. الإجراء:
   - البرنامج: `python`
   - الوسائط: `manage.py auto_freeze_expired`
   - المجلد: `c:\Users\muqtada\OneDrive\Desktop\moq-main`

#### 2. إعداد cleanup_expired_properties (أسبوعياً)

1. افتح Task Scheduler
2. أنشئ مهمة جديدة
3. الاسم: `Cleanup Expired Properties`
4. التشغيل: أسبوعياً يوم الأحد في الساعة 02:00
5. الإجراء:
   - البرنامج: `python`
   - الوسائط: `manage.py cleanup_expired_properties --days=7`
   - المجلد: `c:\Users\muqtada\OneDrive\Desktop\moq-main`

### على Linux (CRON)

#### 1. إضافة إلى crontab

```bash
crontab -e
```

#### 2. إضافة المهام التالية:

```bash
# تجميد المنشورات يومياً في الساعة 00:00
0 0 * * * cd /path/to/moq-main && python manage.py auto_freeze_expired

# حذف المنشورات المنتهية أسبوعياً يوم الأحد في الساعة 02:00
0 2 * * 0 cd /path/to/moq-main && python manage.py cleanup_expired_properties --days=7

# تذكيرات المواعيد والحجوزات - كل ساعة
0 * * * * cd /path/to/moq-main && python manage.py process_appointment_reminders

# تذكيرات متابعة CRM - يومياً
30 9 * * * cd /path/to/moq-main && python manage.py crm_followup_reminders

# معالجة الرسائل المجدولة - كل دقيقة
* * * * * cd /path/to/moq-main && python manage.py process_scheduled_messages
```

## process_appointment_reminders (جديد)

يرسل تذكير قبل الموعد لكل من: `BrokerAppointment` (مواعيد الدلالين)،
`Appointment` (المواعيد العامة)، و`ServiceBooking` (حجوزات الخدمات).
المنطق في `properties/appointment_reminders.py`.

- نافذة التذكير: حقل `reminder_minutes_before` لكل موعد (افتراضي 60،
  محصورة بين 5 دقائق و3 أيام)، ولحجوزات الخدمات من الإعداد
  `SERVICE_BOOKING_REMINDER_MINUTES` (افتراضي 60).
- لا يكرر الإرسال: مطالبة ذرّية (`filter(reminder_sent=False).update(...)`)
  قبل الإشعار، وتحرير المطالبة عند فشل الإرسال لتُعاد تجربتها بالدورة التالية.
- يتجاهل المواعيد الملغاة/المكتملة والأبعد من 7 أيام وبعد 30 دقيقة من بدء الموعد.
- حجم الدفعة: `python manage.py process_appointment_reminders --limit=50`
- الإشعارات عبر `notify_user` (تطبيق داخلي + ويب بوش حسب تفضيلات المستخدم).

## اختبار الأوامر

### اختبار auto_freeze_expired

```bash
python manage.py auto_freeze_expired
```

### اختبار cleanup_expired_properties في وضع التجربة

```bash
python manage.py cleanup_expired_properties --dry-run
```

## الملاحظات

- تأكد من تشغيل الخادم قبل تشغيل الأوامر
- يمكن تعديل فترة الحذف حسب الحاجة
- يُنصح باختبار الأوامر في وضع التجربة أولاً
