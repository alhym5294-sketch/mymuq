from django.contrib import admin
from .models import Cinema, Movie, Showtime, Booking, MovieReview, ComingSoonInterest, MovieMedia


@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'phone')
    search_fields = ('name', 'city')


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ('title', 'genre', 'duration_minutes', 'rating', 'is_now_showing', 'is_coming_soon')
    list_filter = ('is_now_showing', 'is_coming_soon', 'genre')
    search_fields = ('title', 'description')


@admin.register(Showtime)
class ShowtimeAdmin(admin.ModelAdmin):
    list_display = ('movie', 'cinema', 'date', 'time', 'price', 'seats_available')
    list_filter = ('date', 'cinema')
    search_fields = ('movie__title', 'cinema__name')


@admin.register(MovieReview)
class MovieReviewAdmin(admin.ModelAdmin):
    list_display = ('movie', 'user', 'rating', 'comment', 'created_at')
    list_filter = ('rating',)
    search_fields = ('movie__title', 'user__username')


@admin.register(ComingSoonInterest)
class ComingSoonInterestAdmin(admin.ModelAdmin):
    list_display = ('movie', 'user', 'created_at')
    search_fields = ('movie__title', 'user__username')


@admin.register(MovieMedia)
class MovieMediaAdmin(admin.ModelAdmin):
    list_display = ('movie', 'kind', 'title', 'created_at')
    list_filter = ('kind',)
    search_fields = ('movie__title', 'title')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'showtime', 'quantity', 'total_price', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'showtime__movie__title')
