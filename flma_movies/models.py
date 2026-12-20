from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True)
    name_ar = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')

    class Meta:
        indexes = [models.Index(fields=['name'])]

    def __str__(self):
        return self.name_ar or self.name


class Movie(models.Model):
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    release_year = models.IntegerField()
    duration = models.IntegerField(help_text='المدة بالدقائق')
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    poster = models.ImageField(upload_to='flma/posters/', blank=True, null=True)
    backdrop = models.ImageField(upload_to='flma/backdrops/', blank=True, null=True)
    video_url = models.CharField(max_length=200, blank=True, null=True)
    trailer_url = models.CharField(max_length=200, blank=True, null=True)
    director = models.CharField(max_length=255, blank=True, default='')
    director_ar = models.CharField(max_length=255, blank=True, default='')
    cast = models.TextField(blank=True, default='')
    cast_ar = models.TextField(blank=True, default='')
    is_featured = models.BooleanField(default=False)
    view_count = models.IntegerField(default=0)
    genres = models.ManyToManyField(Genre, related_name='movies', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['title_ar']),
            models.Index(fields=['slug']),
            models.Index(fields=['release_year']),
            models.Index(fields=['rating']),
            models.Index(fields=['is_featured']),
            models.Index(fields=['created_at']),
            models.Index(fields=['-view_count']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title) or f'movie-{self.pk or "new"}'
        super().save(*args, **kwargs)

    @classmethod
    def get_recommendations_for_user(cls, user, limit=10):
        """توصيات بسيطة: الأعلى تقييماً باستثناء ما أضافه المستخدم للمفضلة."""
        qs = cls.objects.all()
        if user and user.is_authenticated:
            favorited = Favorite.objects.filter(user=user).values_list('movie_id', flat=True)
            qs = qs.exclude(id__in=favorited)
        return qs.order_by('-rating', '-view_count')[:limit]


class Series(models.Model):
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    release_year = models.IntegerField()
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    poster = models.ImageField(upload_to='flma/posters/', blank=True, null=True)
    backdrop = models.ImageField(upload_to='flma/backdrops/', blank=True, null=True)
    trailer_url = models.CharField(max_length=200, blank=True, null=True)
    director = models.CharField(max_length=255, blank=True, default='')
    director_ar = models.CharField(max_length=255, blank=True, default='')
    cast = models.TextField(blank=True, default='')
    cast_ar = models.TextField(blank=True, default='')
    is_featured = models.BooleanField(default=False)
    view_count = models.IntegerField(default=0)
    genres = models.ManyToManyField(Genre, related_name='series', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['title_ar']),
            models.Index(fields=['slug']),
            models.Index(fields=['release_year']),
            models.Index(fields=['rating']),
            models.Index(fields=['is_featured']),
            models.Index(fields=['created_at']),
            models.Index(fields=['-view_count']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title) or f'series-{self.pk or "new"}'
        super().save(*args, **kwargs)

    @classmethod
    def get_recommendations_for_user(cls, user, limit=10):
        qs = cls.objects.all()
        if user and user.is_authenticated:
            favorited = Favorite.objects.filter(user=user).values_list('series_id', flat=True)
            qs = qs.exclude(id__in=favorited)
        return qs.order_by('-rating', '-view_count')[:limit]


class Season(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='seasons')
    season_number = models.IntegerField()
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    poster = models.ImageField(upload_to='flma/posters/', blank=True, null=True)
    release_date = models.DateField(blank=True, null=True)

    class Meta:
        unique_together = ('series', 'season_number')
        ordering = ['season_number']

    def __str__(self):
        return f'{self.series.title} — {self.title or self.season_number}'

    @property
    def episode_count(self):
        return self.episodes.count()


