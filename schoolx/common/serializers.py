"""قواعد مشتركة للمسلسّلات — تمنع حقن كائنات من مدرسة أخرى."""
from django.db.models import QuerySet
from rest_framework import serializers


def _related_values(value):
    if value is None:
        return []
    if isinstance(value, QuerySet):
        return list(value)
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [value]


class ScopedFKMixin:
    """يرفض كل مفتاح أجنبي صاحبه مدرسة غير المدرسة النشطة في الطلب.

    الحقن ممكن عبر PK: مستخدم مدرسة (أ) يرسل stage/academic_year/subject
    عائداً لمدرسة (ب) فيُربط سجله ببيانات مدرسة أخرى. الفحص هنا يغطي كل
    الحقول بما فيها من لا يكتب validate_ خاصّة به.
    """

    def to_internal_value(self, data):
        validated = super().to_internal_value(data)
        school = getattr(self.context.get('request'), 'school', None)
        if school is None:
            raise serializers.ValidationError({'detail': 'لم تُحدَّد مدرسة نشطة لهذا الطلب.'})
        errors = {}
        declared_school = validated.get('school')
        if declared_school is not None and getattr(declared_school, 'pk', None) != school.pk:
            errors['school'] = ['لا يمكن الإسناد إلى مدرسة أخرى غير المدرسة الحالية.']
        for name, value in list(validated.items()):
            if name == 'school':
                continue
            for item in _related_values(value):
                owner_id = getattr(item, 'school_id', None)
                if owner_id is None or owner_id == school.pk:
                    continue
                errors[name] = ['هذا العنصر لا يتبع المدرسة الحالية.']
                break
        if errors:
            raise serializers.ValidationError(errors)
        return validated
