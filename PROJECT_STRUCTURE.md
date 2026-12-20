# 🏗️ مخطط هيكلي لمشروع دلال (Dalal)

## 📁 البنية الرئيسية للمشروع

```
dalal_project/                      # المشروع الرئيسي Django
├── dalal_project/               # إعدادات المشروع
│   ├── __init__.py
│   ├── settings.py              # إعدادات المشروع الرئيسية
│   ├── urls.py                  # إعدادات الروابط الرئيسية
│   ├── wsgi.py                  # WSGI configuration
│   └── asgi.py                  # ASGI configuration
│
├── properties/                  # تطبيق العقارات (Core)
│   ├── __init__.py
│   ├── models.py                # نماذج العقارات
│   ├── views.py                 # Views للعقارات
│   ├── urls.py                  # روابط العقارات
│   ├── admin.py                 # Django Admin للعقارات
│   ├── forms.py                 # نماذج العقارات
│   ├── apps.py                  # Application config
│   ├── migrations/              # Migrations للعقارات
│   └── templates/properties/    # قوالب العقارات
│       ├── home.html            # الصفحة الرئيسية
│       ├── base.html            # القالب الأساسي
│       ├── login.html           # تسجيل الدخول
│       └── ...
│
├── school/                      # 🏫 تطبيق نظام إدارة المدارس
│   ├── __init__.py
│   ├── models.py                # نماذج المدرسة
│   ├── views.py                 # Views المدرسة
│   ├── urls.py                  # روابط المدرسة
│   ├── admin.py                 # Django Admin للمدرسة
│   ├── forms.py                 # نماذج المدرسة
│   ├── apps.py                  # Application config
│   ├── migrations/              # Migrations المدرسة
│   │   └── 0001_initial.py     # Migration الأولي
│   ├── templates/school/        # قوالب المدرسة
│   │   ├── login.html           # تسجيل الدخول
│   │   ├── dashboard.html       # لوحة التحكم
│   │   ├── students.html        # إدارة الطلاب
│   │   ├── teachers.html        # إدارة المعلمين
│   │   ├── classes.html         # إدارة الفصول
│   │   ├── subjects.html        # إدارة المواد
│   │   ├── attendance.html      # الحضور والغياب
│   │   ├── grades.html          # الدرجات والنتائج
│   │   ├── schedule.html        # الجدول الدراسي
│   │   ├── finance.html         # الرسوم المالية
│   │   ├── reports.html         # التقارير
│   │   ├── settings.html        # الإعدادات
│   │   ├── homework.html        # الواجبات المنزلية
│   │   ├── exams.html           # الامتحانات
│   │   ├── certificates.html    # الشهادات
│   │   ├── messages.html        # الرسائل
│   │   ├── activities.html      # الأنشطة اللاصفية
│   │   ├── library.html         # المكتبة
│   │   ├── create_teacher.html  # إنشاء حساب معلم
│   │   └── super_admin.html     # لوحة سوبر أدمن
│   └── static/school/           # Static files المدرسة
│       ├── css/                  # Stylesheets
│       │   ├── main.css
│       │   ├── core/
│       │   ├── components/
│       │   ├── layout/
│       │   └── pages/
│       └── js/                   # JavaScript
│           ├── core/
│           ├── components/
│           └── pages/
│
├── salons/                      # 💇 تطبيق صالونات التجميل
│   ├── __init__.py
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── forms.py
│   ├── apps.py
│   ├── migrations/
│   └── templates/salons/
│
├── products/                    # 🏪 تطبيق المتاجر والمنتجات
│   ├── __init__.py
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── forms.py
│   ├── apps.py
│   └── migrations/
│
├── gym/                         # 🏋️ تطبيق النوادي الرياضية
│   ├── accounts/                 # حسابات النوادي
│   │   ├── models.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── users/                    # مستخدمي النوادي
│   ├── coaches/                  # المدربين
│   ├── admin_panel/              # لوحة إدارة النوادي
│   ├── inventory/                # المخزون
│   └── ...
│
├── university_activities/       # 🎓 تطبيق النشاطات الجامعية
│   ├── __init__.py
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── ...
│
├── cinema/                      # 🎬 تطبيق السينما والموسيقى
│   ├── __init__.py
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── medical/                     # 🏥 تطبيق النظام الطبي
│   ├── __init__.py
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── static/                      # Static files العامة
│   ├── css/                      # Stylesheets
│   │   ├── style.css
│   │   ├── dalal-theme.css
│   │   ├── enhanced-home.css
│   │   ├── enhanced-footer.css
│   │   ├── mobile.css
│   │   ├── theme-switcher.css
│   │   └── ...
│   ├── js/                       # JavaScript
│   │   ├── app.js
│   │   ├── enhanced-home.js
│   │   ├── enhanced-footer.js
│   │   ├── theme-switcher.js
│   │   └── ...
│   ├── images/                   # الصور
│   └── assets/                   # الموارد الثابتة
│
├── templates/                   # القوالب العامة
│   ├── properties/              # قوالب العقارات
│   ├── salons/                  # قوالب الصالونات
│   └── ...
│
├── media/                       # الملفات المرفوعة
│   ├── images/
│   ├── documents/
│   └── ...
│
├── db.sqlite3                   # قاعدة البيانات SQLite
├── manage.py                    # Django management script
├── requirements.txt              # Python dependencies
├── .env                         # Environment variables
├── .env.example                 # Environment variables template
└── ...
```

