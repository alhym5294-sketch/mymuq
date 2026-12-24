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

## الدفعة الثانية — الهوية البصرية وأصول الشعار (Area 001/002)

### ما تم تنفيذه
- استبدال `static/manifest.json` القديم (كان IRAQ GYM) بمانيفست MUQANO: الاسم، الوصف، `theme_color #FF7A00`, `dir rtl`, `lang ar`, أيقونات muqano-*.png, shortcuts.
- حفظ المانيفست القديم الخاص بـGYM كـ `static/gym-manifest.json` وربطه في `templates/base.html` (قاعدة تطبيق النادي/الجيم).
- توليد 9 أيقونات PNG جديدة بأسماء `muqano-*.png` (72–512 + maskable-512) في `static/icons/` باستخدام Pillow.
- تحديث `apple-touch-icon` في `templates/properties/base.html` و`templates/admin_panel/base.html` إلى `muqano-192.png`.
- تحديث `favicon.svg` aria-label من `دلال` إلى `MUQANO`.
- تحديث `static/js/sw.js` (مانيفست المنصة): `CACHE_NAME` → `muqano-pwa-v3`, notification tag → `muqano-default`.
- تحديث `static/js/websocket.js` أيقونات الإشعارات إلى `muqano-192.png`/`muqano-72.png`.
- تحديث `MUQANO_AUDIT/TASKS_10000_PROGRESS.csv`: المهام MUQ-00001/00011/00090/00100 وMUQ-00101/00106/00134/00190 → IN PROGRESS مع الأدلة.

### ما تبقى (Area 001/002)
- مسح شامل لأيقونات `icon-*.png` المتبقية في قوالب MUQANO (النسخة القديمة GYM ما زالت مستخدمة في `static/sw.js` الخاص بالجيم — مقصود).
- قرار مصطلح `دلال` كدور وسيط مقابل إعادة تسميته.
- إعادة تسمية الأسماء الداخلية `dalal-*`/`dalal_project`/`dalal-theme.css` (مخاطرة عالية، تحتاج خطة ترحيل).
- أيقونة `static/icons/icon.svg` ما زالت تقول "GYM" — خاصة بتطبيق الجيم.
- التحقق البصري من الأيقونات على iOS/Android بعد النشر + فحص Lighthouse PWA.

## الدفعة الثالثة — نظام التصميم والـTokens (Area 003)

### الاكتشافات
- `static/css/theme-tokens.css` كان موجوداً لكن **غير مربوط بأي قالب** (orphaned).
- `dalal-theme.css` (1896 سطر) هو الثيم الفعلي المحمّل في 53 قالباً، ويعرف tokens خاصة به (`--bg-primary`, `--text-primary`, `--border-color`...)(values مختلفة قليلاً عن theme-tokens).
- `theme-switcher.js` يضبط `data-theme` على html+body بقيم `white|dark|purple|dark-blue` — بينما theme-tokens كان يتوقع `light|dark` فقط.
- `theme-switcher.css` يحتوي ألواناً ثابتة للثيمات purple/dark-blue.
- `design-system.css` و`premium-ui.css` يستخدمان namespace منفصل `--color-*`.

