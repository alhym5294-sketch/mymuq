# AI_AUDIT

## الحالة
لم يبدأ الفحص التفصيلي بعد.

## نقاط معروفة
- يوجد chatbot/assistant في `properties/base.html` و`templates/base.html` مع ملفات `ai_chatbot_styles.css` وتقارير AI كثيرة في الجذر.
- في `properties/base.html` ظهر نص `أنا دلال` و`مساعد موقعنا الذكي`؛ يحتاج إعادة تسمية/توحيد مع هوية MUQANO.
- `templates/properties/home.html` يحتوي منطق `favIcon.textContent = 'MUQANO'`؛ يحتاج مراجعة سلوك dynamic favicon.
- `flma_api` يستخدم JWT و`flma_movies`؛ يحتاج تدقيق endpoints/pagination/permissions.

## الخطوة التالية
- حصر جميع AI endpoints/views (assistant, smart search, voice, chatbot).
- التأكد من أن الردود/الأسماء/البرومبتات تستخدم MUQANO وليس dalal.
- مراجعة rate limiting وprivacy للـAI calls.
