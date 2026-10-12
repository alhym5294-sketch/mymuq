# ⚡ البداية السريعة - Quick Start

## 🚀 ابدأ في 5 دقائق

---

## الخطوة 1️⃣: التثبيت

```bash
# استنسخ المشروع
git clone <repository-url>
cd moq-main

# أنشئ بيئة افتراضية
python -m venv venv

# فعّل البيئة الافتراضية
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# ثبّت المتطلبات
pip install -r requirements.txt
```

## الخطوة 2️⃣: قاعدة البيانات

```bash
# قم بتطبيق الترحيلات
python manage.py migrate

# أنشئ مستخدم admin
python manage.py createsuperuser
```

## الخطوة 3️⃣: التشغيل

```bash
# شغّل السيرفر
python manage.py runserver
```

✅ افتح المتصفح على: http://localhost:8000

---

## 🎯 الميزات الجديدة

### استخدم البحث الذكي

```python
from properties.advanced_search_engine import SmartSearchEngine

# بحث بسيط
engine = SmartSearchEngine("شقة في بغداد 3 غرف")
properties = engine.search()
```

### احصل على تحليلات عقار

```python
from properties.property_analytics import PropertyAnalytics

analytics = PropertyAnalytics(property)
score = analytics.get_property_score()  # 0-100
```

### استخدم الـ API

```javascript
// البحث عن عقارات
fetch('/api/v1/properties/')
  .then(r => r.json())
  .then(data => console.log(data));
```

---

## 📝 الصفحات المهمة

- 🏠 **الرئيسية**: http://localhost:8000/
- 🔍 **البحث المتقدم**: http://localhost:8000/properties/modern/
- 👔 **لوحة التحكم**: http://localhost:8000/dashboard/
- 👨‍💼 **Admin**: http://localhost:8000/admin/
- 📊 **API**: http://localhost:8000/api/v1/

---

## 🧪 اختبر الميزات الجديدة

```bash
# تشغيل جميع الاختبارات
python manage.py test properties.test_modern_features

# اختبار محدد
python manage.py test properties.test_modern_features.PropertyAnalyticsTestCase
```

---

## 📚 وثائق إضافية

- [دليل الميزات الكامل](PROPERTY_SYSTEM_ENHANCEMENTS.md)
- [دليل النشر](DEPLOYMENT_GUIDE.md)
- [سجل التغييرات](CHANGELOG.md)
- [README الكامل](PROPERTY_README.md)

---

## 💡 نصائح سريعة

### 1. إنشاء عقار سريع

```python
from properties.models import Property
from decimal import Decimal

Property.objects.create(
    title="شقة للبيع",
    description="شقة جميلة",
    property_type="apartment",
    governorate="baghdad",
    price=Decimal("80000000"),
    area=Decimal("120"),
    rooms=3,
    bathrooms=2,
    status="published"
)
```

### 2. البحث بـ NLP

```python
# الإنجليزية يفهم العربية الطبيعية
engine = SmartSearchEngine("شقة في الكرادة أقل من 100 مليون 3 غرف")
results = engine.search()
```

### 3. مقارنة عقارات

```python
from properties.property_analytics import PropertyComparisonEngine

comparison = PropertyComparisonEngine.compare_properties([1, 2, 3, 4])
print(comparison['properties'])
```

---

## 🆘 حل المشاكل الشائعة

### مشكلة: ModuleNotFoundError

```bash
# الحل: تأكد من تثبيت المتطلبات
pip install -r requirements.txt
```

### مشكلة: Database Error

```bash
# الحل: قم بتطبيق الترحيلات
python manage.py migrate
```

### مشكلة: Static Files لا تعمل

```bash
# الحل: اجمع الملفات الثابتة
python manage.py collectstatic
```

---

## 📞 المساعدة

واجهت مشكلة؟

1. تحقق من [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
2. ابحث في [GitHub Issues](https://github.com/...)
3. تواصل مع الدعم: support@moqplatform.com

---

<div align="center">

**🎉 مبروك! أنت الآن جاهز للبدء 🎉**

</div>
