# 🚀 Railway Environment Variables Setup

## 🔴 CRITICAL - Add These Variables NOW

اذهب إلى: **Railway Dashboard → Your Service → Variables**

---

## 1️⃣ المتغيرات الإجبارية (REQUIRED)

### SECRET_KEY
```
QFTVoChiGQPsSXXsou1pV3ZaUTxxH5xTNCy4imUlAORZgYQ6unRXg2alSRlYjTBiM5Q
```
**⚠️ IMPORTANT:** احفظ هذا المفتاح في مكان آمن - لا تغيره بعد إنشاء المستخدمين!

---

### DEBUG
```
False
```
**⚠️ يجب أن يكون False في Production**

---

### ALLOWED_HOSTS
```
<your-app-name>.up.railway.app
```
**مثال:**
```
muq.up.railway.app
```
**📝 ملاحظة:** استبدل `<your-app-name>` باسم تطبيقك الفعلي على Railway

---

### CSRF_TRUSTED_ORIGINS
```
https://<your-app-name>.up.railway.app
```
**مثال:**
```
https://muq.up.railway.app
```

---

## 2️⃣ قاعدة البيانات (Auto-Configured)

### DATABASE_URL
✅ **يتم إنشاؤه تلقائياً** عند ربط PostgreSQL service

**لربط قاعدة البيانات:**
1. Railway Dashboard → New → Database → PostgreSQL
2. انقر على PostgreSQL service
3. Settings → Connect → Link to your service
4. Railway سينشئ `DATABASE_URL` تلقائياً

---

## 3️⃣ المتغيرات الاختيارية (OPTIONAL)

### إعدادات Gunicorn
```bash
GUNICORN_WORKERS=2
GUNICORN_THREADS=4
GUNICORN_TIMEOUT=300
```

### إنشاء Superuser تلقائياً
```bash
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=admin@daluailiraq.com
DJANGO_SUPERUSER_PASSWORD=<كلمة-سر-قوية>
```
**⚠️ اختر كلمة سر قوية مثل:**
```
Admin@2026#Secure!Railway
```

### Custom Domain (إذا كان لديك)
```bash
CUSTOM_DOMAIN=daluailiraq.com
```

---

## 📋 Quick Copy - Paste Template

انسخ هذا وعدّل القيم:

```bash
# === CRITICAL - MUST SET ===
SECRET_KEY=QFTVoChiGQPsSXXsou1pV3ZaUTxxH5xTNCy4imUlAORZgYQ6unRXg2alSRlYjTBiM5Q
DEBUG=False
ALLOWED_HOSTS=muq.up.railway.app
CSRF_TRUSTED_ORIGINS=https://muq.up.railway.app

# === DATABASE (auto-created) ===
# DATABASE_URL=<railway-creates-this>

# === OPTIONAL ===
GUNICORN_WORKERS=2
GUNICORN_THREADS=4
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=admin@daluailiraq.com
DJANGO_SUPERUSER_PASSWORD=Admin@2026#Secure!Railway
```

---

## 🎯 خطوات التطبيق

### 1. افتح Railway Dashboard
```
https://railway.app/dashboard
```

### 2. اختر Service الخاص بك
انقر على اسم تطبيقك

### 3. اذهب إلى Variables
```
Service → Variables (أو Settings → Variables)
```

### 4. أضف المتغيرات
انقر **"New Variable"** لكل متغير:

| Variable Name | Value |
|---------------|-------|
| `SECRET_KEY` | `QFTVoChiGQPsSXXsou1pV3ZaUTxxH5xTNCy4imUlAORZgYQ6unRXg2alSRlYjTBiM5Q` |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `<your-app>.up.railway.app` |
| `CSRF_TRUSTED_ORIGINS` | `https://<your-app>.up.railway.app` |

### 5. احفظ
Railway سيعيد تشغيل التطبيق تلقائياً بعد حفظ المتغيرات

---

## 🔴 لإيجاد Railway Public Domain

إذا لم تكن تعرف اسم النطاق الخاص بك:

1. Railway Dashboard → Your Service
2. Settings → Networking
3. انظر إلى **Public URL** أو **Domain**
4. سيكون شيء مثل:
   - `muq.up.railway.app`
   - `<random-name>.railway.app`

---

## ✅ بعد إضافة المتغيرات

### انتظر إعادة التشغيل
Railway سيعيد deploy التطبيق تلقائياً (1-3 دقائق)

### تحقق من Logs
```
Railway → Deployments → Latest → View Logs
```

يجب أن ترى:
```
✓ Empty database detected - running all migrations
✓ Migrations completed successfully
Collecting static files...
✓ Superuser 'admin' created.
Starting Gunicorn...
```

### اختبر التطبيق
```bash
curl https://<your-app>.up.railway.app/health/
```

يجب أن يرجع:
```json
{"status": "healthy"}
```

---

## 🆘 إذا استمرت المشاكل

### المشكلة: DATABASE_URL غير موجود
**الحل:**
1. Railway → New → Database → Add PostgreSQL
2. PostgreSQL service → Connect → Link to your Django service

### المشكلة: 502 Bad Gateway
**الحل:**
1. تحقق من Logs: `Railway → Deployments → View Logs`
2. ابحث عن أخطاء في migrations
3. تحقق من أن PORT=8080 (Railway default)

### المشكلة: Static files لا تعمل
**الحل:**
1. تحقق من logs أن `collectstatic` نجح
2. تحقق من `STATICFILES_STORAGE` في settings.py
3. WhiteNoise يجب أن يكون في MIDDLEWARE

---

## 📞 المساعدة الإضافية

إذا واجهت مشاكل:
1. انسخ آخر 50 سطر من Logs
2. أرسلها وسأساعدك في التشخيص

---

**تم إنشاء:** 19 سبتمبر 2026  
**آخر تحديث:** بعد اكتشاف مشكلة SECRET_KEY
