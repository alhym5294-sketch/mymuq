# 🔧 Management Commands - IRAQ GYM

دليل شامل لجميع أوامر الإدارة المخصصة في المشروع.

---

## 📋 قائمة الأوامر

### 1. check_expired_subscriptions
**الوظيفة**: التحقق من الاشتراكات المنتهية وتعطيلها تلقائياً

**الاستخدام**:
```bash
python manage.py check_expired_subscriptions
```

**ماذا يفعل**:
- يبحث عن جميع الاشتراكات المنتهية
- يعطل الاشتراكات المنتهية
- يرسل إشعار للمتدرب

**الجدولة الموصى بها**: يومياً (12:00 AM)

**Cron Example**:
```cron
0 0 * * * cd /path/to/project && python manage.py check_expired_subscriptions
```

---

### 2. send_subscription_reminders
**الوظيفة**: إرسال تذكيرات للاشتراكات القريبة من الانتهاء

**الاستخدام**:
```bash
# تذكير قبل 7 أيام (افتراضي)
python manage.py send_subscription_reminders

# تذكير قبل 3 أيام
python manage.py send_subscription_reminders --days=3
```

**الخيارات**:
- `--days`: عدد الأيام قبل انتهاء الاشتراك (افتراضي: 7)

**ماذا يفعل**:
- يبحث عن الاشتراكات التي ستنتهي خلال X يوم
- يرسل إشعار تذكير للمتدرب
- يسجل عملية الإرسال

**الجدولة الموصى بها**: يومياً (9:00 AM)

**Cron Example**:
```cron
0 9 * * * cd /path/to/project && python manage.py send_subscription_reminders --days=7
0 9 * * * cd /path/to/project && python manage.py send_subscription_reminders --days=3
```

---

### 3. create_test_data
**الوظيفة**: إنشاء بيانات اختبار للمشروع

**الاستخدام**:
```bash
# إنشاء 20 متدرب و 3 مدربين (افتراضي)
python manage.py create_test_data

# إنشاء 50 متدرب و 5 مدربين
python manage.py create_test_data --trainees=50 --trainers=5
```

**الخيارات**:
- `--trainees`: عدد المتدربين (افتراضي: 20)
- `--trainers`: عدد المدربين (افتراضي: 3)

**ماذا ينشئ**:
- مدربين بأسماء `trainer_1`, `trainer_2`, ...
- متدربين بأسماء `trainee_1`, `trainee_2`, ...
- اشتراكات عشوائية
- مدفوعات
- سجلات حضور لآخر 30 يوم

**معلومات تسجيل الدخول**:
- المدربين: `trainer_1` / كلمة المرور: `Trainer123!`
- المتدربين: `trainee_1` / كلمة المرور: `Trainee123!`

**⚠️ تحذير**: استخدم فقط في بيئة التطوير!

---

### 4. generate_reports
**الوظيفة**: إنشاء تقارير شهرية شاملة

**الاستخدام**:
```bash
# تقرير الشهر الحالي
python manage.py generate_reports

# تقرير شهر محدد
python manage.py generate_reports --month=10 --year=2026

# حفظ في ملف مخصص
python manage.py generate_reports --output=october_report.json
```

**الخيارات**:
- `--month`: الشهر (1-12)
- `--year`: السنة
- `--output`: ملف الإخراج (افتراضي: report.json)

**التقرير يتضمن**:
- إحصائيات المستخدمين (إجمالي، جديد، مدربين، متدربين)
- إحصائيات الاشتراكات (نشط، جديد)
- إحصائيات الإيرادات (إجمالي، متوسط الدفعة)
- إحصائيات الحضور (إجمالي، معدل الحضور)

**الجدولة الموصى بها**: شهرياً (اليوم الأول من الشهر)

**Cron Example**:
```cron
0 2 1 * * cd /path/to/project && python manage.py generate_reports
```

---

### 5. backup_database
**الوظيفة**: إنشاء نسخة احتياطية كاملة من قاعدة البيانات

**الاستخدام**:
```bash
# نسخة احتياطية افتراضية
python manage.py backup_database

# حفظ في مجلد مخصص
python manage.py backup_database --output-dir=/path/to/backups
```

**الخيارات**:
- `--output-dir`: مجلد حفظ النسخ (افتراضي: database_backups)

**ماذا يفعل**:
- يصدّر جميع البيانات بصيغة JSON
- يحفظ الملف باسم `backup_YYYYMMDD_HHMMSS.json`
- يحذف النسخ القديمة (يحتفظ بآخر 10 نسخ)
- يعرض حجم النسخة المنشأة

**الجدولة الموصى بها**: يومياً (2:00 AM)

**Cron Example**:
```cron
0 2 * * * cd /path/to/project && python manage.py backup_database
```

**استعادة النسخة الاحتياطية**:
```bash
python manage.py loaddata database_backups/backup_20261008_020000.json
```

---

## 🤖 الأتمتة الكاملة

### استخدام Cron (Linux/Mac)

إضافة الأوامر إلى crontab:
```bash
crontab -e
```

ثم أضف:
```cron
# النسخ الاحتياطي اليومي
0 2 * * * cd /path/to/project && python manage.py backup_database

# فحص الاشتراكات المنتهية
0 0 * * * cd /path/to/project && python manage.py check_expired_subscriptions

# تذكيرات الاشتراكات
0 9 * * * cd /path/to/project && python manage.py send_subscription_reminders --days=7
0 9 * * * cd /path/to/project && python manage.py send_subscription_reminders --days=3

# التقرير الشهري
0 2 1 * * cd /path/to/project && python manage.py generate_reports
```

### استخدام Windows Task Scheduler

1. افتح Task Scheduler
2. Create Basic Task
3. اختر Trigger (يومي/أسبوعي/شهري)
4. Action: Start a program
5. Program: `python.exe`
6. Arguments: `manage.py <command>`
7. Start in: `C:\path\to\project`

---

## 🔧 استخدام Celery (مستقبلي)

للأتمتة الأفضل، يمكن استخدام Celery:

```python
# tasks.py
from celery import shared_task
from django.core.management import call_command

@shared_task
def check_expired_subscriptions():
    call_command('check_expired_subscriptions')

@shared_task
def send_subscription_reminders():
    call_command('send_subscription_reminders', days=7)

@shared_task
def backup_database():
    call_command('backup_database')
```

---

## 📊 مراقبة الأوامر

### السجلات (Logs)

جميع الأوامر تكتب في:
- **Console Output**: عرض مباشر
- **Django Logs**: `logs/django.log`

### تتبع النتائج

```bash
# عرض آخر 100 سطر من السجلات
tail -n 100 logs/django.log

# متابعة السجلات مباشرة
tail -f logs/django.log
```

---

## 🧪 الاختبار

### اختبار الأوامر محلياً:

```bash
# في بيئة التطوير
python manage.py create_test_data --trainees=5 --trainers=1
python manage.py check_expired_subscriptions
python manage.py send_subscription_reminders --days=7
python manage.py generate_reports
python manage.py backup_database --output-dir=test_backups
```

---

## ⚠️ تحذيرات هامة

1. **create_test_data**: استخدم فقط في التطوير، ليس الإنتاج!
2. **backup_database**: تأكد من وجود مساحة كافية للنسخ
3. **جميع الأوامر**: اختبر في بيئة التطوير أولاً

---

## 📞 الدعم

إذا واجهت مشاكل:
1. تحقق من السجلات في `logs/django.log`
2. تأكد من صلاحيات الوصول للملفات والمجلدات
3. تحقق من إعدادات البريد الإلكتروني

---

**آخر تحديث**: 2026-10-08
