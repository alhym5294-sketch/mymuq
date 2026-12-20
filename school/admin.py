from django.contrib import admin
from .models import SchoolUser, TeacherProfile, StudentProfile, Subject, ClassRoom


@admin.register(SchoolUser)
class SchoolUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'user_type', 'phone', 'is_active', 'created_at']
    list_filter = ['user_type', 'is_active', 'created_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ['school_user', 'specialization', 'qualification', 'experience_years', 'hire_date']
    list_filter = ['specialization', 'qualification', 'hire_date']
    search_fields = ['school_user__user__username', 'school_user__user__first_name', 'specialization']
    filter_horizontal = ['subjects']


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['school_user', 'grade', 'class_name', 'enrollment_date', 'parent_name']
    list_filter = ['grade', 'class_name', 'enrollment_date']
    search_fields = ['school_user__user__username', 'school_user__user__first_name', 'parent_name']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'hours_per_week', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'code']


@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ['grade', 'section', 'room_number', 'capacity', 'homeroom_teacher', 'is_active']
    list_filter = ['grade', 'is_active']
    search_fields = ['room_number', 'grade']
