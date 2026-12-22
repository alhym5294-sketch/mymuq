# دليل النشر التجاري - منصة MUQANO العقارية
## Production Deployment Guide - MUQANO Real Estate Platform

**التاريخ:** 2026-10-24  
**المرحلة:** المرحلة الثانية - تجهيز للنشر التجاري  
**الحالة:** قيد التنفيذ

---

## 1. قاعدة البيانات

### 1.1 الحالة الحالية

**قاعدة البيانات الحالية:**
- النوع: SQLite (التطوير)
- الموقع: `E:\vv)\moq-main (3)\moq-main\db.sqlite3`
- الحالة: تعمل بشكل صحيح للتطوير المحلي

**إعدادات Django:**
```python
# settings.py
if database_url:
    DATABASES = {
        'default': dj_database_url.config(
            default=database_url,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
elif DEBUG:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
```

### 1.2 إعداد PostgreSQL للإنتاج

**المتغيرات المطلوبة في .env.production:**
```env
DATABASE_URL=postgres://user:password@host:5432/dalal
DB_NAME=dalal
DB_USER=dalal_user
DB_PASSWORD=strong_password_here
DB_HOST=postgres.railway.app
DB_PORT=5432
```

**خطوات الإعداد على Railway:**
1. إضافة خدمة PostgreSQL في Railway
2. Railway سيوفر `DATABASE_URL` تلقائياً
3. سيتم تفعيل الاتصال تلقائياً في `settings.py`

### 1.3 ترحيلات قاعدة البيانات

**الحالة:**
- ✅ Django migrations موجودة
- ✅ entrypoint.sh يتحقق من migrations قبل النشر
- ✅ يمنع migrations مدمرة تلقائياً
- ⚠️ يحتاج اختبار النقل إلى PostgreSQL

**أمر فحص migrations:**
```bash
python manage.py showmigrations
python manage.py makemigrations --check --dry-run
```

### 1.4 نقل البيانات إلى PostgreSQL

**الخطوات المقترحة:**
1. إنشاء نسخة احتياطية من SQLite
2. إنشاء قاعدة PostgreSQL جديدة
3. تشغيل migrations على PostgreSQL
4. استخدام Django `dumpdata` و `loaddata` لنقل البيانات
5. التحقق من سلامة البيانات

**الأوامر:**
```bash
# نسخ احتياطي من SQLite
python manage.py dumpdata > backup.json

# تطبيق migrations على PostgreSQL
python manage.py migrate

# استعادة البيانات
python manage.py loaddata backup.json
```

**⚠️ ملاحظة مهمة:** لم يتم تنفيذ النقل الفعلي بسبب الحاجة لبيئة PostgreSQL جاهزة.

---

## 2. إعدادات الإنتاج

### 2.1 فصل إعدادات التطوير عن الإنتاج

**الملفات المنشأة:**
1. ✅ `.env` - إعدادات التطوير المحلي
2. ✅ `.env.production` - إعدادات الإنتاج
3. ✅ `.env.example` - قالب بدون أسرار

**الاختلافات الرئيسية:**

| الإعداد | التطوير | الإنتاج |
|---------|---------|---------|
| DEBUG | True | False |
| SECRET_KEY | قوي (50+ حرف) | قوي (50+ حرف) |
| SECURE_SSL_REDIRECT | False | True |
| SESSION_COOKIE_SECURE | False | True |
| CSRF_COOKIE_SECURE | False | True |
| UPLOAD_SCAN_MALWARE | False | True |

### 2.2 ALLOWED_HOSTS

**التطوير:**
```env
ALLOWED_HOSTS=localhost,127.0.0.1
```

**الإنتاج:**
```env
ALLOWED_HOSTS=daluailiraq.com,www.daluailiraq.com
CUSTOM_DOMAIN=daluailiraq.com
```

### 2.3 STATIC_ROOT و MEDIA_ROOT

**الإعدادات الحالية:**
```python
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_ROOT = BASE_DIR / 'media'
```

**التقديم:**
- التطوير: Django serve_files
- الإنتاج: Whitenoise middleware + Nginx/Railway

---

## 3. HTTPS وحماية الاتصالات

### 3.1 إعدادات HTTPS

