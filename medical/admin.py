from django.contrib import admin
from .models import (
    MedicalProfile, Doctor, Union, DoctorUnion,
    Appointment, AvailableSlot, Prescription, Medication,
    MedicalTest, TestResult,
    VitalSigns, MedicalRecord, Immunization, AllergyRecord,
    MedicalReport, DailyStats, DoctorPerformance
)


@admin.register(MedicalProfile)
class MedicalProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'medical_id', 'blood_type', 'gender', 'phone', 'created_at']
    list_filter = ['blood_type', 'gender', 'created_at']
    search_fields = ['user__username', 'medical_id', 'phone']


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ['user', 'license_number', 'specialty', 'rating', 'is_available', 'created_at']
    list_filter = ['specialty', 'is_available', 'created_at']
    search_fields = ['user__username', 'license_number', 'specialty']


@admin.register(Union)
class UnionAdmin(admin.ModelAdmin):
    list_display = ['name', 'manager', 'license_number', 'total_doctors', 'total_patients', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'license_number']


@admin.register(DoctorUnion)
class DoctorUnionAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'union', 'pin_code', 'join_date', 'is_active']
    list_filter = ['is_active', 'join_date']
    search_fields = ['doctor__user__username', 'union__name', 'pin_code']


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['patient', 'doctor', 'appointment_date', 'status', 'created_at']
    list_filter = ['status', 'appointment_date', 'created_at']
    search_fields = ['patient__username', 'doctor__user__username', 'reason']
    date_hierarchy = 'appointment_date'


@admin.register(AvailableSlot)
class AvailableSlotAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'date', 'start_time', 'end_time', 'is_available']
    list_filter = ['date', 'is_available']
    search_fields = ['doctor__user__username']


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ['patient', 'doctor', 'diagnosis', 'is_follow_up', 'created_at']
    list_filter = ['is_follow_up', 'created_at']
    search_fields = ['patient__username', 'doctor__user__username', 'diagnosis']


@admin.register(Medication)
class MedicationAdmin(admin.ModelAdmin):
    list_display = ['prescription', 'name', 'dosage', 'frequency', 'duration']
    search_fields = ['name', 'prescription__diagnosis']


@admin.register(MedicalTest)
class MedicalTestAdmin(admin.ModelAdmin):
    list_display = ['patient', 'doctor', 'test_type', 'test_name', 'status', 'test_date', 'created_at']
    list_filter = ['test_type', 'status', 'test_date', 'created_at']
    search_fields = ['patient__username', 'doctor__user__username', 'test_name', 'reason']


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ['medical_test', 'parameter', 'value', 'unit', 'is_abnormal']
    list_filter = ['is_abnormal']
    search_fields = ['parameter', 'value']


@admin.register(VitalSigns)
class VitalSignsAdmin(admin.ModelAdmin):
    list_display = ['patient', 'blood_pressure_systolic', 'heart_rate', 'temperature', 'recorded_at']
    list_filter = ['recorded_at']
    search_fields = ['patient__username']


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ['patient', 'doctor', 'record_type', 'diagnosis', 'created_at']
    list_filter = ['record_type', 'created_at']
    search_fields = ['patient__username', 'diagnosis']


@admin.register(Immunization)
class ImmunizationAdmin(admin.ModelAdmin):
    list_display = ['patient', 'vaccine_name', 'administration_date', 'dose', 'next_dose_date']
    list_filter = ['administration_date', 'vaccine_type']
    search_fields = ['patient__username', 'vaccine_name']


@admin.register(AllergyRecord)
class AllergyRecordAdmin(admin.ModelAdmin):
    list_display = ['patient', 'allergen', 'allergy_type', 'severity', 'is_active']
    list_filter = ['allergy_type', 'severity', 'is_active']
    search_fields = ['patient__username', 'allergen']


@admin.register(MedicalReport)
class MedicalReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'report_type', 'generated_by', 'start_date', 'end_date', 'status']
    list_filter = ['report_type', 'status', 'created_at']
    search_fields = ['title']


@admin.register(DailyStats)
class DailyStatsAdmin(admin.ModelAdmin):
    list_display = ['date', 'total_patients', 'total_doctors', 'total_appointments', 'total_revenue']
    list_filter = ['date']
    date_hierarchy = 'date'


@admin.register(DoctorPerformance)
class DoctorPerformanceAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'period', 'start_date', 'end_date', 'total_appointments', 'total_revenue']
    list_filter = ['period', 'start_date']
    search_fields = ['doctor__user__username']
