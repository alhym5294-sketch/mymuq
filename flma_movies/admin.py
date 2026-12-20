from django.contrib import admin
from .models import (
    Genre, Movie, Series, Season, Episode, Subtitle,
    Review, Favorite, WatchHistory, Notification,
    Comment, CommentLike, WatchRoom, RoomParticipant,
    Playlist, PlaylistItem,
)


class SeasonInline(admin.TabularInline):
    model = Season
    extra = 0


class EpisodeInline(admin.TabularInline):
    model = Episode
    extra = 0


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'name_ar')
    search_fields = ('name', 'name_ar')


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ('title', 'title_ar', 'release_year', 'rating', 'is_featured', 'view_count')
    list_filter = ('is_featured', 'release_year', 'genres')
    search_fields = ('title', 'title_ar', 'director')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('genres',)


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ('title', 'title_ar', 'release_year', 'rating', 'is_featured', 'view_count')
    list_filter = ('is_featured', 'release_year', 'genres')
    search_fields = ('title', 'title_ar', 'director')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('genres',)
    inlines = [SeasonInline]


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ('title', 'series', 'season_number', 'release_date')
    list_filter = ('series',)
    inlines = [EpisodeInline]


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ('title', 'series', 'season', 'episode_number', 'duration', 'view_count')
    list_filter = ('series', 'season')
    search_fields = ('title', 'title_ar')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie', 'series', 'rating', 'created_at')
    list_filter = ('rating',)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie', 'series', 'episode', 'created_at')
    search_fields = ('text',)


@admin.register(WatchRoom)
class WatchRoomAdmin(admin.ModelAdmin):
    list_display = ('room_code', 'host', 'movie', 'is_active', 'created_at')
    list_filter = ('is_active',)


@admin.register(Playlist)
class PlaylistAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'is_public', 'updated_at')
    list_filter = ('is_public',)
