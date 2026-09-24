# دليل تشغيل الاختبارات الشامل - Comprehensive Test Running Guide
## مشروع دلال - منصة العقارات العراقية

### 📊 أنواع الاختبارات في المشروع

المشروع يحتوي على ثلاثة أنواع من الاختبارات:

1. **Django TestCase Tests** (تم توحيدها)
2. **AI Custom Harness Tests** (تشغيل مباشر)
3. **Integration/End-to-End Tests** (مختلفة)

---

## 1. Test Architecture Update (تم تحديث بنية الاختبارات)

### **الإصلاحات المنجزة:**
- ✅ **توحيد test classes:** جميع classes في `ai_advanced_tests.py` الآن ترث من `TestCase`
- ✅ **Unified Test Runner:** إنشاء `run_all_tests.py` لتشغيل جميع الاختبارات
- ✅ **标准化 Architecture:** Django tests تستخدم `TestCase`، custom tests تستخدم Python functions

### **حالة الملفات:**
- `ai_advanced_tests.py` - ✅ تم إصلاح (15 classes الآن تستخدم TestCase)
- `ai_assistant_tests.py` - ✅ تستخدم TestCase بالفعل
- `tests_core.py` - ✅ تستخدم TestCase بالفعل
- `ai_simple_test.py` - ⚠️ تستخدم functions (مقبول لـ integration tests)
- `ai_autonomous_tests.py` - ⚠️ تستخدم functions (مقبول لـ integration tests)

---

## 2. Unified Test Runner (مشغل الاختبارات الموحد)

### **الملف الجديد:**
- `run_all_tests.py` - مشغل موحد لجميع الاختبارات

### **طريقة التشغيل:**

#### **تشغيل جميع الاختبارات (Django + Custom):**
```bash
python run_all_tests.py all
```

#### **تشغيل Django tests فقط:**
```bash
python run_all_tests.py django
```

#### **تشغيل Custom AI tests فقط:**
```bash
python run_all_tests.py custom
```

### **المميزات:**
- ✅ تشغيل Django tests مع `--keepdb` للسرعة
- ✅ تشغيل custom AI integration tests تلقائياً
- ✅ reporting شامل للنتائج
- ✅ timeout handling
- ✅ error logging مفصل

---

## 3. Django TestCase Tests

### **الملفات:**
- `properties/tests_core.py` - 15 test classes
- `properties/tests_messenger_attachments.py` - 1 test class
- `properties/tests_subscriptions.py` - 7 test classes
- `properties/tests_ai_smart_assistant.py` - 7 test classes
- `properties/ai_assistant_tests.py` - 6 test classes
- `properties/ai_production_tests.py` - multiple test classes

### **طريقة التشغيل:**

#### **تشغيل جميع Django tests:**
```bash
python manage.py test
```

#### **تشغيل Django tests مع keepdb (أسرع):**
```bash
python manage.py test --keepdb
```

#### **تشغيل tests_core فقط:**
```bash
python manage.py test properties.tests_core
```

#### **تشغيل test class محدد:**
```bash
python manage.py test properties.tests_core.ViewUtilsTestCase
```

#### **تشغيل test method محدد:**
```bash
python manage.py test properties.tests_core.ViewUtilsTestCase.test_view_utils
```

#### **استخدام run_tests.py script:**
```bash
python run_tests.py
```

---

## 2. AI Custom Harness Tests

### **الملفات:**
- `properties/ai_advanced_tests.py` - 15 test methods
- `properties/ai_autonomous_tests.py` - 10 test functions
- `properties/ai_market_tests.py` - 10 test functions
- `properties/ai_proactive_tests.py` - 8 test functions
- `properties/ai_integration_tests.py` - 5 test functions
- `properties/ai_simple_test.py` - 6 test functions

### **طريقة التشغيل:**

#### **تشغيل ai_advanced_tests.py:**
```bash
cd properties
python ai_advanced_tests.py
```

#### **تشغيل ai_autonomous_tests.py:**
```bash
cd properties
python ai_autonomous_tests.py
```

#### **تشغيل ai_market_tests.py:**
```bash
cd properties
python ai_market_tests.py
```

#### **تشغيل ai_proactive_tests.py:**
```bash
cd properties
python ai_proactive_tests.py
```

#### **تشغيل ai_integration_tests.py:**
```bash
cd properties
python ai_integration_tests.py
```

#### **تشغيل ai_simple_test.py:**
```bash
cd properties
python ai_simple_test.py
```

---

