"""
Custom validators for accounts app
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import re


def validate_iraqi_phone(value):
    """
    التحقق من صحة رقم الهاتف العراقي
    يجب أن يبدأ بـ 07 ويتكون من 11 رقم
    """
    if not value:
        return
    
    # إزالة المسافات والشرطات
    phone = re.sub(r'[\s\-\(\)]', '', str(value))
    
    # التحقق من أن الرقم يبدأ بـ 07 وطوله 11 رقم
    if not re.match(r'^07\d{9}$', phone):
        raise ValidationError(
            _('رقم الهاتف يجب أن يبدأ بـ 07 ويتكون من 11 رقماً'),
            code='invalid_phone'
        )


def validate_age_range(value):
    """
    التحقق من أن العمر ضمن نطاق منطقي (10-100 سنة)
    """
    if value is not None:
        if value < 10:
            raise ValidationError(
                _('العمر يجب أن يكون 10 سنوات على الأقل'),
                code='age_too_young'
            )
        if value > 100:
            raise ValidationError(
                _('العمر يجب أن يكون أقل من 100 سنة'),
                code='age_too_old'
            )


def validate_weight_range(value):
    """
    التحقق من أن الوزن ضمن نطاق منطقي (30-300 كجم)
    """
    if value is not None:
        if value < 30:
            raise ValidationError(
                _('الوزن يجب أن يكون 30 كجم على الأقل'),
                code='weight_too_low'
            )
        if value > 300:
            raise ValidationError(
                _('الوزن يجب أن يكون أقل من 300 كجم'),
                code='weight_too_high'
            )


def validate_height_range(value):
    """
    التحقق من أن الطول ضمن نطاق منطقي (100-250 سم)
    """
    if value is not None:
        if value < 100:
            raise ValidationError(
                _('الطول يجب أن يكون 100 سم على الأقل'),
                code='height_too_short'
            )
        if value > 250:
            raise ValidationError(
                _('الطول يجب أن يكون أقل من 250 سم'),
                code='height_too_tall'
            )


def validate_username_characters(value):
    """
    التحقق من أن اسم المستخدم يحتوي على أحرف صالحة فقط
    """
    if not re.match(r'^[a-zA-Z0-9_\u0600-\u06FF]+$', value):
        raise ValidationError(
            _('اسم المستخدم يجب أن يحتوي على أحرف وأرقام فقط (بدون رموز خاصة)'),
            code='invalid_username'
        )


def validate_password_strength(value):
    """
    التحقق من قوة كلمة المرور
    - على الأقل 8 أحرف
    - يحتوي على حرف كبير وحرف صغير
    - يحتوي على رقم
    """
    if len(value) < 8:
        raise ValidationError(
            _('كلمة المرور يجب أن تكون 8 أحرف على الأقل'),
            code='password_too_short'
        )
    
    if not re.search(r'[A-Z]', value):
        raise ValidationError(
            _('كلمة المرور يجب أن تحتوي على حرف كبير واحد على الأقل'),
            code='password_no_uppercase'
        )
    
    if not re.search(r'[a-z]', value):
        raise ValidationError(
            _('كلمة المرور يجب أن تحتوي على حرف صغير واحد على الأقل'),
            code='password_no_lowercase'
        )
    
    if not re.search(r'\d', value):
        raise ValidationError(
            _('كلمة المرور يجب أن تحتوي على رقم واحد على الأقل'),
            code='password_no_digit'
        )
