from django.contrib import admin
from .models import TrainerProfile, TraineeLink, TrainingProgram, Exercise, DietPlan, DietMeal, Schedule


@admin.register(TrainerProfile)
class TrainerProfileAdmin(admin.ModelAdmin):
    """لوحة إدارة ملفات المدربين"""
    list_display = ['user', 'specialty', 'experience_years', 'created_at']
    list_filter = ['specialty', 'experience_years']
    search_fields = ['user__username', 'user__email']


@admin.register(TraineeLink)
class TraineeLinkAdmin(admin.ModelAdmin):
    """لوحة إدارة روابط المدربين بالمتدربين"""
    list_display = ['trainer', 'trainee', 'linked_at', 'is_active']
    list_filter = ['is_active', 'linked_at']
    search_fields = ['trainer__username', 'trainee__username']


class ExerciseInline(admin.TabularInline):
    """عرض التمارين ضمن البرنامج"""
    model = Exercise
    extra = 1


@admin.register(TrainingProgram)
class TrainingProgramAdmin(admin.ModelAdmin):
    """لوحة إدارة البرامج التدريبية"""
    list_display = ['name', 'trainer', 'program_type', 'difficulty_level', 'created_at']
    list_filter = ['program_type', 'difficulty_level', 'created_at']
    search_fields = ['name', 'trainer__username']
    inlines = [ExerciseInline]


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    """لوحة إدارة التمارين"""
    list_display = ['name', 'program', 'sets', 'reps', 'order']
    list_filter = ['program']
    search_fields = ['name']


class DietMealInline(admin.TabularInline):
    """عرض الوجبات ضمن الخطة الغذائية"""
    model = DietMeal
    extra = 1


@admin.register(DietPlan)
class DietPlanAdmin(admin.ModelAdmin):
    """لوحة إدارة الخطط الغذائية"""
    list_display = ['name', 'trainer', 'trainee', 'daily_calories', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'trainer__username', 'trainee__username']
    inlines = [DietMealInline]


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    """لوحة إدارة جداول التدريب"""
    list_display = ['trainer', 'day', 'start_time', 'end_time', 'activity', 'is_available']
    list_filter = ['day', 'is_available']
    search_fields = ['trainer__username', 'activity']
