from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Governorate


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """لوحة إدارة المستخدمين المخصصة"""
    list_display = ['username', 'email', 'account_type', 'phone', 'country', 'governorate', 'is_active']
    list_filter = ['account_type', 'country', 'is_active', 'created_at']
    search_fields = ['username', 'email', 'phone']
    
    fieldsets = UserAdmin.fieldsets + (
        ('معلومات إضافية', {
            'fields': ('account_type', 'phone', 'country', 'governorate'),
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('معلومات إضافية', {
            'fields': ('account_type', 'phone', 'country', 'governorate'),
        }),
    )


@admin.register(Governorate)
class GovernorateAdmin(admin.ModelAdmin):
    """لوحة إدارة المحافظات"""
    list_display = ['name', 'code']
    search_fields = ['name', 'code']
