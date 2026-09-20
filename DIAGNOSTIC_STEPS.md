# 🔍 خطوات التشخيص الآمن

## المشكلة
Migration 0248 يسبب restart loop على Railway.

## التشخيص المطلوب

### الخطوة 1: تشغيل Script التشخيصي

```bash
# Option A: Railway CLI (إذا مثبت)
railway run python diagnose_migration.py

# Option B: عبر Railway Shell
# 1. افتح Railway Dashboard
# 2. اذهب إلى Service > Shell
# 3. شغل:
python diagnose_migration.py
```

هذا سيعطينا:
- ✅ آخر 10 migrations مطبقة
- ✅ Pending migrations
- ✅ حالة migration 0248 (applied أو pending)
- ✅ PostgreSQL locks الحالية
- ✅ وجود الجداول الجديدة
- ✅ تحليل عدد العمليات

### الخطوة 2: فحص Logs بدقة

ابحث عن:

```
Applying properties.0248_safe_new_features_final...
```

ثم ابحث عن آخر سطر قبل Restart:
- إذا كان `Create model Hotel...` → توقف عند CreateModel
- إذا كان `Alter field...` → توقف عند AlterField  
- إذا كان `Add index...` → توقف عند AddIndex (المشكلة الأكثر احتمالاً)

### الخطوة 3: حسب النتائج

#### إذا كان 0248 **مطبق** (applied):
```bash
# فقط أعد التشغيل
railway up
```
المشكلة قد تكون في خطوة أخرى (static files, gunicorn start)

#### إذا كان 0248 **pending** والجداول **موجودة**:
```bash
# آمن استخدام --fake
railway run python manage.py migrate properties 0248 --fake
```

#### إذا كان 0248 **pending** والجداول **مفقودة**:
نحتاج **تقسيم Migration** إلى أجزاء:
1. Phase 1: CreateModel only (10 models)
2. Phase 2: CreateModel remaining (24 models)
3. Phase 3: AlterField operations
4. Phase 4: AddIndex operations

### الخطوة 4: فحص Locks

إذا كان هناك locks على الجداول:

```bash
# على Railway Shell
railway run python manage.py shell

# في Django shell:
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'active' AND query LIKE '%ALTER TABLE%';")
```

---

## ⚠️ ما **لا** نفعله الآن:

- ❌ `--fake` بدون معرفة حالة Schema
- ❌ حذف migration 0248
- ❌ تعطيل جميع migrations
- ❌ `flush` أو `reset`

---

## ✅ الإجراء الآمن:

1. شغل `diagnose_migration.py`
2. أرسل النتائج
3. نحلل معاً
4. نقرر الخطوة التالية بناءً على البيانات الفعلية

---

**الهدف:** فهم الوضع الفعلي قبل أي تعديل 🎯