## 🎯 التطبيقات الرئيسية (Apps)

### 1. **properties** - العقارات
- إدارة العقارات داخل وخارج العراق
- البحث والتصفية
- إدارة الوسطاء (الدلالين)
- الإعلانات العقارية

### 2. **school** - نظام إدارة المدارس 🏫
- إدارة الطلاب والمعلمين
- الحضور والغياب
- الدرجات والنتائج
- الجدول الدراسي
- الرسوم المالية
- الواجبات والامتحانات
- الشهادات
- الرسائل
- الأنشطة اللاصفية
- المكتبة
- التقارير
- سوبر أدمن المدارس

### 3. **salons** - صالونات التجميل 💇
- إدارة الصالونات
- الحجز والمواعيد
- خدمات التجميل

### 4. **products** - المتاجر والمنتجات 🏪
- إدارة المتاجر
- عرض المنتجات
- نظام الطلبات

### 5. **gym** - النوادي الرياضية 🏋️
- إدارة الأعضاء
- المدربين
- الجدول التدريبي
- المخزون

### 6. **university_activities** - النشاطات الجامعية 🎓
- إدارة النشاطات
- الطلاب
- الفعاليات

### 7. **cinema** - السينما والموسيقى 🎬
- إدارة الأفلام
- الحجز
- العروض

### 8. **medical** - النظام الطبي 🏥
- إدارة العيادات
- المواعيد
- الخدمات الطبية

## 🔗 الروابط الرئيسية

### الروابط العامة:
- `/` - الصفحة الرئيسية
- `/login/` - تسجيل الدخول الرئيسي
- `/admin-panel/` - لوحة الإدارة
- `/admin/` - Django Admin

### روابط العقارات:
- `/category/inside-iraq/` - عقارات داخل العراق
- `/category/outside-iraq/` - عقارات خارج العراق
- `/map/` - الخريطة التفاعلية

### روابط الخدمات:
- `/salons/list/` - صالونات التجميل
- `/gym/login/` - النوادي الرياضية
- `/school/login/` - نظام إدارة المدارس
- `/school/super-admin/` - سوبر أدمن المدارس
- `/university-activities/login` - النشاطات الجامعية
- `/cinema/` - السينما والموسيقى
- `/medical/` - النظام الطبي

## 👤 نظام المستخدمين

### المستخدمون الرئيسيون:
- **Superuser (admin/admin123):** وصول كامل للنظام
- **School User (muqe/12345):** سوبر أدمن المدارس
- **Teachers:** حسابات المعلمين
- **Students:** حسابات الطلاب
- **Regular Users:** مستخدمون عاديون

## 🗄️ قاعدة البيانات

### النماذج الرئيسية:
- **Property:** العقارات
- **SchoolUser:** مستخدمي المدرسة
- **TeacherProfile:** ملفات المعلمين
- **StudentProfile:** ملفات الطلاب
- **Subject:** المواد الدراسية
- **ClassRoom:** الفصول الدراسية

