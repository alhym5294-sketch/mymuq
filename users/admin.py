from django.contrib import admin
from .models import (
    TraineeProfile, Attendance, Progress, Subscription, Payment, AssignedProgram,
    LoyaltyPoints, PointsTransaction, Achievement, UserAchievement, Reward, RewardRedemption
)


@admin.register(TraineeProfile)
class TraineeProfileAdmin(admin.ModelAdmin):
    """لوحة إدارة ملفات المتدربين"""
    list_display = ['user', 'height', 'weight', 'age', 'created_at']
    search_fields = ['user__username', 'user__email']


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    """لوحة إدارة سجل الحضور"""
    list_display = ['trainee', 'date', 'time', 'status']
    list_filter = ['status', 'date']
    search_fields = ['trainee__username']


@admin.register(Progress)
class ProgressAdmin(admin.ModelAdmin):
    """لوحة إدارة سجل التقدم"""
    list_display = ['trainee', 'date', 'weight', 'body_fat', 'muscle_mass']
    list_filter = ['date']
    search_fields = ['trainee__username']


class PaymentInline(admin.TabularInline):
    """عرض المدفوعات ضمن الاشتراك"""
    model = Payment
    extra = 1
    readonly_fields = ['payment_date']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """لوحة إدارة الاشتراكات مع المعلومات المالية"""
    list_display = ['trainee', 'plan_type', 'price', 'paid_amount', 'get_remaining', 'is_paid', 'is_active', 'start_date']
    list_filter = ['plan_type', 'is_active', 'is_paid', 'start_date']
    search_fields = ['trainee__username']
    readonly_fields = ['price', 'created_at', 'updated_at']
    inlines = [PaymentInline]
    
    def get_remaining(self, obj):
        """المبلغ المتبقي للدفع"""
        return obj.get_remaining_amount()
    get_remaining.short_description = 'المتبقي (د.ع)'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """لوحة إدارة المدفوعات المالية"""
    list_display = ['trainee', 'amount', 'payment_method', 'subscription', 'payment_date', 'received_by']
    list_filter = ['payment_method', 'payment_date']
    search_fields = ['trainee__username']
    readonly_fields = ['payment_date']
    
    def save_model(self, request, obj, form, change):
        """حفظ المستخدم الحالي كمستلم للدفعة"""
        if not obj.received_by:
            obj.received_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(AssignedProgram)
class AssignedProgramAdmin(admin.ModelAdmin):
    """لوحة إدارة البرامج المخصصة"""
    list_display = ['trainee', 'program', 'trainer', 'assigned_at', 'is_active']
    list_filter = ['is_active', 'assigned_at']
    search_fields = ['trainee__username', 'program__name']


@admin.register(LoyaltyPoints)
class LoyaltyPointsAdmin(admin.ModelAdmin):
    """لوحة إدارة نقاط الولاء"""
    list_display = ['user', 'points', 'total_points_earned', 'total_points_redeemed', 'tier', 'created_at']
    list_filter = ['tier', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(PointsTransaction)
class PointsTransactionAdmin(admin.ModelAdmin):
    """لوحة إدارة معاملات النقاط"""
    list_display = ['loyalty', 'points', 'transaction_type', 'reason', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['loyalty__user__username', 'reason']
    readonly_fields = ['created_at']


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    """لوحة إدارة الإنجازات"""
    list_display = ['name_ar', 'achievement_type', 'points_reward', 'is_active', 'created_at']
    list_filter = ['achievement_type', 'is_active']
    search_fields = ['name', 'name_ar']


@admin.register(UserAchievement)
class UserAchievementAdmin(admin.ModelAdmin):
    """لوحة إدارة إنجازات المستخدم"""
    list_display = ['user', 'achievement', 'progress', 'is_completed', 'unlocked_at']
    list_filter = ['is_completed', 'unlocked_at']
    search_fields = ['user__username', 'achievement__name_ar']


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    """لوحة إدارة المكافآت"""
    list_display = ['name', 'reward_type', 'points_required', 'discount_percentage', 'is_active', 'created_at']
    list_filter = ['reward_type', 'is_active']
    search_fields = ['name', 'description']


@admin.register(RewardRedemption)
class RewardRedemptionAdmin(admin.ModelAdmin):
    """لوحة إدارة استبدال المكافآت"""
    list_display = ['user', 'reward', 'points_used', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'reward__name_ar']
    readonly_fields = ['created_at']
