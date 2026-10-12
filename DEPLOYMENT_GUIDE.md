# 🚀 دليل النشر والتشغيل - Deployment Guide

## نظام العقارات المتطور v2.0

---

## 📋 المتطلبات | Requirements

### متطلبات النظام

```
- Python >= 3.9
- Django >= 4.2
- PostgreSQL >= 13 (أو MySQL >= 8.0)
- Redis >= 6.0 (للـ Cache)
- Nginx (للإنتاج)
- Gunicorn/uWSGI (للإنتاج)
```

### مكتبات Python

```bash
pip install -r requirements.txt
```

**ملف requirements.txt يجب أن يحتوي على:**
```
Django>=4.2.0
djangorestframework>=3.14.0
django-cors-headers>=4.0.0
django-redis>=5.2.0
psycopg2-binary>=2.9.0
Pillow>=10.0.0
python-decouple>=3.8
gunicorn>=20.1.0
whitenoise>=6.4.0
```

---

## 🔧 الإعداد الأولي | Initial Setup

### 1. استنساخ المشروع

```bash
git clone <repository-url>
cd moq-main
```

### 2. إنشاء البيئة الافتراضية

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. تثبيت المتطلبات

```bash
pip install -r requirements.txt
```

### 4. إعداد قاعدة البيانات

#### PostgreSQL (موصى به للإنتاج)

```sql
CREATE DATABASE moq_db;
CREATE USER moq_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE moq_db TO moq_user;
```

#### في settings.py

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'moq_db',
        'USER': 'moq_user',
        'PASSWORD': 'secure_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 5. إعداد Redis

```bash
# Windows: تحميل وتثبيت من https://github.com/microsoftarchive/redis/releases
# Linux: 
sudo apt-get install redis-server
sudo systemctl start redis

# في settings.py:
```

```python
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

### 6. إعداد المتغيرات البيئية

إنشاء ملف `.env` في المجلد الجذري:

```env
# Django Settings
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=moq_db
DB_USER=moq_user
DB_PASSWORD=secure_password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://127.0.0.1:6379/1

# Email Settings
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# AWS S3 (اختياري للملفات)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_STORAGE_BUCKET_NAME=your-bucket
AWS_S3_REGION_NAME=us-east-1

# Security
CSRF_COOKIE_SECURE=True
SESSION_COOKIE_SECURE=True
SECURE_SSL_REDIRECT=True
```

### 7. تطبيق الترحيلات

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. إنشاء المستخدم الأساسي

```bash
python manage.py createsuperuser
```

### 9. جمع الملفات الثابتة

```bash
python manage.py collectstatic --no-input
```

---

## 🏃 التشغيل | Running

### Development Mode

```bash
python manage.py runserver
```

الوصول إلى: http://localhost:8000

### Production Mode

#### باستخدام Gunicorn

```bash
gunicorn moq.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

#### مع Nginx

**ملف nginx.conf:**

```nginx
upstream moq_app {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name yourdomain.com;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        alias /path/to/moq-main/staticfiles/;
    }

    location /media/ {
        alias /path/to/moq-main/media/;
    }

    location / {
        proxy_pass http://moq_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### Systemd Service

**ملف /etc/systemd/system/moq.service:**

```ini
[Unit]
Description=Moq Platform Django Application
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/path/to/moq-main
ExecStart=/path/to/venv/bin/gunicorn moq.wsgi:application \
    --bind 127.0.0.1:8000 \
    --workers 4 \
    --timeout 120 \
    --access-logfile /var/log/moq/access.log \
    --error-logfile /var/log/moq/error.log

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl start moq
sudo systemctl enable moq
```

---

## 📊 إعداد المهام الدورية | Scheduled Tasks

### Celery (للمهام الخلفية)

**تثبيت:**
```bash
pip install celery redis
```

**إعداد Celery في settings.py:**
```python
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
```

**إنشاء ملف celery.py:**
```python
from celery import Celery
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'moq.settings')

app = Celery('moq')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

**تشغيل Celery:**
```bash
celery -A moq worker -l info
```

### Django-Cron (بديل بسيط)

**مهام دورية في cron.py:**
```python
from django_cron import CronJobBase, Schedule
from properties.property_analytics import PropertyAnalytics

class UpdatePropertyAnalytics(CronJobBase):
    RUN_EVERY_MINS = 60  # كل ساعة
    
    schedule = Schedule(run_every_mins=RUN_EVERY_MINS)
    code = 'properties.update_analytics'
    
    def do(self):
        # تحديث التحليلات
        from properties.models import Property
        properties = Property.objects.filter(status='published')
        
        for prop in properties:
            analytics = PropertyAnalytics(prop)
            # حفظ النتائج في Cache
            pass
```

