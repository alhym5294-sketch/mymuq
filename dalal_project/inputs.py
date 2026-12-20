"""قراءة آمنة لمدخلات النماذج (أرقام، مبالغ، تواريخ، اختيارات).

كل دالة ترجع (قيمة، رسالة_خطأ) ورسالة الخطأ بالعربي جاهزة للعرض، حتى ما
تتحول مدخلات مثل "abc" في حقل تاريخ إلى ValidationError و500، وحتى ما تتكرر
كتل try/except في كل view.
"""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime


def _text(raw):
    return ('' if raw is None else str(raw)).strip()


def clean_money(raw, label='المبلغ', allow_empty=False, minimum=None, maximum=None):
    """Decimal — يقبل فواصل الآلاف. (None, None) إذا كان فارغاً ومسموحاً."""
    text = _text(raw).replace(',', '')
    if not text:
        if allow_empty:
            return None, None
        return None, f'{label} مطلوب'
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None, f'{label} يجب أن يكون رقمًا'
    if value < 0:
        return None, f'{label} لا يمكن أن يكون سالبًا'
    if minimum is not None and value < minimum:
        return None, f'{label} يجب ألا يقل عن {minimum}'
    if maximum is not None and value > maximum:
        return None, f'{label} يجب ألا يتجاوز {maximum}'
    return value, None


def clean_int(raw, label='القيمة', allow_empty=False, minimum=None, maximum=None):
    """عدد صحيح — يقبل أرقاماً فقط بدون كسور."""
    text = _text(raw)
    if not text:
        if allow_empty:
            return None, None
        return None, f'{label} مطلوب'
    try:
        value = int(text)
    except ValueError:
        return None, f'{label} يجب أن يكون رقمًا صحيحًا'
    if minimum is not None and value < minimum:
        return None, f'{label} يجب ألا يقل عن {minimum}'
    if maximum is not None and value > maximum:
        return None, f'{label} يجب ألا يتجاوز {maximum}'
    return value, None


def _to_datetime(raw):
    """YYYY-MM-DD أو YYYY-MM-DDTHH:MM[:ss] → datetime، أو None للفراغ، وValueError للفاسد."""
    text = _text(raw)
    if not text:
        return None
    value = parse_datetime(text)
    if value is not None:
        return value
    day = parse_date(text)
    if day is not None:
        return datetime.combine(day, datetime.min.time())
    raise ValueError(text)


def clean_date(raw, label='التاريخ', allow_empty=False):
    """date فقط من مدخل النموذج."""
    try:
        value = _to_datetime(raw)
    except ValueError:
        return None, f'{label} غير صحيح، الصيغة المطلوبة YYYY-MM-DD'
    if value is None:
        if allow_empty:
            return None, None
        return None, f'{label} مطلوب'
    return value.date(), None


def clean_datetime(raw, label='التاريخ', allow_empty=False, as_end_of_day=False):
    """datetime مرتبط بالمنطقة الزمنية؛ as_end_of_day تحول التاريخ الكامل لآخر ثانية باليوم."""
    try:
        value = _to_datetime(raw)
    except ValueError:
        return None, f'{label} غير صحيح، الصيغة المطلوبة YYYY-MM-DD'
    if value is None:
        if allow_empty:
            return None, None
        return None, f'{label} مطلوب'
    if as_end_of_day and _text(raw) == value.date().isoformat():
        value = value + timedelta(days=1) - timedelta(microseconds=1)
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_default_timezone())
    return value, None


def clean_choice(raw, choices, label='الخيار', allow_empty=False):
    """value موجود فعلاً في choices، وإلا رسالة خطأ — يمنع تخزين قيم فاسدة في CharField(choices)."""
    text = _text(raw)
    if not text:
        if allow_empty:
            return None, None
        return None, f'{label} مطلوب'
    valid = [value for value, _ in choices]
    if text not in valid:
        return None, f'{label} غير صحيح'
    return text, None


def first_error(*errors):
    """أول رسالة خطأ غير فارغة، أو None."""
    for error in errors:
        if error:
            return error
    return None
