# منصة دلال (Dalal) — 프로젝트 مدموج

## التشغيل

```bash
cd "moq-main (3)/moq-main"
.venv313/Scripts/python.exe manage.py runserver
.venv313/Scripts/python.exe manage.py check
.venv313/Scripts/python.exe manage.py migrate
```

- على هذا الجهاز: Python 3.13، venv عامل في `.venv313/` (أُنشئ 2026-12-15)
- مجلدات `venv/` و`.venv/` و`.venv_check/` مكسورة — تشير إلى `C:\Python314` غير الموجود محلياً؛ أنشئت على جهاز آخر (E:\vv)\)
- قاعدة البيانات: `db.sqlite3` (SQLite محلي)
- `manage.py check` يمر بنجاح؛ كل الـmigrations مطبقة

## بنية الأنظمة المدمجة

| النظام | بادئة URL | الملاحظات |
|---|---|---|
| العقارات/المنصة الرئيسية | `/` | تطبيق `properties` + باقي التطبيقات |
| Gym (IRAQ GYM) | `/gym/` | accounts, users, coaches, admin_panel, inventory, documentation |
| المدارس المتقدم (SCHOOL_SYS) | `/schoolx/` | حزمة `schoolx` (14 تطبيقاً، labels `sx_*`) |
| TOX ERP | `/erp/` | تطبيق `erp` + واجهة `erp_frontend/` |
| منصة المستقبل (Fiers) | `/fiers/` | موقع ثابت `fiers_frontend/` عبر `dalal_project/site_views.py` |
| الأنشطة الجامعية | `/university-activities/` | من bro/student_activities |
| FLMA (أفلام ومسلسلات) | `/flma/` + `/flma/api/` | `flma_movies` (نماذج) + `flma_api` (DRF) + `flma_frontend/` (صفحة ثابتة) |
| Medical / Cinema / School / Salons / Products | مساراتها | موجودة مسبقاً |

### medical (النظام الطبي)
- بادئة URL: `/medical/` — ~50 route في `medical/urls.py`، قوالب في `templates/medical/`
- مستخدمو medical هم `accounts.User` نفسه (ليس `auth.User` ولا `sx_accounts.User`)
- أدوار: `MedicalStaffProfile.role` (nurse/receptionist/lab_tech/radiology_tech/pharmacist/accountant/admin/other) + `_is_medical_staff()` في views.py
- `MedicalAuditLog` يسجل كل وصول PHI — `log_medical_access(request, action, model, obj, patient, details)`
- ملاحظة أداء: `manage.py test` بطيء جداً (~ساعات) لأن بناء test DB يطبق 427 migration على SQLite — العمليات اليتيمة (`manage.py migrate/test` المقتولة من الـshell تبقى تعمل!) تسبب `database is locked` — اقتلها بـ `wmic process ... commandline` قبل migrate
- `users.urls` مركّب فقط تحت `/gym/trainee/` — لا تستخدم مسارات `/users/` المباشرة في القوالب

## نقاط مهمة للدمج

### schoolx (نظام المدارس)
- نماذج المستخدم: `sx_accounts.User` (منفصل عن `auth.User`) — `AUTH_USER_MODEL` يبقى `auth.User`
- `schoolx/accounts/backends.py::SchoolxBackend` يصادق بـ`email=` فقط
- الجلسة: مفتاح `sx_user_id` في session عبر `SchoolxUserMiddleware` — يعمل داخل `/schoolx/` فقط
- `SCHOOLX_URL_PREFIX='/schoolx'` و`SCHOOLX_FRONTEND_ROOT=BASE_DIR/'schoolx_frontend'` في settings
- الـfrontend JS يعيد كتابة `/api/` → `/schoolx/api/` تلقائياً في `js/core/api.js`
- DB tables: `accounts_user` أُعيدت تسميتها `sx_accounts_user` لتجنب التعارض
- `SchoolxBackend` مسجّل في `AUTHENTICATION_BACKENDS` (كان مفقوداً — بدونه لا يعمل تسجيل دخول schoolx إطلاقاً)
- المهام غير المتزامنة: `schoolx/comms/tasks.py` تحتاج celery worker
- ملاحظة: إذا فُقدت جداول schoolx (django_migrations تطالب applied والجداول غائبة) — احذف سجلات `sx_*` من django_migrations ثم `manage.py migrate`

