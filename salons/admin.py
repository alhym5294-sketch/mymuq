from django.contrib import admin
from .models import Salon, Service, WorkingHours, Booking, Review, Advertisement


@admin.register(Salon)
class SalonAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'salon_type', 'city', 'rating', 'status', 'is_featured']
    list_filter = ['salon_type', 'status', 'is_featured', 'city']
    search_fields = ['name', 'owner__username', 'address', 'phone']
    readonly_fields = ['rating', 'review_count', 'created_at', 'updated_at']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'salon', 'category', 'price', 'duration', 'is_active']
    list_filter = ['salon', 'category', 'is_active']
    search_fields = ['name', 'salon__name', 'description']


@admin.register(WorkingHours)
class WorkingHoursAdmin(admin.ModelAdmin):
    list_display = ['salon', 'day', 'open_time', 'close_time', 'is_closed']
    list_filter = ['day', 'is_closed']
    search_fields = ['salon__name']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['salon', 'customer', 'service', 'date', 'time', 'status']
    list_filter = ['status', 'date', 'salon']
    search_fields = ['customer__username', 'salon__name', 'service__name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['salon', 'customer', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['customer__username', 'salon__name', 'comment']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ['title', 'salon', 'ad_type', 'status', 'start_date', 'end_date', 'click_count']
    list_filter = ['ad_type', 'status', 'start_date']
    search_fields = ['title', 'salon__name', 'description']
    readonly_fields = ['click_count', 'created_at', 'updated_at']
