"""خطّافات تحقق مشتركة تُطبَّق على الخادم."""
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_not_future(value):
    """يمنع التواريخ المستقبلية في ميلاد الطالب أو طلب القبول أو سجلّ الحضور."""
    if value and value > timezone.localdate():
        raise ValidationError('لا يُقبل تاريخ في المستقبل.')