### erp (TOX)
- `ERP_FRONTEND_ROOT=erp_frontend/` — الواجهة والـassets تُقدَّم تحت `/erp/`
- `desktop_config.py` منسوخ في الجذر — يقرأ `config/desktop-settings*.json`
- middleware المدموج: `BackendDebugLoggingMiddleware` فقط (الباقي خاص بالوضع المكتبي)

### Fiers
- `dalal_project/site_views.py::fiers_file` — خادم ملفات ثابت مع حماية `../`

### flma (FLMA — أفلام ومسلسلات)
- أُعيد بناؤه من الصفر (2026-12-15): كود `movies`/`users` الأصلي كان مفقوداً — النماذج استُعيدت من `flma/db.sqlite3` schema + `flma/api/{views,serializers}.py`
- `flma_movies/models.py` — 16 نموذجاً (Movie, Series, Season, Episode, Genre, Review, Favorite, WatchHistory, Notification, Comment, CommentLike, WatchRoom, RoomParticipant, Subtitle, Playlist, PlaylistItem) — كل FK للمستخدم على `settings.AUTH_USER_MODEL` (auth.User)
- `flma_api/` — نسخة مكيّفة من `flma/api/` مع تعديل `movies.models` → `flma_movies.models`؛ `avatar` في UserSerializer أصبح SerializerMethodField لأن auth.User بلا avatar
- JWT: `djangorestframework-simplejwt` في INSTALLED_APPS + `JWTAuthentication` مضاف لـ DEFAULT_AUTHENTICATION_CLASSES + إعداد `SIMPLE_JWT` في settings
- البيانات مستوردة من `flma/db.sqlite3` عبر `_import_flma_data.py` (5 أفلام، 3 مسلسلات، 8 تصنيفات — لا بيانات مستخدمين)
- `flma_frontend/index.html` — صفحة واحدة RTL تستهلك `/flma/api/`، تُقدَّم عبر `site_views.flma_file`
- `flma-mobile/` — تطبيق Expo/React Native (expo-router) بهيكل أساسي: شاشات home/movies/series/تفاصيل/دخول JWT في `src/app/` + عميل API في `src/lib/api.ts` (يشتق عنوان الخادم تلقائياً من hostUri على المنفذ 8765، أو `EXPO_PUBLIC_API_URL`/`extra.apiUrl`). يتطلب Node.js للتشغيل (`npm install && npx expo start`) — غير مثبت على هذا الجهاز حالياً

## متطلبات إضافية عن الأصل

`requirements.txt` تتضمن: `numpy`, `pandas`, `scikit-learn` (تحليلات schoolx)، `djangorestframework-simplejwt` (FLMA)، `celery`, `redis`

## حسابات اختبار

- `admin@schoolx.local` / `Test@12345` — حساب superuser لـschoolx (للتطوير فقط، احذفه قبل الإنتاج)

## ملفات مرجعية

- `PROJECT_MERGE_COMPLETION_REPORT.md` و`PROJECT_COMPARISON_REPORT.md` في `moq-main (3)/` — تقارير دمج سابقة

## توحيد الهوية البصرية (Dalal Chrome) — 2026-12-20

- المصدر الوحيد: `templates/dalal/_navbar.html` + `_footer.html` + `_chrome_js.html` (مستخرجة من `properties/base.html`)
- `properties/base.html` وكل القواعد (`templates/base.html` النادي، `medical/base.html`، `school/base.html`، `admin_panel/base.html`) + 49 قالباً مستقلاً تستدعيها عبر `{% include %}`
- الواجهات الثابتة (schoolx_frontend، erp_frontend، fiers_frontend، flma_frontend) تُحقن عند التقديم في `dalal_project/site_views.py::inject_dalal_chrome` و`schoolx/common/views.py::frontend_page` — الملفات على القرص لا تُعدَّل
- endpoint للمقاطع: `/chrome/header|footer|js/` (`dalal_project.site_views.chrome_part`)
- `static/dalal-chrome/chrome.js` يجلب المقاطع ويحقنها في الصفحات الثابتة
- روابط `{% url %}` في الـpartials استُبدلت بمسارات حرفية — أسماء `home`/`login`/`logout` مكررة عبر urlconfs غير المسماة (university_activities، accounts، school) فتفوز الأحدث في الترتيب
- ملاحظة: الصفحات المستقلة تُحقن أيضاً بـCSS دلال في `<head>` قبل `</head>`
