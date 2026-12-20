from rest_framework import serializers
from django.contrib.auth import get_user_model
from flma_movies.models import (
    Movie, Series, Season, Episode, Genre,
    Review, Favorite, WatchHistory, Notification,
    Comment, CommentLike, WatchRoom, RoomParticipant
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'avatar']
        read_only_fields = ['id']

    def get_avatar(self, obj):
        return getattr(obj, 'avatar', None)


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'name_ar', 'description']


class MovieListSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    poster_url = serializers.SerializerMethodField()

    class Meta:
        model = Movie
        fields = [
            'id', 'title', 'title_ar', 'slug', 'release_year',
            'rating', 'poster', 'poster_url', 'genres', 'is_featured',
            'view_count', 'duration'
        ]
        read_only_fields = ['rating', 'view_count']

    def get_poster_url(self, obj):
        if obj.poster:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.poster.url)
        return None


class MovieDetailSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    poster_url = serializers.SerializerMethodField()
    backdrop_url = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    watch_progress = serializers.SerializerMethodField()

    class Meta:
        model = Movie
        fields = [
            'id', 'title', 'title_ar', 'slug', 'description',
            'description_ar', 'release_year', 'duration', 'rating',
            'poster', 'poster_url', 'backdrop', 'backdrop_url',
            'video_url', 'trailer_url', 'genres', 'director',
            'director_ar', 'cast', 'cast_ar', 'is_featured',
            'view_count', 'created_at', 'updated_at',
            'is_favorite', 'user_rating', 'watch_progress'
        ]

    def get_poster_url(self, obj):
        if obj.poster:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.poster.url)
        return None

    def get_backdrop_url(self, obj):
        if obj.backdrop:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.backdrop.url)
        return None

    def get_is_favorite(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(
                user=request.user, movie=obj
            ).exists()
        return False

    def get_user_rating(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                review = Review.objects.get(user=request.user, movie=obj)
                return review.rating
            except Review.DoesNotExist:
                return None
        return None

    def get_watch_progress(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                history = WatchHistory.objects.get(user=request.user, movie=obj)
                return {
                    'progress': history.progress,
                    'current_time': history.current_time,
                    'completed': history.completed
                }
            except WatchHistory.DoesNotExist:
                return None
        return None


class SeriesListSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    poster_url = serializers.SerializerMethodField()

    class Meta:
        model = Series
        fields = [
            'id', 'title', 'title_ar', 'slug', 'release_year',
            'rating', 'poster', 'poster_url', 'genres', 'is_featured',
            'view_count'
        ]
        read_only_fields = ['rating', 'view_count']

    def get_poster_url(self, obj):
        if obj.poster:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.poster.url)
        return None


class SeriesDetailSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    poster_url = serializers.SerializerMethodField()
    backdrop_url = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    seasons = serializers.SerializerMethodField()

    class Meta:
        model = Series
        fields = [
            'id', 'title', 'title_ar', 'slug', 'description',
            'description_ar', 'release_year', 'rating',
            'poster', 'poster_url', 'backdrop', 'backdrop_url',
            'trailer_url', 'genres', 'director', 'director_ar',
            'cast', 'cast_ar', 'is_featured', 'view_count',
            'created_at', 'updated_at', 'is_favorite',
            'user_rating', 'seasons'
        ]

    def get_poster_url(self, obj):
        if obj.poster:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.poster.url)
        return None

    def get_backdrop_url(self, obj):
        if obj.backdrop:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.backdrop.url)
        return None

    def get_is_favorite(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(
                user=request.user, series=obj
            ).exists()
        return False

    def get_user_rating(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                review = Review.objects.get(user=request.user, series=obj)
                return review.rating
            except Review.DoesNotExist:
                return None
        return None

    def get_seasons(self, obj):
        seasons = obj.seasons.all()
        return SeasonSerializer(seasons, many=True, context=self.context).data


class SeasonSerializer(serializers.ModelSerializer):
    episode_count = serializers.ReadOnlyField()
    poster_url = serializers.SerializerMethodField()

    class Meta:
        model = Season
        fields = [
            'id', 'season_number', 'title', 'title_ar',
            'description', 'description_ar', 'poster',
            'poster_url', 'release_date', 'episode_count'
        ]

    def get_poster_url(self, obj):
        if obj.poster:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.poster.url)
        return None


class EpisodeSerializer(serializers.ModelSerializer):
    thumbnail_url = serializers.SerializerMethodField()
    watch_progress = serializers.SerializerMethodField()

    class Meta:
        model = Episode
        fields = [
            'id', 'episode_number', 'title', 'title_ar',
            'description', 'description_ar', 'duration',
            'thumbnail', 'thumbnail_url', 'video_url',
            'air_date', 'view_count', 'created_at',
            'watch_progress'
        ]

    def get_thumbnail_url(self, obj):
        if obj.thumbnail:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.thumbnail.url)
        return None

    def get_watch_progress(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                history = WatchHistory.objects.get(
                    user=request.user,
                    episode=obj
                )
                return {
                    'progress': history.progress,
                    'current_time': history.current_time,
                    'completed': history.completed
                }
            except WatchHistory.DoesNotExist:
                return None
        return None


class ReviewSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'user', 'rating', 'comment',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


class FavoriteSerializer(serializers.ModelSerializer):
    movie = MovieListSerializer(read_only=True)
    series = SeriesListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ['id', 'movie', 'series', 'added_at']
        read_only_fields = ['user', 'added_at']


class WatchHistorySerializer(serializers.ModelSerializer):
    movie = MovieListSerializer(read_only=True)
    series = SeriesListSerializer(read_only=True)
    episode = EpisodeSerializer(read_only=True)

    class Meta:
        model = WatchHistory
        fields = [
            'id', 'movie', 'series', 'episode',
            'watched_at', 'progress', 'current_time',
            'completed'
        ]
        read_only_fields = ['user', 'watched_at']


class NotificationSerializer(serializers.ModelSerializer):
    movie = MovieListSerializer(read_only=True)
    series = SeriesListSerializer(read_only=True)
    episode = EpisodeSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'title', 'message',
            'movie', 'series', 'episode', 'is_read',
            'created_at'
        ]
        read_only_fields = ['user', 'created_at']


class CommentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    likes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            'id', 'user', 'movie', 'series', 'episode',
            'parent', 'text', 'created_at', 'updated_at',
            'replies', 'likes_count', 'is_liked'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']

    def get_replies(self, obj):
        replies = obj.replies.all()
        return CommentSerializer(replies, many=True, context=self.context).data

    def get_likes_count(self, obj):
        return obj.likes.count()

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return CommentLike.objects.filter(
                user=request.user, comment=obj
            ).exists()
        return False


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("ط§ط³ظ… ط§ظ„ظ…ط³طھط®ط¯ظ… ظ…ظˆط¬ظˆط¯ ط¨ط§ظ„ظپط¹ظ„")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("ط§ظ„ط¨ط±ظٹط¯ ط§ظ„ط¥ظ„ظƒطھط±ظˆظ†ظٹ ظ…ظˆط¬ظˆط¯ ط¨ط§ظ„ظپط¹ظ„")
        return value


class RoomParticipantSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = RoomParticipant
        fields = ['id', 'user', 'joined_at', 'is_muted', 'video_enabled']
        read_only_fields = ['id', 'user', 'joined_at']


class WatchRoomSerializer(serializers.ModelSerializer):
    host = UserSerializer(read_only=True)
    participant_count = serializers.ReadOnlyField()
    participants = RoomParticipantSerializer(many=True, read_only=True)

    class Meta:
        model = WatchRoom
        fields = [
            'id', 'room_code', 'host', 'movie', 'series', 'episode',
            'is_active', 'current_time', 'is_playing',
            'participant_count', 'participants', 'created_at'
        ]
        read_only_fields = ['id', 'room_code', 'host', 'is_active', 'created_at']

    def validate(self, attrs):
        if not any([attrs.get('movie'), attrs.get('series'), attrs.get('episode')]):
            raise serializers.ValidationError('ظٹط¬ط¨ ط±ط¨ط· ط§ظ„ط؛ط±ظپط© ط¨ظپظٹظ„ظ… ط£ظˆ ظ…ط³ظ„ط³ظ„ ط£ظˆ ط­ظ„ظ‚ط©.')
        return attrs