---

## 🔐 الأمان | Security

### إعدادات Django للإنتاج

```python
# settings.py

# Security
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# HTTPS
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# HSTS
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Password Validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# CORS
CORS_ALLOWED_ORIGINS = [
    "https://yourdomain.com",
    "https://www.yourdomain.com",
]

# Rate Limiting
RATELIMIT_ENABLE = True
RATELIMIT_USE_CACHE = 'default'
```

### Firewall

```bash
# UFW (Ubuntu)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 22/tcp
sudo ufw enable
```

---

## 📈 المراقبة | Monitoring

### Django Debug Toolbar (Development)

```bash
pip install django-debug-toolbar
```

### Sentry (Production Error Tracking)

```bash
pip install sentry-sdk
```

```python
# settings.py
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[DjangoIntegration()],
    traces_sample_rate=1.0,
    send_default_pii=True
)
```

### Prometheus + Grafana

```bash
pip install django-prometheus
```

---

## 🔄 التحديثات | Updates

### سحب التحديثات

```bash
git pull origin main
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --no-input
sudo systemctl restart moq
```

### النسخ الاحتياطي

```bash
# Database Backup
pg_dump moq_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Files Backup
tar -czf media_backup_$(date +%Y%m%d_%H%M%S).tar.gz media/
```

---

## 🧪 الاختبار | Testing

### تشغيل الاختبارات

```bash
# All tests
python manage.py test

# Specific app
python manage.py test properties

# With coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report
coverage html
```

### تشغيل الاختبارات الجديدة

```bash
python manage.py test properties.test_modern_features
```

---

## 📱 الأداء | Performance

### تحسينات قاعدة البيانات

```sql
-- إنشاء Indexes
CREATE INDEX idx_property_status ON properties_property(status);
CREATE INDEX idx_property_governorate ON properties_property(governorate);
CREATE INDEX idx_property_type ON properties_property(property_type);
CREATE INDEX idx_property_price ON properties_property(price);
CREATE INDEX idx_property_created ON properties_property(created_at);

-- تحليل الجداول
ANALYZE properties_property;
```

### تحسينات Django

```python
# settings.py

# Database Connection Pooling
DATABASES = {
    'default': {
        # ...
        'CONN_MAX_AGE': 600,  # 10 minutes
    }
}

# Template Caching
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'OPTIONS': {
            'loaders': [
                ('django.template.loaders.cached.Loader', [
                    'django.template.loaders.filesystem.Loader',
                    'django.template.loaders.app_directories.Loader',
                ]),
            ],
        },
    },
]

# Session Backend
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
```

---

## 🌐 CDN (اختياري)

### Cloudflare

1. أضف موقعك إلى Cloudflare
2. غيّر الـ DNS
3. فعّل SSL/TLS
4. فعّل Page Rules للتحكم في الـ Cache

### AWS CloudFront

```python
# settings.py
AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'
STATIC_URL = f'https://{AWS_CLOUDFRONT_DOMAIN}/static/'
MEDIA_URL = f'https://{AWS_CLOUDFRONT_DOMAIN}/media/'
```

---

## ✅ قائمة التحقق قبل النشر | Pre-Deployment Checklist

- [ ] تم تغيير SECRET_KEY
- [ ] DEBUG = False
- [ ] تم إعداد ALLOWED_HOSTS
- [ ] تم إعداد قاعدة البيانات للإنتاج
- [ ] تم إعداد Redis
- [ ] تم جمع الملفات الثابتة
- [ ] تم تطبيق جميع الترحيلات
- [ ] تم اختبار جميع الميزات
- [ ] تم إعداد النسخ الاحتياطي التلقائي
- [ ] تم إعداد SSL/HTTPS
- [ ] تم إعداد المراقبة والسجلات
- [ ] تم إعداد Firewall
- [ ] تم اختبار الأداء

---

## 📞 المساعدة | Support

عند مواجهة مشاكل:

1. تحقق من السجلات (Logs)
```bash
tail -f /var/log/moq/error.log
```

2. تشخيص Django
```bash
python manage.py check --deploy
```

3. اتصل بالدعم الفني

---

## 📚 موارد إضافية | Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)
- [Nginx Documentation](https://nginx.org/en/docs/)

---

<div align="center">

**✨ نتمنى لك تجربة نشر ناجحة! ✨**

</div>