## 🎨 الموارد الثابتة

### CSS:
- `dalal-theme.css` - الثيم الرئيسي
- `enhanced-home.css` - تحسينات الصفحة الرئيسية
- `enhanced-footer.css` - تحسينات الفوتر
- `mobile.css` - تنسيقات الموبايل
- `theme-switcher.css` - تبديل الثيمات

### JavaScript:
- `app.js` - التطبيق الرئيسي
- `enhanced-home.js` - تحسينات الصفحة الرئيسية
- `enhanced-footer.js` - تحسينات الفوتر
- `theme-switcher.js` - تبديل الثيمات

## 📊 نظام المدرسة - البنية التفصيلية

### المكونات:
1. **Authentication:**
   - تسجيل الدخول: `/school/login/`
   - تسجيل الخروج: `/school/auth/logout/`

2. **Dashboard:**
   - لوحة التحكم: `/school/dashboard/`
   - إحصائيات شاملة

3. **Student Management:**
   - إدارة الطلاب: `/school/students/`
   - إنشاء وحذف وتعديل

4. **Teacher Management:**
   - إدارة المعلمين: `/school/teachers/`
   - إنشاء حساب معلم: `/school/create-teacher/`

5. **Academic:**
   - الفصول: `/school/classes/`
   - المواد: `/school/subjects/`
   - الحضور: `/school/attendance/`
   - الدرجات: `/school/grades/`
   - الجدول: `/school/schedule/`

6. **Administrative:**
   - الرسوم: `/school/finance/`
   - التقارير: `/school/reports/`
   - الإعدادات: `/school/settings/`

7. **Educational:**
   - الواجبات: `/school/homework/`
   - الامتحانات: `/school/exams/`
   - الشهادات: `/school/certificates/`

8. **Communication:**
   - الرسائل: `/school/messages/`
   - الأنشطة: `/school/activities/`
   - المكتبة: `/school/library/`

9. **Super Admin:**
   - إدارة المدارس: `/school/super-admin/`
   - إنشاء مدرسة: `/school/create-school/`

## 🔐 الأمان والصلاحيات

### المستويات:
- **Superuser:** وصول كامل للنظام
- **School Admin:** إدارة المدرسة
- **Teacher:** إدارة الفصول والمواد
- **Student:** عرض المعلومات فقط

## 📝 الملفات التكوينية

### Environment Variables:
- `.env` - متغيرات البيئة الحالية
- `.env.example` - نموذج متغيرات البيئة
- `.env.production` - متغيرات البيئة للإنتاج

### إعدادات Django:
- `settings.py` - الإعدادات الرئيسية
- `urls.py` - إعدادات الروابط
- `wsgi.py` - WSGI configuration
- `asgi.py` - ASGI configuration

## 🚀 كيفية التشغيل

### تشغيل السيرفر:
```bash
python manage.py runserver 8000
# أو
python manage.py runserver 8080
```

### إنشاء مستخدم جديد:
```bash
python manage.py createsuperuser
```

### تشغيل Migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

### جمع Static Files:
```bash
python manage.py collectstatic
```

## 📱 التوافقية

### المتصفحات:
- Chrome
- Firefox
- Safari
- Edge

### الأجهزة:
- Desktop
- Tablet
- Mobile (responsive design)

## 🌐 اللغات

- اللغة الرئيسية: العربية (Arabic)
- RTL Support: نعم
- Multi-language: قيد التطوير

## 🎨 الثيمات

- أبيض (White)
- أسود (Dark)
- بنفسجي (Purple)
- أزرق غامق (Dark Blue)

## 📊 نظام التقارير

### تقارير المدرسة:
- تقارير الطلاب
- تقارير المعلمين
- تقارير الحضور
- تقارير الدرجات
- تقارير المالية
- تقارير الأداء

## 🔧 التطوير المستقبلي

### خطط التطوير:
- نظام الإشعارات
- تحسين الذكاء الاصطناعي
- تطبيق موبايل
- نظام الدفع الإلكتروني
- تكامل مع أنظمة خارجية

---

**تاريخ التحديث:** 2026-10-29
**الإصدار:** 1.0.0
**الحالة:** قيد التطوير
