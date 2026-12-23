# DATABASE_AUDIT

## الحالة
لم يبدأ الفحص التفصيلي بعد.

## نطاق الفحص
- جداول وindexes للأنظمة المدمجة.
- العلاقات بين `auth.User` و`accounts.User` و`sx_accounts.User`.
- جداول العقارات/الطلبات/الحجوزات/المحادثات/الإشعارات.
- migrations المعلقة أو drift.
- البيانات المكررة/الناقصة في cities, categories, site settings, brokers.
- قيود الإحداثيات الجغرافية للخرائط.

## تحذيرات
- المشروع يملك تاريخاً طويلاً من migrations وتعديلات يدوية؛ أي تنظيف بيانات يجب أن يكون scripted ومراجعاً.
- لا يتم حذف/تعديل بيانات إنتاجية بدون نسخة احتياطية وتأكيد.

## الخطوة التالية
إنشاء inventory للنماذج والـmigrations ثم فحص `manage.py showmigrations` و`dbshell`/`sqlite3` counts للجداول الأساسية.
