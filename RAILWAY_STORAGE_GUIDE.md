# دليل تخزين الملفات على Railway

## المشكلة الحالية
الملفات المخزنة في `/data/media` في Railway يمكن أن تُحذف عند إعادة النشر أو تغيير البيئة.

## الحلول المقترحة

### الخيار 1: Cloudflare R2 (موصى به - مجاني)

**المميزات:**
- ✅ مساحة تخزين غير محدودة
- ✅ 10GB مجاني للتحميلات الشهرية
- ✅ غير قابل للحذف
- ✅ سريع وعمومي
- ✅ مجاني 100% للاستخدام الشخصي

**الخطوات:**

1. **إنشاء حساب Cloudflare R2:**
   - اذهب إلى https://dash.cloudflare.com/
   - أنشئ حساب جديد (مجاني)
   - فعل R2 في إعدادات الحساب

2. **إنشاء Bucket:**
   - من لوحة التحكم، اختر R2
   - انقر "Create Bucket"
   - اختر اسم مثل `dalal-media`
   - اختر المنطقة القريبة من العراق (مثلاً: Europe West)

3. **إنشاء API Token:**
   - اذهب إلى "Manage R2 API Tokens"
   - انقر "Create API Token"
   - حدد الصلاحيات: Object Read & Write
   - انسخ Access Key ID و Secret Access Key

4. **تكوين Railway:**
   أضف هذه المتغيرات البيئية في Railway:

   ```
   AWS_ACCESS_KEY_ID=<your_access_key>
   AWS_SECRET_ACCESS_KEY=<your_secret_key>
   AWS_STORAGE_BUCKET_NAME=dalal-media
   AWS_S3_ENDPOINT_URL=https://<account_id>.r2.cloudflarestorage.com
   AWS_S3_REGION_NAME=auto
   AWS_S3_CUSTOM_DOMAIN=media.dalal.iq  # اختياري - نطاق مخصص
   ```

5. **تثبيت boto3:**
   أضف إلى `requirements.txt`:
   ```
   boto3>=1.26.0
   ```

### الخيار 2: AWS S3 (مدفوع)

**المميزات:**
- ✅ موثوقية عالية
- ✅ إدماج مع AWS
- ❌ تكلفة شهريه

**التكوين:**
```
AWS_ACCESS_KEY_ID=<your_aws_key>
AWS_SECRET_ACCESS_KEY=<your_aws_secret>
AWS_STORAGE_BUCKET_NAME=dalal-media
AWS_S3_REGION_NAME=us-east-1
```

### الخيار 3: DigitalOcean Spaces (مدفوع)

**المميزات:**
- ✅ أرخص من AWS
- ✅ سهل الاستخدام
- ❌ غير مجاني

**التكوين:**
```
AWS_ACCESS_KEY_ID=<your_spaces_key>
AWS_SECRET_ACCESS_KEY=<your_spaces_secret>
AWS_STORAGE_BUCKET_NAME=dalal-media
AWS_S3_ENDPOINT_URL=https://nyc3.digitaloceanspaces.com
AWS_S3_REGION_NAME=nyc3
```

## تحسينات إضافية

### 1. ضغط الصور تلقائياً
أضف إلى `settings.py`:
```python
IMAGE_MAX_WIDTH = 1920
IMAGE_MAX_HEIGHT = 1080
IMAGE_QUALITY = 85
IMAGE_ENABLE_WEBP = True
```

### 2. ضغط الفيديوهات
أضف إلى `settings.py`:
```python
VIDEO_MAX_SIZE_MB = 100
VIDEO_MAX_DURATION_SECONDS = 600
VIDEO_ENABLE_COMPRESSION = True
```

### 3. إنشاء Thumbnails
أضف إلى `settings.py`:
```python
IMAGE_ENABLE_THUMBNAILS = True
IMAGE_THUMBNAIL_SIZE = (300, 300)
```

## التحقق من التكوين

للتأكد من أن التخزين يعمل بشكل صحيح:

```python
# في Django shell
from django.core.files.storage import default_storage
print(default_storage.__class__.__name__)  # يجب أن يعرض S3Storage
```

## النسخ الاحتياطي

للنسخ الاحتياطي التلقائي، أضف إلى `settings.py`:
```python
BACKUP_STORAGE_BACKEND = 's3'
BACKUP_RETENTION_DAYS = 30
BACKUP_RETENTION_WEEKLY = 4
BACKUP_RETENTION_MONTHLY = 3
```

## التوصية النهائية

**استخدم Cloudflare R2** لأنه:
- مجاني تماماً
- مساحة غير محدودة
- سريع وعالمي
- سهل التكوين
- موثوق للغاية