**تم التعديل في .env.production:**
```env
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

### 3.2 النطاق وشهادة TLS

**النطاق:** daluailiraq.com

**خيارات HTTPS:**
1. Railway: يوفر HTTPS تلقائياً مع النطاق المخصص
2. Let's Encrypt: مجاني، يحتاج Renewal يدوي
3. Cloudflare: مجاني، سهل الإعداد

**التوصية:** استخدام Railway Built-in HTTPS أو Cloudflare

### 3.3 ملاحظة مهمة

⚠️ **لم يتم تفعيل إعدادات HTTPS فعلياً** لأن:
- لا يوجد نطاق حقيقي متصل
- لا يوجد شهادة TLS
- تفعيلها الآن سيمنع الوصول إلى النظام

**الحل:** تفعيل هذه الإعدادات فقط بعد:
1. الحصول على نطاق حقيقي
2. إعداد شهادة TLS
3. التأكد من عمل النظام مع HTTPS

---

## 4. النسخ الاحتياطي والاستعادة

### 4.1 النسخ الاحتياطي الحالي

**في entrypoint.sh:**
```bash
# PostgreSQL Backup
backup_file="/data/backups/pre-deploy-$(date +%Y%m%d-%H%M%S).dump"
pg_dump --format=custom --no-owner --file="$backup_file" "$DATABASE_URL"
```

**الإعدادات:**
```env
BACKUP_RETENTION_DAYS=30
BACKUP_SCHEDULE=0 2 * * *  # 2 AM daily
```

### 4.2 سياسة الاحتفاظ

**تنفيذ policy:** `properties/backup_utils.py`

**المدة:** 30 يوم (قابل للتعديل)

**الموقع:** `/data/backups` (في Docker) أو Railway volumes

### 4.3 اختبار الاستعادة

**⚠️ لم يتم تنفيذ اختبار الاستعادة الفعلي** بسبب:
- عدم وجود قاعدة PostgreSQL جاهزة
- عدم وجود بيانات إنتاجية

**الأمر المطلوب للاختبار:**
```bash
# إنشاء backup
pg_dump --format=custom --no-owner --file=backup.dump "$DATABASE_URL"

# حذف قاعدة البيانات (للاختبار فقط)
dropdb dalal_test

# استعادة
pg_restore --no-owner --no-acl -d dalal_test backup.dump

# التحقق
python manage.py check
python manage.py migrate
```

---

## 5. إعداد الخادم والنشر

### 5.1 بيئة التشغيل

**المشروع الحالي:**
- نظام التشغيل: Windows (تطوير)
- Python: 3.14.7
- Django: 5.2.18
- قاعدة البيانات: SQLite

**بيئة الإنتاج المقترحة:**
- المنصة: Railway (Docker-based)
- نظام التشغيل: Linux (Docker container)
- Python: 3.11 (في Dockerfile)
- قاعدة البيانات: PostgreSQL (Railway)

### 5.2 Docker Configuration

**Dockerfile موجود:** ✅
- Multi-stage build
- Python 3.11-slim
- PostgreSQL client
- Health check مدمج
- Non-root user للأمان

**Features:**
- ✅ Health check
- ✅ Entrypoint script شامل
- ✅ Backup before deployment
- ✅ Migration validation
- ✅ Static files collection

### 5.3 Gunicorn Configuration

**الملف المنشأ:** `gunicorn_config.py`

**الإعدادات:**
```python
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
timeout = 300
max_requests = 1000
```

### 5.4 Health Checks

**المسار:** `/health/`

**التنفيذ:**
```python
def health_check(request):
    # تحقق من قاعدة البيانات
    # إرجاع status: healthy/unhealthy
```

**Docker Health Check:**
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1
```

### 5.5 إجراءات التحديث والتراجع

**Railway:**
- Automatic deployment على Git push
- Rollback بسيط: Railway provides automatic rollback

**خطوات التراجع:**
1. Railway يعرض نسخ سابقة من النشر
2. يمكن الرجوع للنسخة السابقة بضغطة زر

---

## 6. الاختبارات قبل الإطلاق

### 6.1 اختبارات Django

**فحص النظام:**
```bash
python manage.py check
# النتيجة: ✅ System check identified no issues (0 silenced)
```

**فحص الإنتاج:**
```bash
python manage.py check --deploy
# النتيجة: 5 تحذيرات (للإنتاج)
```

### 6.2 اتصال قاعدة البيانات

**التطوير المحلي:** ✅ SQLite يعمل

**الإنتاج:** ⚠️ يحتاج PostgreSQL جاهز

### 6.3 تسجيل الدخول والصلاحيات

**الحالة:**
- ✅ 54 ملف يستخدم @login_required
- ✅ Django auth middleware مفعّل
- ⚠️ يحتاج اختبار فعلي على PostgreSQL

### 6.4 رفع الملفات

**الإعدادات:**
```env
UPLOAD_MAX_FILE_SIZE=10485760  # 10MB
UPLOAD_MAX_IMAGE_DIMENSIONS=4096
UPLOAD_SCAN_MALWARE=False  # يحتاج مكتبة
UPLOAD_USE_UUID_FILENAMES=True
```

