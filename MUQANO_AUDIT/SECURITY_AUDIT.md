# SECURITY_AUDIT

## الحالة
لم يبدأ الفحص التفصيلي بعد.

## نطاق الفحص
- `settings.py`: DEBUG, SECRET_KEY, ALLOWED_HOSTS, CSRF, SESSION, SECURE_* flags.
- المصادقة: login throttling, password reset, session fixation, JWT في FLMA.
- رفع الملفات: validators, allowed extensions, size limits, media serving.
- API: DRF permissions, throttling, CORS.
- قوالب: XSS عبر `|safe`, `autoescape off`, inline JS.
- صلاحيات: medical PHI logging موجود؛ يحتاج تدقيق وصول.

## ملاحظات أولية
- توجد تقارير أمنية قديمة كثيرة في الجذر؛ يجب التحقق من آخر حالة فعلية لا الاكتفاء بالتقارير.
- `medical` لديه `MedicalAuditLog` و`log_medical_access` ويجب التأكد من تغطية كل views الحساسة.

## الخطوة التالية
فحص `settings.py`, `urls.py`, middleware, auth backends, file upload fields, DRF settings.
