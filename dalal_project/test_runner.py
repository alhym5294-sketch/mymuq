"""
مشغّل اختبارات محلي فقط.

Python 3.14 يُبطل الحيلة التي يعتمد عليها Django في `BaseContext.__copy__`
(`copy.copy(super())` يعيد كائن super نفسه بدل نسخة السياق). النتيجة: أي اختبار
يستخدم test client على view يعرض قالباً يفشل بـ AttributeError داخل
`instrumented_test_render`، أي أن العطل في مِقصّ الاختبار لا في الكود المُختبَر.

الحل محصور في الاختبارات: نُلغي التركيب بعد تثبيته مباشرة، فنعود إلى `_render`
الأصلي. الثمن أن `response.context` لا يكون متاحاً، فتُقرأ الـHTML بدل ذلك. لا
يتغيّر أي شيء في مسار الإنتاج.
"""

from django.template.base import Template as _BaseTemplate
from django.test.runner import DiscoverRunner


class NoTemplateInstrumentationRunner(DiscoverRunner):
    def setup_test_environment(self, **kwargs):
        original_render = _BaseTemplate._render
        super().setup_test_environment(**kwargs)
        _BaseTemplate._render = original_render
