
## 📢 ملاحظة مهمة

**تم إزالة نظام الاشتراكات بالكامل من المشروع**

- ✅ جميع الميزات مفتوحة للجميع
- ✅ لا توجد قيود على النشر
- ✅ لا حاجة لتفعيل اشتراكات
- ✅ نظام مفتوح بالكامل

---

# MUQANO — منصة العقارات العراقية 🏠

منصة عقارية متكاملة مبنية بـ Django، تدعم المزادات والوسطاء والفنادق والمنتجعات وشركات السياحة.

**حالة المشروع:** ✅ Production Ready

---

## 🚀 البدء السريع (Local Development)

```bash
# 1. استنساخ المشروع
git clone <your-repo-url>
cd moq-main

# 2. إنشاء بيئة افتراضية
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 3. تثبيت الحزم
pip install -r requirements.txt

# 4. نسخ ملف البيئة
copy .env.example .env
# عدّل .env حسب الحاجة

# 5. تطبيق migrations
python manage.py migrate

# 6. إنشاء مدير
python manage.py createsuperuser

# 7. تشغيل السيرفر
python manage.py runserver
```

افتح المتصفح على: http://localhost:8000

---

## 🚀 النشر على Railway + GitHub

### المتطلبات الأساسية
- حساب [Railway](https://railway.app)
- حساب [GitHub](https://github.com)
- Git مثبت على جهازك

---

## الخطوة 1 — رفع الكود على GitHub

```bash
# داخل مجلد المشروع
git init
git add .
git commit -m "initial commit"

# أنشئ repository جديد على GitHub ثم:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

> **تحذير:** تأكد أن ملف `.env` لا يظهر في `git status` قبل الـ commit.  
> الملف مُدرج في `.gitignore` تلقائياً.

---

## الخطوة 2 — إنشاء مشروع Railway

1. افتح [railway.app](https://railway.app) وسجّل دخولك
2. اضغط **New Project**
3. اختر **Deploy from GitHub repo**
4. اختر الـ repository الذي رفعته للتو
5. Railway سيكتشف الـ `Dockerfile` تلقائياً

---

## الخطوة 3 — إضافة قاعدة بيانات PostgreSQL

1. داخل مشروعك على Railway اضغط **+ New**
2. اختر **Database → Add PostgreSQL**
3. انتظر حتى تكتمل إنشاء قاعدة البيانات
4. افتح خدمة PostgreSQL ← تبويب **Variables**
5. انسخ قيمة `DATABASE_URL` — ستحتاجها في الخطوة التالية

---

## الخطوة 4 — ضبط متغيرات البيئة (Environment Variables)

افتح خدمة تطبيقك على Railway ← تبويب **Variables** وأضف المتغيرات التالية:

### ✅ المتغيرات المطلوبة (إلزامية)

| المتغير | القيمة | الملاحظة |
|---------|--------|----------|
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` | اربطه مباشرة بخدمة PostgreSQL |
| `SECRET_KEY` | سلسلة عشوائية طويلة | شغّل: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `ALLOWED_HOSTS` | `your-app.up.railway.app` | نطاقك على Railway |
| `DJANGO_SUPERUSER_USERNAME` | `admin` | اسم حساب المدير |
| `DJANGO_SUPERUSER_PASSWORD` | كلمة مرور قوية | **غيّرها فوراً بعد أول تسجيل دخول** |
| `DJANGO_SUPERUSER_EMAIL` | `admin@yoursite.com` | إيميل المدير |
| `DEBUG` | `False` | دائماً False في الإنتاج |

### ⚙️ المتغيرات الاختيارية

| المتغير | القيمة | الوصف |
|---------|--------|-------|
| `RAILWAY_PUBLIC_DOMAIN` | يُضبط تلقائياً | لا تغيّره |
| `CUSTOM_DOMAIN` | `yourdomain.com` | نطاقك الخاص إن كان لديك |
| `CSRF_TRUSTED_ORIGINS` | `https://your-app.up.railway.app` | فاصل بفاصلة لأكثر من نطاق |
| `EMAIL_HOST_USER` | `your@gmail.com` | للإشعارات عبر Gmail |
| `EMAIL_HOST_PASSWORD` | App Password | استخدم App Password من Google |
| `SOCIAL_AUTH_GOOGLE_OAUTH2_KEY` | Client ID | لتسجيل الدخول بـ Google |
| `SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET` | Client Secret | |
| `REDIS_URL` | `redis://...` | **مطلوب لـ WebSockets في الإنتاج** |
| `DATABASE_BACKUP_ON_DEPLOY` | `false` | اجعله `true` لنسخ احتياطية تلقائية |
| `GUNICORN_WORKERS` | `2` | عدد workers (زد حسب RAM المتاحة) |
| `GUNICORN_THREADS` | `4` | عدد threads لكل worker |
| `USE_WEBSOCKETS` | `False` | فعل WebSockets (يتطلب REDIS_URL في الإنتاج) |
| `AUTO_APPLY_MIGRATIONS` | `false` | فعل تطبيق migrations تلقائياً (خطير في حالة schema drift) |

---

## ⚠️ Migrations Safety

**مهم:** تم تعطيل تطبيق migrations تلقائياً لضمان السلامة. 

### لماذا؟
- لمنع مشاكل schema drift (عدم تطابق الملفات مع قاعدة البيانات)
- لتجنب تطبيق migrations تلقائياً عندما تكون الحالة غير متطابقة
- لضمان المراجعة اليدوية قبل التغييرات الجذرية

### كيفية تطبيق Migrations:

#### الخيار 1: تفعيل التطبيق التلقائي (غير موصى به حالياً)
أضف متغير البيئة:
- `AUTO_APPLY_MIGRATIONS` = `true`

#### الخيار 2: التطبيق اليدوي (موصى به)
استخدم Railway CLI:
```bash
railway run python manage.py migrate
```

أو من Railway Dashboard:
1. Settings → Start Command
2. غيّر الأمر مؤقتاً إلى: `python manage.py migrate`
3. افتح Terminal وشغّل الأمر
4. أعد الأمر الأصلي بعد الانتهاء

---

## 🔌 WebSocket Support

لتفعيل WebSockets في الإنتاج، يجب إضافة خدمة Redis:

### على Railway:
1. أضف خدمة **Redis** إلى مشروعك
2. في متغيرات البيئة، أضف:
   - `REDIS_URL` = `${{Redis.REDIS_URL}}`
   - `USE_WEBSOCKETS` = `True`

**ملاحظة هامة:** Redis مطلوب لـ WebSockets في الإنتاج. بدون Redis، سيتم تعطيل WebSockets تلقائياً في وضع الإنتاج لأن `InMemoryChannelLayer` لا يعمل مع multiple workers/processes.

### في التطوير المحلي:
يمكنك تفعيل WebSockets بدون Redis (ستستخدم InMemoryChannelLayer):
- `USE_WEBSOCKETS` = `True`
- `DEBUG` = `True`

---

## الخطوة 5 — ربط DATABASE_URL بشكل صحيح

الطريقة الأفضل على Railway هي الربط المباشر (Reference Variable):

1. في Variables الخاصة بالتطبيق
2. أضف متغيراً باسم `DATABASE_URL`
3. كقيمة اكتب: `${{Postgres.DATABASE_URL}}`

هذا يضمن تحديث الرابط تلقائياً إذا تغيّرت بيانات PostgreSQL.

---

## الخطوة 6 — النشر

بعد ضبط المتغيرات، اضغط **Deploy** أو ادفع commit جديد على GitHub:

```bash
git add .
git commit -m "fix: تهيئة الإنتاج"
git push origin main
```

Railway سيبدأ البناء تلقائياً. تتبّع السجلات في تبويب **Deployments**.

### ما يحدث أثناء النشر (entrypoint.sh):
1. ✅ التحقق من المتغيرات الإلزامية
2. ✅ نسخة احتياطية اختيارية من PostgreSQL
3. ✅ تطبيق migrations بأمان (`safe_migrate`)
4. ✅ جمع الملفات الثابتة (`collectstatic`)
5. ✅ إنشاء/تحديث حساب المدير
6. ✅ تشغيل Gunicorn

---

## الخطوة 7 — التحقق بعد النشر

```
https://your-app.up.railway.app/health/     → يجب أن يرجع {"status": "healthy"}
https://your-app.up.railway.app/admin/      → لوحة تحكم Django
https://your-app.up.railway.app/            → الصفحة الرئيسية
```

---

## 🗄️ إدارة قاعدة البيانات

### الاتصال المباشر بـ PostgreSQL

من تبويب **Connect** في خدمة PostgreSQL على Railway، يمكنك:
- استخدام psql CLI
- الاتصال بأدوات مثل TablePlus أو pgAdmin

### تشغيل أوامر Django على Railway

في تبويب **Settings** ← **Start Command** يمكن تعديل الأمر مؤقتاً، أو استخدم Railway CLI:

```bash
# تثبيت Railway CLI
npm install -g @railway/cli

# تسجيل الدخول
railway login

# تشغيل أمر داخل بيئة الإنتاج
railway run python manage.py createsuperuser
railway run python manage.py shell
railway run python manage.py dbshell
```

---

## 📁 هيكل المشروع

```
moq-main/
├── dalal_project/          # إعدادات Django الرئيسية
│   ├── settings.py         # إعدادات موحدة (dev + production)
│   ├── urls.py             # روابط الموقع الرئيسية
│   ├── wsgi.py             # WSGI للإنتاج
│   └── asgi.py             # ASGI (WebSockets اختياري)
├── properties/             # التطبيق الرئيسي
│   ├── models.py           # نماذج البيانات (170+ نموذج)
│   ├── views.py            # المشاهدات الرئيسية
│   ├── urls.py             # روابط التطبيق
│   ├── migrations/         # تاريخ قاعدة البيانات
│   └── management/commands/ # أوامر إدارية مخصصة
├── templates/              # قوالب HTML
├── static/                 # ملفات CSS/JS/صور ثابتة
├── staticfiles/            # مُولَّد تلقائياً بـ collectstatic
├── media/                  # رفوعات المستخدمين (volume على Railway)
├── Dockerfile              # صورة Docker للنشر
├── entrypoint.sh           # سكريبت بدء التشغيل
├── railway.toml            # إعدادات Railway
├── requirements.txt        # حزم Python
└── .env.example            # نموذج المتغيرات البيئية
```

---

## 🔧 التطوير المحلي

```bash
# استنساخ المشروع
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO

# إنشاء بيئة افتراضية
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # macOS/Linux

# تثبيت الحزم
pip install -r requirements.txt

# نسخ ملف البيئة
copy .env.example .env
# عدّل .env بقيم التطوير المحلي

# تطبيق migrations
python manage.py migrate

# إنشاء مدير
python manage.py createsuperuser

# تشغيل السيرفر
python manage.py runserver
```

---

## 🔒 الأمان في الإنتاج

| الإعداد | الحالة |
|---------|--------|
| `DEBUG=False` | ✅ مطلوب |
| `SECRET_KEY` قوي | ✅ من متغيرات Railway |
| HTTPS فقط | ✅ SECURE_SSL_REDIRECT مُفعَّل |
| CSRF protection | ✅ مُفعَّل |
| كلمة مرور المدير | ⚠️ **غيّرها فور أول دخول** |
| `DATABASE_URL` | ✅ من Railway PostgreSQL |

---

## 🐛 حل المشاكل الشائعة

**المشكلة:** `ALLOWED_HOSTS` error  
**الحل:** أضف نطاق Railway كاملاً في متغير `ALLOWED_HOSTS` مع `RAILWAY_PUBLIC_DOMAIN`

**المشكلة:** Static files لا تظهر  
**الحل:** تأكد أن `collectstatic` يعمل في الـ logs، و`DEBUG=False`، و`whitenoise` مثبت

**المشكلة:** قاعدة البيانات لا تتصل  
**الحل:** تحقق من أن `DATABASE_URL` مرتبط صحيحاً بـ `${{Postgres.DATABASE_URL}}`

**المشكلة:** Migrations ترفض بسبب `safe_migrate`  
**الحل:** توجد migrations تحتوي على `RunPython/RunSQL` — راجعها يدوياً ثم شغّل `python manage.py migrate` مباشرة عبر Railway CLI

**المشكلة:** ملفات الوسائط (media) لا تظهر بعد إعادة النشر  
**الحل:** أضف Railway Volume مرتبطاً بـ `/data/media` لحفظ الملفات بشكل دائم

---

## 📞 المتغيرات البيئية الكاملة

راجع ملف [`.env.example`](.env.example) للحصول على قائمة جميع المتغيرات المتاحة مع شرح لكل منها.

---

## ✅ التحقق من صحة المشروع

### فحص النظام
```bash
python manage.py check
```

### فحص إعدادات الإنتاج
```bash
python manage.py check --deploy
```

### اختبار Health Check
```bash
curl http://localhost:8000/health/
```

النتيجة المتوقعة:
```json
{
  "status": "healthy",
  "database": {
    "status": "connected",
    "engine": "sqlite3",
    "name": "database"
  }
}
```

---

## 📚 الموارد الإضافية

- [Deployment Checklist](DEPLOYMENT_CHECKLIST.md) - قائمة شاملة للنشر
- [.env.example](.env.example) - جميع متغيرات البيئة
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - دليل النشر التفصيلي
