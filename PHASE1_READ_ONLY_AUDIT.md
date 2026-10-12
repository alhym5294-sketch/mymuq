# المرحلة 1 - فحص READ-ONLY: طلبات وتجديد الاشتراك

## حالة المشروع
⚠️ **حرج**: views.py يحتوي على أخطاء syntax ولا يمكن تشغيل Django للفحص الكامل
- جميع النسخ الاحتياطية لـ views.py تحتوي على أخطاء syntax
- لا يمكن تشغيل `python manage.py check` أو `showmigrations`
- الفحص يتم على الملفات مباشرة

---

## الصفحات المكتشفة

### 1. صفحة طلب تجديد الاشتراك
- **الملف**: `properties/subscription_renewal_request.html`
- **الوصف**: صفحة نموذج طلب تجديد اشتراك
- **المحتوى**:
  - نموذج مع حقول: نوع الاشتراك، خدمات إضافية، عدد العقارات، الأيام، التكلفة التقديرية
  - عرض الاشتراك الحالي
  - حساب تكلفة تقديرية عبر JavaScript
  - أزرار: إرسال طلب التجديد، إلغاء

### 2. صفحة قائمة طلبات التجديد
- **الملف**: `properties/subscription_renewal_requests_list.html`
- **الوصف**: صفحة عرض قائمة طلبات تجديد الاشتراكات
- **المحتوى**:
  - جدول يعرض: الدلال، الخطة، عادي، مميز، الأيام، التكلفة، أنواع العقارات، الحالة، تاريخ الطلب
  - أزرار الموافقة/الرفض للطلبات المعلقة
  - AJAX calls: `/api/subscription-renewal/${requestId}/approve/` و `/api/subscription-renewal/${requestId}/reject/`

---

## URLs (الفحص المحدود)

### properties/urls.py
- **السطر 866**: `path('renewals/dashboard/', views.contract_renewals_dashboard, name='contract_renewals_dashboard')`
  - **ملاحظة**: هذا لعقود التجديد (Contract Renewal) وليس لاشتراكات الوسطاء
  - **الحالة**: **لا حذف** - هذا للعقود، ليس للاشتراكات

- **لم يتم العثور على**:
  - URLs مباشرة لـ `subscription_renewal_request`
  - URLs مباشرة لـ `subscription_renewal_requests_list`
  - هذا يعني أن الصفحات قد لا تكون مرتبطة في URLs أو مرتبطة بطريقة غير مباشرة

---

## Models

### SubscriptionRenewalRequest
- **الملف**: `properties/models.py` السطر 20113
- **الاستخدام المكتشف**:
  - `properties/views.py` - 7 مراجع
  - `properties/tests_subscriptions.py` - 9 مراجع
  - `properties/migrations/0246_subscriptionrenewalrequest_priority.py` - migration
  - `properties/migrations/0274_remove_all_subscriptions.py` - يخطط لحذفه

- **الحقل المكتشف**:
  - broker
  - plan
  - regular_count
  - premium_count
  - days_requested
  - estimated_cost
  - property_types
  - status
  - created_at

- **الحالة**: migration 0274 يخطط لحذفه، لكن لم نتحقق إذا تم التطبيق

---

## Views

### properties/views.py
- **المراجع المكتشفة**: 7 مراجع لـ `SubscriptionRenewalRequest`
- **الأسطر المحتملة على مراجع طلب التجديد**:
  - 9534, 9544, 9552, 9645, 9678, 9694, 9898
- **ملاحظة**: بدون تشغيل Django، لا يمكنني تحديد أسماء الدوال بالضبط

---

## Templates

### properties/dashboard.html
- **المراجع المكتشفة**: 9 مراجع لكلمة "renewal"
- **السطر 22, 27**: قد يكون روابط لصفحات التجديد
- **الحالة**: يحتاج فحص أدق بعد إصلاح views.py

### properties/my_channel.html
- **المراجع المكتشفة**: 1 مرجع
- **الحالة**: يحتاج فحص أدق

### properties/broker_list.html
- **المراجع المكتشفة**: 2 مرجع
- **الحالة**: يحتاج فحص أدق

---

## JavaScript

### subscription_renewal_requests_list.html
- **دوال JavaScript**:
  - `approveRequest(requestId)` - يرسل POST إلى `/api/subscription-renewal/${requestId}/approve/`
  - `rejectRequest(requestId)` - يرسل POST إلى `/api/subscription-renewal/${requestId}/reject/`
- **الحالة**: يتم حذف هذه الدوال مع حذف الصفحة

---

## API Endpoints المكتشفة
- `/api/subscription-renewal/{id}/approve/` - موافقة على طلب التجديد
- `/api/subscription-renewal/{id}/reject/` - رفض طلب التجديد
- **الحالة**: يحتاج فحص في `api_views.py` أو `api.py`

---

## Django Admin
- **properties/admin_chat.html**: 3 مراجع
- **properties/admin_panel.html**: 5 مراجع
- **الحالة**: يحتاج فحص ما إذا كانت هذه الروابط لإدارة طلبات التجديد