### ما تم تنفيذه
- توسيع `theme-tokens.css` ليصبح المصدر المركزي:
  - إضافة aliases لأسماء dalal-theme (`--bg-primary`, `--bg-input`) في الفاتح والداكن.
  - تغطية `body[data-theme="dark"]` لأن dalal-theme يضبط tokens على كل عنصر يحمل data-theme.
  - إصلاح ضمني: `--bg-input` في dark كان يبقى فاتحاً (#F5F5F5) في dalal-theme — الآن يتبع `--input-bg` الداكن.
- حقن `<link>` لـ theme-tokens.css بعد آخر رابط dalal-theme.css في **52 قالباً** عبر script (حفاظاً على الترتيب: tokens تغلب تعريفات dalal-theme).
- تحديث TASKS_10000_PROGRESS.csv: MUQ-00201/00206/00277.

### ما تبقى (Area 003)
- ثيمات purple/dark-blue ما زالت hardcoded في theme-switcher.css — تحتاج tokens خاصة.
- `dalal-theme.css` ما زال يعرف tokens مكررة في :root و[data-theme="dark"] — يمكن تخفيفه لاحقاً بعد التأكد من عدم كسر المكونات.
- `design-system.css`/`premium-ui.css`/`modern-design.css`/`dalal.css`/`admin-professional.css`/`ai_smart_assistant*.css`/`dalal-medical.css` لها :root vars خاصة — تحتاج توحيد تدريجي.
- التحقق البصري من تبديل الثيم (white/dark) بعد النشر.

## الدفعة الرابعة — الأيقونات والرسوم التوضيحية (Area 004)

### التدقيق
- تعداد دقيق: **6028 رمز emoji في 524 ملف قالب** — أكثر بكثير من التقدير السابق (~290).
- أكثر الرموز: ⭐(297) 📍(225) 🏠(181) 📊(179) 💰(152) ✅(145) 📅(144) 📝(136) 💬(132) ✓(128) 📋(122) ➕(122) 👥(121) 🏢(119) 🔍(119).
- أثقل الملفات: `properties/dashboard.html`(332), `cinema/index.html`(136), `property_detail.html`(136), `user_profile.html`(135), `admin_contact.html`(129).
- البنية الموجودة: `icon-system.css` فيه **635 أيقونة Lucide-mask** (`i.fa-*`) مفعّلة بألوان `currentColor`؛ `muqano-icon-system.css` لأنماط البطاقات؛ `icon-emoji.js` قديم يستبدل emoji في school/medical فقط.

### ما تم تنفيذه
- إنشاء `static/js/muqano-emoji-icons.js`: استبدال تدريجي (progressive enhancement) لأكثر **498 emoji** بـ`<i class="fa fa-*">` من نظام icon-system.css.
  - MutationObserver يعالج المحتوى الديناميكي (دردشة، لوحات تحكم) بدون إعادة مسح الصفحة كاملة.
  - يتخطى script/style/textarea/title/svg/[data-no-emoji-icons].
  - fallback: إذا لم يوجد CSS تبقى الـemoji الأصلية.
  - كل الـ498 mapping تم التحقق منها برمجياً ضد classes الموجودة فعلاً في icon-system.css (92 class غير موجود أُسقطت/أُعيد توجيهها).
- ربط السكربت في: `properties/base.html`, `templates/base.html`, `school/base.html`, `medical/base.html`, `admin_panel/base.html` (+أضيف `icon-system.css` للأخير لأنه لم يكن محمّلاً).
- school/medical: muqano script يعمل قبل icon-emoji.js الموجود — تغطية أوسع بدون تعارض.

### ما تبقى (Area 004)
- الـemoji داخل **attributes** (placeholder/title/aria-label) لا تُستبدل — تحتاج معالجة attribute-level لاحقاً.
- ~4 emoji نادرة غير مربوطة (🌻🪤🧱🪝) + رموز خارج الخريطة تبقى كما هي.
- استبدال المصدر (source-level) في القوالب أثقل لكنه أنظفاً — الـruntime swap حل مرحلي.
- التحقق البصري بعد النشر: sizes/_alignment للأيقونات داخل النصوص العربية.

## الدفعة الخامسة — الخطوط وعرض النص (Area 005)

### التدقيق
- Cairo هو الخط السائد: ~68 إعلان `font-family`، ويُحمّل عبر Google Fonts في ~37 قالباً.
- **4 نسخ مختلفة من رابط Cairo weights** كانت موجودة (400;500;600;700;800 / 400;600;700 / 300;400;600;700;800 / 400;700 / 300;...;900) → المتصفح قد يحمّل حتى 4 ملفات خطوط مختلفة.
- `static/css/dalal.css` (Tajawal + ثيم داكن قديم) **غير مربوط بأي قالب** — dead code.
- `static/medical/css/styles.css` يستخدم Poppins+Cairo (`--font-primary:'Poppins','Cairo'`) — نظام طبي داكن مستقل، تُرك كما هو.
- `design-system.css` يعرّف `--font-arabic` مع fallbacks غير محمّلة (Almarai/Droid Arabic Kufi/Simplified Arabic) — غير ضارة كـfallback فقط.
- `settings_theme.html`/`broker_standalone_settings.html` يعرضان خيار خط "Almarai" — الخط غير محمّل من Google Fonts في القوالب (يُرجع لـCairo إن طُبّق).

### ما تم تنفيذه
- توحيد رابط Cairo إلى النسخة القانونية `wght@400;500;600;700;800` في **11 قالباً** (بقية القوالب كانت تستخدم النسخة القانونية أصلاً).
- إضافة font tokens إلى `theme-tokens.css`: `--font-family`, `--font-arabic`, `--font-mono`, `--font-size-*` (xs→4xl), `--line-height-*` — الأساس لأي توحيد line-height لاحق.

### ما تبقى (Area 005)
- variants الخطوط داخل `static/assets/css`, `static/medical`, `static/university` — أنظمة فرعية مستقلة، توحيدها يحتاج قراراً لكل نظام.
- النصوص الطويلة/العناوين الضخمة/الأرقام في dashboards تحتاج pass بصري.
- `line-height` غير معرّف توكنياً في معظم CSS — الـtokens جاهزة للاعتماد التدريجي.

## الدفعة السادسة — الصفحة الرئيسية والتجربة المقصودة (Area 006)

### التدقيق
- `home.html` (2105 أسطر) كان يعرض أقساماً بشرط vars لا يمررها view: `featured_properties`, `promoted_properties`, `dallal_properties`, `outside_properties`, `governorates`, `page_obj`, `query_string` — أي أن أقسام "عقارات مميزة/إعلانات خاصة/عقارات MUQANO/خارج العراق" وpagination كانت **مخفية دائماً**، وقائمة المحافظات في نموذج البحث **فارغة**.
- **فلاتر البحث في الصفحة الرئيسية لا تعمل**: الروابط `?status=sale` وغيرها كانت تتجاهلها `home()` كلياً.
- رابطان ميتان `href="#"`: بطاقة "لوحة التحكم" وزر "استكشف المزادات".
- كل أسماء `{% url %}` الـ13 في الصفحة تم التحقق منها — سليمة.

### ما تم تنفيذه
- إعادة كتابة `properties/views.py::home`:
  - توريد كل المتغيرات التي يتوقعها القالب: featured/promoted/dallal(verified)/outside_properties, governorates, page_obj, query_string.
  - تطبيق الفلاتر فعلياً: status→`purpose`, type, category, governorate(code), district(icontains), price_min/max, featured, q.
  - ترتيب موحد `-is_pinned,-is_featured,-is_promoted,-created_at` + `Paginator(12)` + `select_related` للأداء.
- إصلاح الرابطين الميتين → `{% url 'dashboard' %}` و`{% url 'auctions_list' %}`.
- `py_compile` ناجح. إصلاح هيكلي للـCSV: توحيد كل الصفوف الـ10000 إلى 12 عموداً (كانت بعض الدفعات السابقة تحوي فواصل غير مقتبسة) + استعادة BOM.

### ما تبقى (Area 006)
- `stories_bar.html` و`_property_card.html` partials تحتاجان audit منفصل.
- أقسام recent/favorites تعتمد JS — تحتاج تحققاً بصرياً بعد النشر.
- `properties` في الفوتر/الإحصائيات: stats featured_count الآن = len(list) وليس count() — دقيق بما يكفي للعرض.


## Area 007 — Global header and navigation (pass 1)

- Shared chrome: `templates/dalal/_navbar.html` (included by 54 templates) + `_chrome_js.html` + `_footer.html`; static frontends receive the same partials via `dalal_project/site_views.py::inject_dalal_chrome` / `chrome.js`.
- Verified every navbar href against urlconf: `/`, `/map/`, `/category/inside-iraq/`, `/category/outside-iraq/`, `salons:list`, `/gym/` (redirects to `/gym/login/`), `/school/`, `/cinema/`, `/flma/`, `/id/dashboard/`, `/login/`, `/logout/`, `/contact/` — all resolve.
- Fixed `_chrome_js.html`:
  - Removed `icon.textContent = emoji` mutations that destroyed `.muqano-icon` SVGs inside `.platform-icon` on country selection (reintroduced emoji + broke Area 004 icon system).
  - Country link selectors changed from exact `a[href="…"]` to prefix `a[href^="…"]` — previously they stopped matching after the first `?country=` rewrite, so switching country worked only once per page load.
  - Deleted ~250 lines of duplicated country-name/link-rewrite block; page-load now calls `window.setCountry(savedCountry)` (file 680 → 433 lines, `node --check` OK).
- Fixed `_navbar.html`: removed duplicate Nigeria (`ng`) menu item.
- Known remaining: language dropdown (ar/en/ku) persists preference and flips `dir` but there is no translation engine — en sets `dir=ltr` on Arabic content; decide whether to hide en/ku until i18n lands (Areas 016–018). Dropdown toggles are `<a href="#">` without `role="button"`/`aria-expanded` — a11y pass pending (Area 019).


## Area 008 — Footer and legal pages (pass 1)

- Audited `templates/dalal/_footer.html` (shared by 54 templates + static-frontend chrome injection). All footer hrefs verified against urlconf — all resolve.
- Fixed misleading link: "إنشاء حساب" pointed to `/admin/` (Django admin) → now `/register/` (`register_view` is functional with rate limiting).
- Legal gap closed: no site-wide privacy/terms pages existed. Created `templates/properties/privacy.html` + `terms.html` (extend `properties/base.html`, same `.terms-page` style as `auction_terms.html`), routed via `TemplateView` at `/privacy/` and `/terms/` (`name='privacy_policy'`, `'terms_of_service'`). Footer "روابط سريعة" now links privacy/terms/auction-terms.
- Remaining: policy content is a good-faith draft needing legal review; footer theme-picker emoji labels (🌙☀️🔮🔵) are swapped at runtime by `muqano-emoji-icons.js`.


## Area 009 — Cards (pass 1)

- **Fatal template bug fixed**: `_listing_card.html` (used by ALL category listing pages — inside/outside Iraq, hotels, resorts) had 5 `{% elif ... %>` tags closed with `%>` instead of `%}` → TemplateSyntaxError on render. Same bug in `real_estate_contracts.html` (6 tags). Fixed all 11; repo-wide scan for `{%...%>` pattern now clean; Django template parse verified for the touched templates.
- Card landscape: 5 shared partials exist (`_listing_card`, `_property_card`, `_hotel_card`, `_job_card`, `_resort_card`) but each has only 1–4 includers; ~15 templates (favorites, explore, dashboards, channel pages) use bespoke inline card markup with page-local `<style>` blocks and different field assumptions (`property.title`/`gallery_images`/`slug` vs `listing.display_title`/`get_main_image`/`get_absolute_url`).
- Central base styles already exist in `dalal-theme.css` (`.card`, `.property-card` + hover). Remaining work: per-template migration to shared partials — requires checking each view's context object type first.


## Area 010 — Buttons and controls (pass 1)

- Central button system lives in `dalal-theme.css` (`.btn` + primary/secondary/outline/danger + sm/lg + ripple effect). `design-system.css` (55 templates) separately defines `.btn-success`/`.btn-block` in a `--color-*` namespace — two parallel systems.
- Gap fixed: `.btn-warning` was used in 31 templates but defined nowhere centrally (only scattered page-local `<style>` blocks); `.btn-success`/`.btn-block` existed only via design-system.css; no disabled/loading state in dalal-theme.
- Added to `dalal-theme.css`: `.btn-success`, `.btn-warning` (using `--success`/`--warning` tokens), `.btn-block`, `.btn:disabled`/`.btn.loading`/`.btn[aria-disabled]`, hover states for success/warning.
- Remaining component classes outside `.btn`: `.btn-icon`, `.action-btn`, `.tab-btn`, `.category-btn`, `.btn-text` — need a later pass.


## Areas 011–015 — Responsive breakpoints (pass 1)

- `responsive-critical-fixes.css` (320px navbar, full-screen dropdowns, touch targets, overflow-x guard) was only loaded by `templates/base.html` + `properties/base.html`.
- Extended coverage: added to `school/base.html`, `medical/base.html`, **all 50 standalone templates** that include `dalal/_navbar.html` directly, and to `CHROME_CSS` in `dalal_project/site_views.py` so static frontends (fiers/erp/flma/schoolx) get it + `theme-tokens.css` at injection time.
- `admin_panel/base.html` (IRAQ GYM super-admin, Bootstrap dark theme) intentionally left out — separate subsystem.
- Remaining: real viewport verification (Playwright/screenshots) still pending for all breakpoints.

## Areas 016–018 — i18n / RTL / LTR (pass 1)

- Infra exists but dormant: `USE_I18N=True`, `LANGUAGE_CODE='ar'`, `locale/{ar,en,ku,tr}/django.po` — but **LocaleMiddleware is NOT in MIDDLEWARE** and en .po has only ~23 msgids; ~all UI strings are hardcoded Arabic.
- Language dropdown was misleading AND harmful: `setLanguage('en')` flipped `dir=ltr` on untranslated Arabic content (breaks layout). Fixed:
  - `_navbar.html`: English/کوردی options now shown disabled with "(قريباً)" + tooltip; only العربية active.
  - `_chrome_js.html`: `setLanguage` no longer flips `dir` for en (keeps `lang=ar` fallback); ku keeps `dir=rtl` (Sorani is RTL).
- Decision needed: real i18n requires LocaleMiddleware + `i18n` urls + translation of templates — large effort, recommend keeping ar-only until prioritized.


## Area 019 — Accessibility (pass 1)

- Census across 875 templates: 380+ `<img>` (88 missing `alt` — all fixed to `alt=""` decorative or meaningful alt for avatars/logos/company images), 2,332 `<button>`, 226 functional `href="#"` toggles.
- `:focus-visible` outline already global in `dalal-theme.css`.
- Navbar a11y: added `role="button" aria-haspopup="true" aria-expanded="false"` to the 3 dropdown toggles (services/country/lang); `_chrome_js.html` now syncs `aria-expanded` on open/close/outside-click/setLanguage/setCountry. `node --check` OK.
- Remaining: Escape-key close + focus return for dropdowns; icon-only buttons inside JS templates need per-component aria-label pass; screen-reader verification pending.


## Area 020 — UX states and feedback (pass 1)

- Census: 92 templates with empty-state, 63 with loading/spinner, 11 with skeleton; Django messages render as `.alert-*` in `properties/base.html`; `toast-container` has `aria-live="polite"`.
- Defect fixed: `.alert-*` colors in `dalal-theme.css`/`premium-ui.css` are pastel-on-dark only — on light themes they fail WCAG contrast (e.g. `#81C784` on white ≈1.9:1). Added light-theme overrides in `theme-tokens.css` for success/error/warning/info scoped to `white`/`light`/no-theme. purple/dark-blue themes unchanged (still need check).
- Remaining: per-form error-state coverage, full contrast audit of text-muted/small text.


## Area 021 — Property marketplace overview (pass 1)

- **IDOR fixed**: `delete_property_image` (`/dashboard/image/delete/<id>/`) had only `@login_required` — any authenticated user could delete ANY property's image by ID. Now checks `can_delete_property(request.user, prop)` with JSON error path, matching `delete_tour_point`/`delete_virtual_tour` pattern. Removed duplicated `@login_required`.
- `delete_property`, `delete_tour_point`, `delete_virtual_tour` already had proper permission checks (`can_delete_property`/`can_edit_property` cover owner/admin/broker scopes).
- Noted dead code: `add_property` subscription block uses `active_subscriptions = []` (SubscriptionService stub — tracked as P0 by parallel audit); brokers bypass `can_add_property` limit check entirely.
- `add_property` is `@staff_required` — regular broker property creation goes through other views (dallal/broker flows); worth mapping in Area 022.