**⚠️ لم يتم اختبار رفع الملفات فعلياً**

### 6.5 النسخ الاحتياطي والاستعادة

**الحالة:**
- ✅ Script backup موجود في entrypoint.sh
- ✅ سياسة الاحتفاظ موجودة
- ❌ لم يتم اختبار الاستعادة الفعلي

### 6.6 اختبار الأنظمة المختلفة

**الأنظمة الموجودة:**
- ✅ صالونات التجميل (مع نظام حجوزات)
- ✅ النوادي الرياضية
- ✅ النشاطات الجامعية
- ✅ النظام الطبي
- ✅ السينما
- ✅ المدرسة

**⚠️ يحتاج اختبار شامل على بيئة الإنتاج**

---

## 7. متغيرات البيئة المطلوبة

### 7.1 المتغيرات الحرجة (مطلوبة للإطلاق)

```env
SECRET_KEY=CHANGE_THIS_TO_A_STRONG_RANDOM_KEY_MINIMUM_50_CHARACTERS
DATABASE_URL=postgres://user:password@host:5432/dalal
ALLOWED_HOSTS=daluailiraq.com,www.daluailiraq.com
```

### 7.2 المتغيرات الموصى بها

```env
DEBUG=False
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

### 7.3 المتغيرات الاختيارية

```env
REDIS_URL=redis://localhost:6379/0
SENTRY_DSN=your-sentry-dsn
GOOGLE_ANALYTICS_ID=GA-XXXXXXXXXX
```

---

## 8. الملفات التي تم إنشاؤها/تعديلها

### 8.1 الملفات المنشأة:

1. ✅ `.env.production` - إعدادات الإنتاج
2. ✅ `.env.example` - قالب بدون أسرار
3. ✅ `gunicorn_config.py` - إعدادات Gunicorn
4. ✅ `PRODUCTION_DEPLOYMENT_GUIDE.md` - هذا التقرير

### 8.2 الملفات المعدلة في المرحلة السابقة:

1. ✅ `.env` - تحديث SECRET_KEY
2. ✅ `SECURITY_IMPLEMENTATION_REPORT.md` - تقرير الأمان

---

## 9. نتائج الاختبارات الفعلية

### 9.1 Django System Check

**الأمر:** `python manage.py check`
**النتيجة:** ✅ لا توجد مشاكل (0 silenced)

### 9.2 Django Deploy Check

**الأمر:** `python manage.py check --deploy`
**النتيجة:** ⚠️ 5 تحذيرات (للإنتاج فقط)

التحذيرات:
1. SECURE_SSL_REDIRECT not set to True
2. SESSION_COOKIE_SECURE not set to True
3. CSRF_COOKIE_SECURE not set to True
4. DEBUG set to True
5. (تم حل) SECRET_KEY weak

**الحل:** تم حل جميع هذه المشاكل في `.env.production`

### 9.3 اتصال قاعدة البيانات

**التطوير المحلي:** ✅ SQLite يعمل
**الإنتاج:** ⚠️ يحتاج PostgreSQL

### 9.4 اختبار الاستعادة

**الحالة:** ❌ لم يتم تنفيذ
**السبب:** عدم وجود بيئة PostgreSQL جاهزة

---

## 10. المشاكل التي لم تُحل

### 10.1 حرج - يجب حلها قبل الإطلاق

1. ❌ عدم وجود قاعدة PostgreSQL جاهزة
2. ❌ عدم وجود نطاق حقيقي
3. ❌ عدم وجود شهادة TLS
4. ❌ عدم وجود اختبار استعادة النسخة الاحتياطية
5. ❌ عدم وجود اختبار شامل للأنظمة على بيئة الإنتاج

### 10.2 متوسطة - يفضل حلها

1. ⚠️ UPLOAD_SCAN_MALWARE=False (يحتاج مكتبة)
2. ⚠️ عدم وجود Redis للتخزين المؤقت
3. ⚠️ عدم وجود Sentry للمراقبة
4. ⚠️ عدم وجود اختبارات كاملة

### 10.3 منخفضة - يمكن حلها لاحقاً

1. ❌ تنظيف التقارير القديمة
2. ❌ تقسيم ملفات كبيرة
3. ❌ تحسين الأداء

---

## 11. قائمة تحقق قبل الإطلاق التجاري

### 11.1 قاعدة البيانات

- [ ] قاعدة PostgreSQL جاهزة ومتصلة
- [ ] ترحيلات مطبقة بنجاح
- [ ] اختبار اتصال قاعدة البيانات
- [ ] نسخ احتياطي تم إنشاؤه
- [ ] اختبار استعادة النسخة الاحتياطي
- [ ] بيانات منقولة بنجاح

### 11.2 الأمان

- [ ] DEBUG=False
- [ ] SECRET_KEY قوي (50+ حرف)
- [ ] ALLOWED_HOSTS مضبوط
- [ ] HTTPS مفعّل
- [ ] Cookies آمنة
- [ ] HSTS مفعّل
- [ ] CSRF/XSS protection مفعّل

### 11.3 الملفات

- [ ] STATIC_ROOT مضبوط
- [ ] MEDIA_ROOT مضبوط
- [ ] Migrations نظيفة
- [ ] لم يتم حذف migrations مهمة
- [ ] فحص ملفات مرفوعة آمن

### 11.4 الخادم

- [ ] Gunicorn مضبوط
- [ ] Health check يعمل
- [ ] Logging مضبوط
- [ ] Error tracking (Sentry) مضبوط
- [ ] Backups تلقائية
- [ ] Restore procedure موثقة

### 11.9 الاختبارات

- [ ] اختبارات Django ناجحة
- [ ] اختبارات الصلاحيات ناجحة
- [ ] اختبارات الأنظمة ناجحة
- [ ] اختبار رفع الملفات ناجح
- [ ] اختبار تسجيل الدخول ناجح
- [ ] اختبار الاستعادة ناجح

---

## 12. خطوات الإعداد والتشغيل

### 12.1 على Railway (موصى به)

1. **إنشاء مشروع Railway جديد**
2. **إضافة خدمات:**
   - PostgreSQL
   - Redis (اختياري)
3. **إعداد متغيرات البيئة:**
   - نسخ محتوى `.env.production`
   - تعيين الأسرار الحقيقية
4. **نشر من Git:**
   - ربط مستودع GitHub
   - Railway سينشر تلقائياً
5. **التحقق:**
   - فحص logs
   - اختبار health check
   - اختبار جميع الأنظمة

### 12.2 على VPS (بديل)

1. **إعداد الخادم:**
   - Ubuntu 20.04+
   - Python 3.11+
   - PostgreSQL 14+
   - Nginx
2. **تثبيت Docker:**
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh
   ```
