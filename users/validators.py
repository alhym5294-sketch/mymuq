"""
Custom validators for users app
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from decimal import Decimal


def validate_subscription_price(value):
    """
    التحقق من أن سعر الاشتراك موجب ومنطقي
    """
    if value is not None:
        if value <= 0:
            raise ValidationError(
                _('سعر الاشتراك يجب أن يكون أكبر من صفر'),
                code='invalid_price'
            )
        if value > 1000000:  # مليون دينار
            raise ValidationError(
                _('سعر الاشتراك يبدو غير منطقي'),
                code='price_too_high'
            )


def validate_payment_amount(value):
    """
    التحقق من أن مبلغ الدفع موجب
    """
    if value is not None:
        if value <= 0:
            raise ValidationError(
                _('مبلغ الدفع يجب أن يكون أكبر من صفر'),
                code='invalid_amount'
            )
        if value > 1000000:
            raise ValidationError(
                _('مبلغ الدفع يبدو غير منطقي'),
                code='amount_too_high'
            )


def validate_body_fat_percentage(value):
    """
    التحقق من أن نسبة الدهون ضمن نطاق منطقي (3-50%)
    """
    if value is not None:
        if value < 3:
            raise ValidationError(
                _('نسبة الدهون يجب أن تكون 3% على الأقل'),
                code='body_fat_too_low'
            )
        if value > 50:
            raise ValidationError(
                _('نسبة الدهون يجب أن تكون أقل من 50%'),
                code='body_fat_too_high'
            )


def validate_muscle_mass(value):
    """
    التحقق من أن كتلة العضلات منطقية (10-100 كجم)
    """
    if value is not None:
        if value < 10:
            raise ValidationError(
                _('كتلة العضلات يجب أن تكون 10 كجم على الأقل'),
                code='muscle_mass_too_low'
            )
        if value > 100:
            raise ValidationError(
                _('كتلة العضلات يجب أن تكون أقل من 100 كجم'),
                code='muscle_mass_too_high'
            )


def validate_future_date(value):
    """
    التحقق من أن التاريخ في المستقبل
    """
    if value and value < timezone.now().date():
        raise ValidationError(
            _('التاريخ يجب أن يكون في المستقبل'),
            code='date_in_past'
        )


def validate_promo_code(value):
    """
    التحقق من صيغة كود الخصم
    """
    if not value:
        return
    
    import re
    if not re.match(r'^[A-Z0-9]{4,20}$', value):
        raise ValidationError(
            _('كود الخصم يجب أن يحتوي على أحرف كبيرة وأرقام فقط (4-20 حرف)'),
            code='invalid_promo_code'
        )


def validate_discount_percentage(value):
    """
    التحقق من أن نسبة الخصم منطقية (1-100%)
    """
    if value is not None:
        if value < 1:
            raise ValidationError(
                _('نسبة الخصم يجب أن تكون 1% على الأقل'),
                code='discount_too_low'
            )
        if value > 100:
            raise ValidationError(
                _('نسبة الخصم يجب أن تكون أقل من أو تساوي 100%'),
                code='discount_too_high'
            )


def validate_experience_years(value):
    """
    التحقق من سنوات الخبرة (0-50 سنة)
    """
    if value is not None:
        if value < 0:
            raise ValidationError(
                _('سنوات الخبرة يجب أن تكون صفر أو أكثر'),
                code='experience_negative'
            )
        if value > 50:
            raise ValidationError(
                _('سنوات الخبرة يجب أن تكون أقل من 50 سنة'),
                code='experience_too_high'
            )


def validate_rating(value):
    """
    التحقق من التقييم (1-5)
    """
    if value is not None:
        if value < 1:
            raise ValidationError(
                _('التقييم يجب أن يكون 1 على الأقل'),
                code='rating_too_low'
            )
        if value > 5:
            raise ValidationError(
                _('التقييم يجب أن يكون 5 على الأكثر'),
                code='rating_too_high'
            )
