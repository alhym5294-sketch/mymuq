# جدول مراجع الاشتراكات في مشروع MUQANO

## Migration Status
- **0274_remove_all_subscriptions.py**: موجود - يحذف جميع نماذج الاشتراكات من قاعدة البيانات
- **الحالة**: غير معروف إذا تم تطبيقه أم لا (لا يمكن تشغيل Django بسبب أخطاء syntax في views.py)

## الجدول الشامل

| الملف | العنصر | نوعه | وظيفته | ماذا ستفعل به |
|------|--------|------|--------|---------------|
| properties/models.py | BrokerSubscription | Model | اشتراك الوسيط | حذف (تم حذفه في migration 0274) |
| properties/models.py | BrokerSubscriptionStats | Model | إحصائيات الاشتراك | حذف (تم حذفه في migration 0274) |
| properties/models.py | AdvancedSubscriptionPlan | Model | خطط اشتراك متقدمة | حذف (تم حذفه في migration 0274) |
| properties/models.py | BrokerPlanSubscription | Model | اشتراك خطط الوسيط | حذف (تم حذفه في migration 0274) |
| properties/models.py | SubscriptionRenewalRequest | Model | طلب تجديد الاشتراك | حذف (تم حذفه في migration 0274) |
| properties/models.py | BuildingRequestSubscription | Model | اشتراك طلبات البناء | حذف (تم حذفه في migration 0274) |
| properties/models.py | AuctionSubscription | Model | اشتراك المزادات | حذف (تم حذفه في migration 0274) |
| properties/models.py | SubscriptionPlan | Model | خطط الاشتراك | حذف (تم حذفه في migration 0274) |
| properties/models.py | DallalSubscription | Model | اشتراك دلال | حذف (تم حذفه في migration 0274) |
| properties/models.py | SubscriptionRequest | Model | طلب اشتراك | حذف (تم حذفه في migration 0274) |
| properties/models.py | ChannelSubscription | Model | اشتراك القنوات | حذف (تم حذفه في migration 0274) |
| properties/models.py | PushSubscription | Model | اشتراك إشعارات المتصفح | **الحفاظ** (ليس اشتراك مدفوع) |
| properties/models.py | PropertyPayment | Model | دفعات العقارات | **الحفاظ** (ليس اشتراك مدفوع) |
| properties/models.py | ContractPayment | Model | دفعات العقود | **الحفاظ** (ليس اشتراك مدفوع) |
| properties/models.py | Broker.subscription_plan | Field | حقل اشتراك الوسيط | حذف (تم حذفه في migration 0274) |
| properties/models.py | Broker.subscription_start_date | Field | تاريخ بداية الاشتراك | حذف (تم حذفه في migration 0274) |
| properties/models.py | Broker.subscription_end_date | Field | تاريخ نهاية الاشتراك | حذف (تم حذفه في migration 0274) |
| properties/views.py | استيراد SubscriptionRequest | Import | استيراد نموذج الاشتراك | حذف الاستيراد |
| properties/views.py | استيراد BrokerSubscription | Import | استيراد نموذج الاشتراك | حذف الاستيراد |
| properties/views.py | استيراد AdvancedSubscriptionPlan | Import | استيراد نموذج الاشتراك | حذف الاستيراد |
| properties/views.py | subscription_required checks | Code | فحص اشتراك مطلوب | حذف/تعطيل |
| properties/views.py | subscription_active checks | Code | فحص اشتراك نشط | حذف/تعطيل |
| properties/views.py | subscription_expired checks | Code | فحص انتهاء الاشتراك | حذف/تعطيل |
| properties/views.py | premium checks | Code | فحص premium | حذف/تعطيل |
| properties/views.py | upgrade logic | Code | منطق الترقية | حذف |
| properties/views.py | renewal logic | Code | منطق التجديد | حذف |
| properties/urls.py | subscription URLs | URL patterns | روابط الاشتراكات | حذف |
| properties/urls.py | subscription_renewal URL | URL pattern | رابط تجديد الاشتراك | حذف |
| properties/admin.py | subscription models | Admin config | إدارة نماذج الاشتراك | حذف |
| properties/forms.py | subscription forms | Form classes | نماذج اشتراك | حذف |
| properties/services.py | subscription logic | Service functions | منطق الاشتراكات | حذف |
| properties/permissions.py | subscription checks | Permission checks | فحص صلاحيات الاشتراك | حذف/تعطيل |
| properties/constants.py | SUBSCRIPTION_PERIODS | Constant | فترات الاشتراك | حذف |
| properties/dallal_views.py | subscription logic | View functions | منطق اشتراك دلال | حذف |
| properties/broker_views.py | subscription logic | View functions | منطق اشتراك الوسيط | حذف |
| properties/channel_views.py | subscription logic | View functions | منطق اشتراك القنوات | حذف |
| properties/dallal_forms.py | subscription forms | Form classes | نماذج اشتراك دلال | حذف |
| properties/channel_forms.py | subscription forms | Form classes | نماذج اشتراك القنوات | حذف |
| properties/middleware.py | subscription checks | Middleware | فحص اشتراك في middleware | حذف/تعطيل |
| properties/management/commands/setup_brokers.py | subscription setup | Command | إعداد اشتراكات الوسطاء | حذف |
| properties/management/commands/update_plan_limits.py | plan limits | Command | تحديث حدود الخطط | حذف |
| properties/tests_subscriptions.py | subscription tests | Test file | اختبارات الاشتراكات | حذف الملف بالكامل |
| templates/properties/dashboard.html | subscription UI | Template | واجهة الاشتراكات | حذف العناصر |
| templates/properties/channel_dashboard.html | subscription UI | Template | واجهة اشتراك القنوات | حذف العناصر |
| templates/properties/broker_standalone_settings.html | subscription UI | Template | إعدادات الاشتراك | حذف العناصر |
| templates/properties/broker_standalone_page.html | subscription UI | Template | عرض الاشتراك | حذف العناصر |
| templates/properties/broker_list.html | subscription UI | Template | عرض الاشتراك | حذف العناصر |
| templates/properties/dallal_settings.html | subscription UI | Template | إعدادات اشتراك دلال | حذف العناصر |
| templates/properties/subscription_renewal_request.html | Template | صفحة طلب التجديد | حذف الملف بالكامل |
| templates/properties/subscription_renewal_requests_list.html | Template | صفحة قائمة التجديدات | حذف الملف بالكامل |
| templates/properties/property_detail_premium.html | Template | صفحة premium | حذف الملف بالكامل |
| static/js/property-detail-premium.js | JavaScript | سكريبت premium | حذف الملف بالكامل |
| static/css/property-detail-premium.css | CSS | ستايل premium | حذف الملف بالكامل |
| static/js/interactive-map.js | JavaScript | خريطة تفاعلية | فحص وإزالة مراجع الاشتراك |
| static/js/sw.js | JavaScript | Service Worker | فحص وإزالة مراجع الاشتراك |
| properties/migrations/0273_add_subscription_usage_fields.py | Migration | إضافة حقول استخدام الاشتراك | حذف (لا يفيد إذا تم حذف النماذج) |
| properties/migrations/0242_add_subscription_publishing_limits.py | Migration | حدود نشر الاشتراك | حذف |
| properties/migrations/0163_subscriptionrenewalrequest_auto_renewal.py | Migration | تجديد تلقائي | حذف |
| properties/migrations/0162_subscriptionrenewalrequest_subscription_types.py | Migration | أنواع الاشتراك | حذف |
| properties/migrations/0161_subscriptionrenewalrequest_additional_services.py | Migration | خدمات إضافية | حذف |
| properties/migrations/0134_subscriptionrenewalrequest_subscription_type.py | Migration | نوع الاشتراك | حذف |
| properties/migrations/0112_subscriptionrenewalrequest_approval_ip.py | Migration | IP الموافقة | حذف |
| properties/migrations/0092_subscriptionrenewalrequest_premium_count.py | Migration | عدد premium | حذف |
| properties/migrations/0091_subscriptionrenewalrequest_property_count.py | Migration | عدد العقارات | حذف |
| properties/migrations/0089_advancedsubscriptionplan_auctionsubscription.py | Migration | اشتراك المزادات | حذف |
| properties/migrations/0211_advancedsubscriptionplan_max_auctions_premium_and_more.py | Migration | حدود المزادات | حذف |

