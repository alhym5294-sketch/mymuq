"""قراءة معاملات الفلترة من نص العميل بأمان — خطأ إدخال 400 لا استثناء 500."""
from datetime import datetime

from rest_framework.exceptions import ValidationError as DRFValidationError


def int_param(params, name):
    value = params.get(name)
    if value in (None, ''):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise DRFValidationError(f'قيمة {name} يجب أن تكون رقمية.') from None


def date_param(params, name):
    value = params.get(name)
    if value in (None, ''):
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError:
        raise DRFValidationError(f'قيمة {name} يجب أن تكون تاريخاً بصيغة YYYY-MM-DD.') from None