class Episode(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='episodes')
    season = models.ForeignKey(Season, on_delete=models.CASCADE, related_name='episodes')
    episode_number = models.IntegerField()
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    description_ar = models.TextField(blank=True, default='')
    duration = models.IntegerField(help_text='المدة بالدقائق')
    thumbnail = models.ImageField(upload_to='flma/thumbnails/', blank=True, null=True)
    video_url = models.CharField(max_length=200)
    air_date = models.DateField(blank=True, null=True)
    view_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('season', 'episode_number')
        ordering = ['season', 'episode_number']

    def __str__(self):
        return f'{self.series.title} S{self.season.season_number}E{self.episode_number}'


class Subtitle(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='subtitles',
                              blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name='subtitles',
                                blank=True, null=True)
    language = models.CharField(max_length=5)
    subtitle_file = models.FileField(upload_to='flma/subtitles/', blank=True, null=True)
    subtitle_url = models.CharField(max_length=200, blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('movie', 'language'), ('episode', 'language')]

    def __str__(self):
        return f'{self.language} — {self.movie or self.episode}'


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_reviews')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='reviews', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='reviews', blank=True, null=True)
    rating = models.IntegerField()
    comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('user', 'movie'), ('user', 'series')]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} — {self.rating}/10'


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_favorites')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='favorited_by', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='favorited_by', blank=True, null=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('user', 'movie'), ('user', 'series')]
        ordering = ['-added_at']

    def __str__(self):
        return f'{self.user} ♥ {self.movie or self.series}'


class WatchHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_watch_history')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='watch_history', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='watch_history', blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE,
                                related_name='watch_history', blank=True, null=True)
    watched_at = models.DateTimeField(auto_now=True)
    progress = models.IntegerField(default=0)
    current_time = models.FloatField(default=0)
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-watched_at']

    def __str__(self):
        return f'{self.user} — {self.movie or self.episode or self.series}'


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('new_episode', 'حلقة جديدة'),
        ('new_movie', 'فيلم جديد'),
        ('comment', 'تعليق جديد'),
        ('like', 'إعجاب'),
        ('system', 'نظام'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES,
                                         default='system')
    title = models.CharField(max_length=255)
    message = models.TextField()
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='notifications', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='notifications', blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE,
                                related_name='notifications', blank=True, null=True)
    comment = models.ForeignKey('Comment', on_delete=models.CASCADE,
                                related_name='notifications', blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} — {self.title}'


class Comment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_comments')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='comments', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='comments', blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE,
                                related_name='comments', blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE,
                               related_name='replies', blank=True, null=True)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user}: {self.text[:50]}'


class CommentLike(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_comment_likes')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'comment')

    def __str__(self):
        return f'{self.user} likes comment {self.comment_id}'


class WatchRoom(models.Model):
    room_code = models.CharField(max_length=10, unique=True)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_hosted_rooms')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='watch_rooms', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='watch_rooms', blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE,
                                related_name='watch_rooms', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    current_time = models.FloatField(default=0)
    is_playing = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'غرفة {self.room_code}'

    @property
    def participant_count(self):
        return self.participants.count()


class RoomParticipant(models.Model):
    room = models.ForeignKey(WatchRoom, on_delete=models.CASCADE, related_name='participants')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_room_participations')
    joined_at = models.DateTimeField(auto_now_add=True)
    is_muted = models.BooleanField(default=False)
    video_enabled = models.BooleanField(default=False)

    class Meta:
        unique_together = ('room', 'user')

    def __str__(self):
        return f'{self.user} في {self.room.room_code}'


class Playlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='flma_playlists')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.name


class PlaylistItem(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='items')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE,
                              related_name='playlist_items', blank=True, null=True)
    series = models.ForeignKey(Series, on_delete=models.CASCADE,
                               related_name='playlist_items', blank=True, null=True)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE,
                                related_name='playlist_items', blank=True, null=True)
    order = models.IntegerField(default=0)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'added_at']

    def __str__(self):
        return f'{self.playlist.name} — عنصر {self.order}'
