from django.contrib import admin
from .models import Announcement, SportCategory, TrainerAccountRequest, Report, AdminNotification, Review
from users.models import Notification


@admin.register(SportCategory)
class SportCategoryAdmin(admin.ModelAdmin):
    """لوحة إدارة الأنشطة الرياضية"""
    list_display = ['name_ar', 'name_en', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name_ar', 'name_en']
    readonly_fields = ['created_at']


@admin.register(TrainerAccountRequest)
class TrainerAccountRequestAdmin(admin.ModelAdmin):
    """لوحة إدارة طلبات حسابات المدربين"""
    list_display = ['full_name', 'email', 'phone', 'specialty', 'status', 'created_at']
    list_filter = ['status', 'sport_category', 'created_at']
    search_fields = ['full_name', 'email', 'phone', 'username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    """لوحة إدارة الإعلانات"""
    list_display = ['title', 'priority', 'is_active', 'created_at']
    list_filter = ['priority', 'is_active', 'created_at']
    search_fields = ['title', 'content']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """لوحة إدارة الإشعارات"""
    list_display = ['trainee', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['title', 'message', 'trainee__username']
    readonly_fields = ['created_at']


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """لوحة إدارة التقارير"""
    list_display = ['title', 'report_type', 'status', 'generated_by', 'created_at']
    list_filter = ['report_type', 'status', 'created_at']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(AdminNotification)
class AdminNotificationAdmin(admin.ModelAdmin):
    """لوحة إدارة الإشعارات الإدارية"""
    list_display = ['title', 'notification_type', 'priority', 'recipient', 'is_read', 'created_at']
    list_filter = ['notification_type', 'priority', 'is_read', 'created_at']
    search_fields = ['title', 'message', 'recipient__username']
    readonly_fields = ['created_at']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """لوحة إدارة التقييمات"""
    list_display = ['reviewer', 'review_type', 'rating', 'is_approved', 'created_at']
    list_filter = ['review_type', 'rating', 'is_approved', 'created_at']
    search_fields = ['reviewer__username', 'comment']
    readonly_fields = ['created_at', 'updated_at']
