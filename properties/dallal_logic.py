"""منطق التحكم في نظام الدلال"""

from django.db.models import Q
from .models import (
    DallalGlobalSettings, BasicDallalSettings, PremiumDallalSettings
)


def get_dallal_global_settings():
    """الحصول على الإعدادات العامة للدلال"""
    return DallalGlobalSettings.get_settings()


def is_dallal_system_enabled():
    """التحقق من تفعيل نظام الدلال"""
    settings = get_dallal_global_settings()
    return settings.is_dallal_system_enabled


def get_basic_dallal_settings():
    """الحصول على إعدادات الدلال العادي"""
    return BasicDallalSettings.get_settings()


def get_premium_dallal_settings():
    """الحصول على إعدادات الدلال المميز"""
    return PremiumDallalSettings.get_settings()