---

## Sidebar / Navbar / Dashboard
- **properties/dashboard.html**: يحتوي على روابط قد تكون لصفحات التجديد
- **الحالة**: يحتاج فحص أدق بعد إصلاح views.py

---

## الملفات التي تحتوي على روابط إليها
- `properties/dashboard.html` - قد يحتوي على روابط
- `properties/my_channel.html` - قد يحتوي على روابط
- `properties/broker_list.html` - قد يحتوي على روابط
- `properties/admin_chat.html` - قد يحتوي على روابط
- `properties/admin_panel.html` - قد يحتوي على روابط

---

## أسماء Views المحتملة
بدون تشغيل Django، لا يمكنني تحديد أسماء الدوال بالضبط، لكن بناءً على الأسطر في views.py:
- قد تكون: `subscription_renewal_request_view`
- قد تكون: `subscription_renewal_requests_list_view`
- قد تكون: `approve_subscription_renewal`
- قد تكون: `reject_subscription_renewal`

---

## أسماء Templates
- `subscription_renewal_request.html` - صفحة طلب التجديد
- `subscription_renewal_requests_list.html` - صفحة قائمة الطلبات

---

## هل هناك Models مستخدمة من أجزاء أخرى للنظام؟

### SubscriptionRenewalRequest
- **يُستخدم في**:
  - `properties/views.py` - لعرض وإنشاء طلبات التجديد
  - `properties/tests_subscriptions.py` - للاختبار
  - Django Admin (ربما)
- **هل توجد بيانات داخله؟**: غير معروف بدون تشغيل Django
- **هل يمكن إزالة الواجهة فقط مع إبقائه للحفاظ على البيانات؟**: نعم، يمكن إزالة:
  - Templates
  - Views
  - URLs
  - API endpoints
  - الروابط في Dashboard
  - وإبقاء Model للبيانات التاريخية

---

## Dependencies الخارجية

### الموديلات الأخرى التي قد تعتمد على SubscriptionRenewalRequest:
- لا يمكن التحقق بدون تشغيل Django
- لكن بناءً على الملفات، يبدو أنه Model مخصص فقط لطلبات التجديد

---

## Migration Status

### 0274_remove_all_subscriptions.py
- **الموجود**: نعم
- **المحتوى**: يخطط لحذف `SubscriptionRenewalRequest` وغيرها
- **الحالة**: غير معروف إذا تم تطبيقه

### Migrations القديمة المتعلقة:
- 0246_subscriptionrenewalrequest_priority.py
- 0163_subscriptionrenewalrequest_auto_renewal_and_more.py
- 0162_subscriptionrenewalrequest_subscription_types.py
- 0161_subscriptionrenewalrequest_additional_services.py
- 0134_subscriptionrenewalrequest_subscription_type_and_more.py
- 0112_subscriptionrenewalrequest_approval_ip_and_more.py
- 0092_subscriptionrenewalrequest_premium_count_and_more.py
- 0091_subscriptionrenewalrequest_property_count.py
- 0089_advancedsubscriptionplan_auctionsubscription_and_more.py

---

## التقييم المبدئي

### يمكن حذفها بأمان:
- ✅ `subscription_renewal_request.html` - template فقط
- ✅ `subscription_rensewal_requests_list.html` - template فقط
- ✅ JavaScript في هذه الصفحات
- ✅ روابط `renewals/dashboard/` - **للعقود، ليس للاشتراكات** - لا تحذف

### يحتاج فحص قبل الحذف:
- ⚠️ Views في `properties/views.py` - يحتاج معرفة أسماء الدوال
- ⚠️ URLs مباشرة لهذه الصفحات - لم يتم العثور عليها
- ⚠️ API endpoints - يحتاج فحص في `api_views.py` أو `api.py`
- ⚠️ Model `SubscriptionRenewalRequest` - يمكن إبقاؤه للبيانات التاريخية

### خطورة العمل المقترحة:
1. **إصلاح views.py** أولاً لتشغيل Django
2. **فحص** state of migrations
3. **فحص** URLs بالتفصيل
4. **فحص** Views بالتفصيل
5. **فحص** API endpoints
6. **فحص** روابط Dashboard
7. **تحديد** ما سيتم حذفه
8. **تنفيذ** الحذف
9. **اختبار**

---

## المشكلة الحالية

⚠️ **لا يمكن إكمال الفحص دون إصلاح views.py أولاً**

المشروع في حالة:
- views.py تضر من محاولات الإصلاح السابقة
- جميع النسخ الاحتياطية تحتوي على أخطاء syntax
- لا يمكن تشغيل Django لأي فحص

**الخيارات المتاحة:**
1. استخدام Git لاستعادة نسخة نظيفة من views.py من تاريخ git
2. أو استعادة المشروع من commit سابق نظيف
3. أو قبول أن views.py تضر وإصلاحه يدوياً بدقة

سأنتظر توجيهاتك حول كيفية المضي قدماً.