## 4. تشغيل جميع الاختبارات دفعة واحدة

### **Script لتشغيل جميع الاختبارات (القديم):**

```bash
#!/bin/bash

echo "Running Django TestCase Tests..."
python manage.py test --keepdb

echo ""
echo "Running AI Custom Harness Tests..."
cd properties
python ai_advanced_tests.py
python ai_autonomous_tests.py
python ai_market_tests.py
python ai_proactive_tests.py
python ai_integration_tests.py
python ai_simple_test.py
cd ..

echo ""
echo "All tests completed!"
```

### **باستخدام Unified Test Runner (الجديد):**
```bash
python run_all_tests.py all
```

---

## 5. نتائج الاختبارات المتوقعة

---

## 6. نتائج الاختبارات المتوقعة

### **Django TestCase Tests:**
- العدد: 149 tests
- النوع: Django test runner
- الاكتشاف: تلقائي بواسطة Django
- السرعة: بطيء في المرة الأولى (migrations setup)
- السرعة: سريع مع `--keepdb`

### **AI Custom Harness Tests:**
- العدد: 39 tests
- النوع: Custom harness
- الاكتشاف: يدوي (تشغيل مباشر)
- السرعة: سريع (لا يتطلب migrations setup)

---

## 7. ملاحظات هامة

### **Django Test Discovery:**
- Django test runner يكتشف فقط الملفات التي تبدأ بـ `test*.py` أو تنتهي بـ `*_test.py`
- AI test files (`ai_*_tests.py`) لا تُكتشف تلقائياً
- لذلك يجب تشغيلها يدوياً

### **Migration Setup Time:**
- Django tests تتطلب migrations setup في المرة الأولى
- يمكن استخدام `--keepdb` لتجنب ذلك
- AI custom harness tests لا تتطلب migrations setup

### **Cache Backend:**
- المشروع يستخدم LocMemCache في وضع التطوير
- يستخدم Redis في Production (إذا كان متاحاً)
- Rate limiting تم إصلاحه للعمل مع كلا backends

---

## 8. Integration with CI/CD

### **GitHub Actions Example (Updated):**

```yaml
name: Tests

on: [push, pull_request]

jobs:
  unified-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run unified test runner
        run: |
          python run_all_tests.py all
```

---

## 9. Coverage

### **تثبيت Coverage:**
```bash
pip install coverage
```

### **تشغيل Coverage:**
```bash
coverage run --source='.' manage.py test --keepdb
coverage report
coverage html
```

---

## 10. Test Architecture Status

### **قبل الإصلاح:**
- ❌ `ai_advanced_tests.py` يستخدم classes بدون `TestCase`
- ❌ لا يوجد unified test runner
- ❌ test architecture غير موحد
- ❌ لا يمكن تشغيل جميع الاختبارات بسهولة

### **بعد الإصلاح:**
- ✅ جميع classes في `ai_advanced_tests.py` تستخدم `TestCase`
- ✅ إنشاء `run_all_tests.py` كـ unified test runner
- ✅ test architecture موحد وواضح
- ✅ يمكن تشغيل جميع الاختبارات بسهولة

### **حالة كل ملف:**
| الملف | الحالة | النوع |
|-------|-------|------|
| `ai_advanced_tests.py` | ✅ Fixed | Django TestCase |
| `ai_assistant_tests.py` | ✅ Good | Django TestCase |
| `tests_core.py` | ✅ Good | Django TestCase |
| `tests_messenger_attachments.py` | ✅ Good | Django TestCase |
| `tests_subscriptions.py` | ✅ Good | Django TestCase |
| `tests_ai_smart_assistant.py` | ✅ Good | Django TestCase |
| `ai_simple_test.py` | ⚠️ OK | Custom Functions |
| `ai_autonomous_tests.py` | ⚠️ OK | Custom Functions |
| `ai_integration_tests.py` | ⚠️ OK | Custom Functions |
| `ai_market_tests.py` | ⚠️ OK | Custom Functions |
| `ai_proactive_tests.py` | ⚠️ OK | Custom Functions |
| `ai_production_tests.py` | ⚠️ OK | Custom Functions |

### **ملاحظة:**
- Custom functions مقبولة لـ integration tests لأنها لا تحتاج Django database
- Django TestCase هي المعيار لـ database-dependent tests
- Unified test runner يدير كلا النوعين

---

**Generated by Devin AI Agent**
**Date: 2026-09-24**
**Status: UPDATED**
**Type: TEST RUNNING GUIDE**
**Last Update: Test Architecture Unified**