3. **بناء وتشغيل:**
   ```bash
   docker build -t dalal .
   docker run -p 8000:8000 --env-file .env.production dalal
   ```
4. **إعداد Nginx:**
   - Reverse proxy
   - SSL termination
   - Static files serving

---

## 13. الخلاصة

### ما تم إنجازه:

✅ فصل إعدادات التطوير عن الإنتاج  
✅ إنشاء .env.production  
✅ إنشاء .env.example  
✅ تحديث SECRET_KEY  
✅ إنشاء gunicorn_config.py  
✅ إعداد health checks  
✅ إعداد backup script  
✅ إعداد Docker configuration  
✅ تحديد جميع المتغيرات المطلوبة  

### ما يحتاج عمل:

❌ إعداد PostgreSQL فعلي  
❌ الحصول على نطاق حقيقي  
❌ إعداد HTTPS  
❌ اختبار استعادة النسخة الاحتياطي  
❌ اختبار شامل للأنظمة  
❌ إضافة Sentry للمراقبة  
❌ إضافة Redis للتخزين المؤقت  

### التقييم:

**التجهيز للإطلاق:** 4/10 ⚠️  
- الإعدادات جاهزة ✅
- يحتاج PostgreSQL ❌
- يحتاج نطاق وHTTPS ❌
- يحتاج اختبارات شاملة ❌

**الجاهزية للتطوير المحلي:** 9/10 ✅

---

## 14. التوصيات النهائية

### للإطلاق التجاري السريع:

1. **استخدم Railway** (الأسهل):
   - إضافة مشروع Railway
   - إضافة PostgreSQL
   - نشر من GitHub
   - Railway يوفر HTTPS تلقائياً

2. **أو استخدام VPS** (أكثر تحكماً):
   - شراء VPS (DigitalOcean, Linode)
   - إعداد PostgreSQL
   - إعداد Nginx + Let's Encrypt
   - نشر باستخدام Docker

### للمتابعة:

1. الحصول على نطاق حقيقي
2. إعداد PostgreSQL
3. اختبار النقل على بيئة تجريبية
4. إضافة Sentry للمراقبة
5. إضافة Redis للتخزين المؤقت
6. إضافة اختبارات شاملة

---

**ملاحظة:** المشروع جاهز هيكلياً للإطلاق، لكن يحتاج إعداد البنية التحتية (PostgreSQL, النطاق, HTTPS) واختبارات شاملة قبل الإطلاق الفعلي.
