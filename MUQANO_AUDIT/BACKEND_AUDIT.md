# BACKEND_AUDIT

## الحالة
لم يبدأ الفحص التفصيلي بعد. هذه النسخة الأولية تحدد نطاق الفحص المطلوب.

## نقاط الفحص المطلوبة
- `manage.py check` و`migrate --check` على بيئة Python عاملة.
- مراجعة `INSTALLED_APPS` والـurlconfs للأنظمة المدمجة.
- مراجعة views APIs الخاصة بـproperties, medical, school, schoolx, gym, salons, products, cinema, flma, university_activities, erp, fiers.
- التحقق من duplicate URL names التي سببت سابقاً التباساً في chrome.
- مراجعة serializers/auth للواجهات API وJWT في `flma_api`.
- مراجعة المهام غير المتزامنة `schoolx/comms/tasks.py` وCelery/Redis.

## ملاحظات معروفة من AGENTS.md
- `AUTH_USER_MODEL` يبقى `auth.User`؛ schoolx يستخدم `sx_accounts.User` منفصل.
- `SchoolxBackend` يجب أن يبقى مسجلاً في `AUTHENTICATION_BACKENDS`.
- `manage.py test` بطيء جداً بسبب 427 migration على SQLite؛ العمليات اليتيمة قد تسبب `database is locked`.
- `users.urls` مركّب تحت `/gym/trainee/` فقط.

## الخطوة التالية
تشغيل فحوصات Django الأساسية وتوثيق الأخطاء/التحذيرات قبل أي refactor.
