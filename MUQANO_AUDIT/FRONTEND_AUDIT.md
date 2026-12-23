# FRONTEND_AUDIT

## النطاق المفحوص
- `templates/base.html`
- `templates/properties/base.html`
- `templates/dalal/_navbar.html`
- `templates/dalal/_footer.html`
- عينات من `templates/school/*`, `templates/salons/*`, `templates/properties/*`
- `static/css/theme-tokens.css`, `muqano-icon-system.css`, `responsive-critical-fixes.css`

## النتائج

### 1) الهوية البصرية
- chrome الرئيسي موحد عبر partials `dalal/_navbar.html` و`_footer.html`، لكن أسماء الملفات ما زالت `dalal`.
- الشعار يستخدم `static/images/logo.jpg` في navbar/footer و`favicon.svg` في head، مع `apple-touch-icon` يشير أحياناً إلى `logo.jpg` وأحياناً إلى `icons/icon-192x192.png`.

### 2) الألوان
- يوجد نظام tokens جيد في `theme-tokens.css`:
  - `--brand-orange: #FF7A00`
  - `--brand-orange-light: #FF9F1C`
  - خلفيات light/dark وgradients متسقة.
- عدم اتساق مرصود:
  - `properties/base.html` يضع `theme-color` على `#0d9488` (teal) رغم أن الهوية برتقالية.
  - `muqano-icon-system.css` يستخدم stroke `#F07800` وخلفية خضراء فاتحة، بينما primary هو `#FF7A00`؛ يحتاج قراراً بصرياً موحداً.
  - أنظمة فرعية مثل medical تستخدم `--green`, `--cyan`, `--purple`, `--orange` منفصلة.

### 3) الأيقونات
- تم إنشاء `muqano-icon-system.css` بنمط SVG موحد.
- navbar/footer يستخدمان `.muqano-icon` في عدة عناصر.
- لكن الفحص أظهر بقاء رموز emoji/symbols في مئات القوالب، خصوصاً `school/*` و`properties/user_*` و`salons/*`.

### 4) الخطوط
- Cairo محمّل في `properties/base.html` والعديد من قوالب school.
- توجد أنظمة فرعية تستخدم خطوطاً مختلفة:
  - medical: Poppins/Inter/Cairo
  - university: Cairo + متغيرات خاصة
  - schoolx/static school css: `--font-sans`, `--font-arabic`, `--font-mono`
- يحتاج Task 6 توحيد font stack مركزي.

### 5) القوائم والنوافذ والأزرار
- `modal|Modal|popup|dialog` ظهر في ~1408 موضعاً داخل templates.
- `class="...btn..."` ظهر في ~3723 موضعاً.
- توجد أنماط أزرار متعددة عبر `premium-ui.css`, `modern-components.css`, `enhanced-ui.css`, وCSS خاص بكل نظام.
- لا يمكن اعتبار Task 9/10 مكتملة قبل عمل design-system pass مركزي.

## الإجراءات المنفذة في هذه الدفعة
1. توحيد `theme-color` في `properties/base.html` إلى `#FF7A00`.
2. استبدال الإشارات المرئية `دلال/Dalal` في عناوين وصفحات school/salons/properties/medical/accounts/AI assistant إلى `MUQANO/MUQANO AI`.
3. الإبقاء على `دلال` كدور وسيط في سياقات brokers بانتظار قرار مصطلح موحد.

## الإجراءات المقترحة للمرحلة الأولى
1. توحيد font/spacing/button/card/modal tokens في `theme-tokens.css` أو ملف design-system جديد.
2. بناء أيقونات SVG موحدة للأقسام المتبقية بدل الإيموجي.
3. عمل pass مركزي على modals/buttons/cards مع الحفاظ على ميزات كل subsystem.