## الحالة الحالية

### المشاكل:
1. **views.py** يحتوي على أخطاء syntax كثيرة (تضر من محاولات الإصلاح)
2. **لا يمكن تشغيل Django** للتحقق من migrations أو run tests
3. **migration 0274_remove_all_subscriptions.py** موجود لكن غير معروف إذا تم تطبيقه

### الخطوات المقترحة:

#### الخيار 1: إذا تم تطبيق migration 0274:
1. التحقق من قاعدة البيانات مباشرة
2. إزالة تعريفات النماذج من models.py
3. إزالة مراجع النماذج من جميع الملفات
4. إزالة مراجع checks للاشتراك من views.py وغيرها
5. حذف migrations القديمة المتعلقة بالاشتراكات

#### الخيار 2: إذا لم يتم تطبيق migration 0274:
1. إصلاح views.py أولاً
2. تشغيل `python manage.py showmigrations` للتحقق
3. تطبيق migration 0274
4. ثم إتباع خطوات الخيار 1

#### الخيار 3: النهج البديل:
1. استخدام Git لاستعادة نسخة نظيفة من views.py
2. إزالة مراجع الاشتراكات يدوياً من جميع الملفات
3. إنشاء migration جديد حذف نماذج الاشتراكات
4. اختبار التطبيق

## الهدف النهائي:
- المنصة مفتوحة بالكامل بدون اشتراكات مدفوعة
- جميع المستخدمين يمكنهم استخدام جميع الميزات
- حذف أي فحوصص أو حدود مرتبطة بالاشتراكات
- الحفاظ على PushSubscription (إشعارات المتصفح)
- الحفاظ على PropertyPayment/ContractPayment (دفعات العقارات)
