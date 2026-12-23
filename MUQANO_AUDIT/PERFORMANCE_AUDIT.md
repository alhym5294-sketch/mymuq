# PERFORMANCE_AUDIT

## الحالة
لم يبدأ قياس الأداء الفعلي بعد.

## ملاحظات أولية من الكود
- `properties/base.html` يحمّل عدة CSS رئيسية معاً:
  - `style.css`, `dalal-theme.css`, `premium-ui.css`, `animations.css`, `responsive.css`, `modern-components.css`, `enhanced-ui.css`, `ai_chatbot_styles.css`, `enhanced-footer.css`, `theme-switcher.css`, `icon-system.css`, `muqano-icon-system.css`, `responsive-critical-fixes.css`
  - Font Awesome + Bootstrap Icons + Lucide + Google Fonts Cairo + Leaflet CSS.
- هذا قد يسبب render-blocking وCSS bloat؛ يحتاج قياساً ثم دمج/تنظيف تدريجي.
- الأيقونات: يوجد `icon-system.css` كبير ببيانات SVG مضمّنة و`muqano-icon-system.css`؛ يجب تحديد أيهما أساسي لتجنب تضخم.
- الصور: توجد صور placeholder وlogo وhero؛ تحتاج فحص أحجامها و`loading`/`decoding`/`srcset`.

## الخطوة التالية
- تشغيل Lighthouse/PageSpeed على الصفحات الرئيسية إن أمكن.
- فحص static file sizes للأكثر استخداماً.
- توثيق CSS/JS غير المستخدم لكل base template.
