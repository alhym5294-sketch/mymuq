from django.db import models
from django.utils.translation import gettext_lazy as _
from accounts.models import User


class Cinema(models.Model):
    """صالة سينما"""
    name = models.CharField(max_length=200, verbose_name=_('اسم الصالة'))
    city = models.CharField(max_length=100, verbose_name=_('المحافظة'))
    address = models.CharField(max_length=500, blank=True, verbose_name=_('العنوان'))
    phone = models.CharField(max_length=20, blank=True, verbose_name=_('الهاتف'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('صالة سينما')
        verbose_name_plural = _('صالات السينما')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.city}"


class Movie(models.Model):
    """فيلم"""
    title = models.CharField(max_length=300, verbose_name=_('العنوان'))
    description = models.TextField(blank=True, verbose_name=_('الوصف'))
    genre = models.CharField(max_length=100, blank=True, verbose_name=_('النوع'))
    duration_minutes = models.PositiveIntegerField(default=0, verbose_name=_('المدة (دقيقة)'))
    release_date = models.DateField(null=True, blank=True, verbose_name=_('تاريخ العرض'))
    poster = models.ImageField(upload_to='cinema/posters/', blank=True, null=True, verbose_name=_('البوستر'))
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0, verbose_name=_('التقييم'))
    is_now_showing = models.BooleanField(default=False, verbose_name=_('يعرض الآن'))
    is_coming_soon = models.BooleanField(default=False, verbose_name=_('قريباً'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('فيلم')
        verbose_name_plural = _('الأفلام')
        ordering = ['-is_now_showing', '-created_at']

    def __str__(self):
        return self.title


class Showtime(models.Model):
    """جلسة عرض"""
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='showtimes', verbose_name=_('الفيلم'))
    cinema = models.ForeignKey(Cinema, on_delete=models.CASCADE, related_name='showtimes', verbose_name=_('الصالة'))
    date = models.DateField(verbose_name=_('التاريخ'))
    time = models.TimeField(verbose_name=_('الوقت'))
    price = models.DecimalField(max_digits=10, decimal_places=0, default=0, verbose_name=_('سعر التذكرة (د.ع)'))
    seats_total = models.PositiveIntegerField(default=100, verbose_name=_('عدد المقاعد'))
    seats_booked = models.PositiveIntegerField(default=0, verbose_name=_('المقاعد المحجوزة'))

    class Meta:
        verbose_name = _('جلسة عرض')
        verbose_name_plural = _('جلسات العرض')
        ordering = ['date', 'time']

    def __str__(self):
        return f"{self.movie.title} - {self.cinema.name} - {self.date} {self.time}"

    @property
    def seats_available(self):
        return max(self.seats_total - self.seats_booked, 0)

    @property
    def is_full(self):
        return self.seats_available <= 0


class ComingSoonInterest(models.Model):
    """اهتمام المستخدم بفيلم «قريباً» — تذكير عند بدء العرض"""
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='interests', verbose_name=_('الفيلم'))
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cinema_interests', verbose_name=_('المستخدم'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('اهتمام بفيلم')
        verbose_name_plural = _('الاهتمامات بالأفلام')
        unique_together = ('movie', 'user')

    def __str__(self):
        return f'{self.user.username} → {self.movie.title}'


class MovieReview(models.Model):
    """تقييم فيلم من مستخدم"""
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='reviews', verbose_name=_('الفيلم'))
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cinema_reviews', verbose_name=_('المستخدم'))
    rating = models.PositiveSmallIntegerField(verbose_name=_('التقييم (1-5)'))
    comment = models.CharField(max_length=300, blank=True, verbose_name=_('تعليق'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('تقييم فيلم')
        verbose_name_plural = _('تقييمات الأفلام')
        unique_together = ('movie', 'user')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} — {self.movie.title} ({self.rating})'


class MovieMedia(models.Model):
    """وسائط فيلم: فيديو (إعلان/مقطع)، موسيقى، أو كتاب"""
    class Kind(models.TextChoices):
        VIDEO = 'VIDEO', _('فيديو')
        AUDIO = 'AUDIO', _('موسيقى')
        BOOK = 'BOOK', _('كتاب')

    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='media', verbose_name=_('الفيلم'))
    kind = models.CharField(max_length=10, choices=Kind.choices, verbose_name=_('النوع'))
    title = models.CharField(max_length=300, verbose_name=_('العنوان'))
    file = models.FileField(upload_to='cinema/media/', verbose_name=_('الملف'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('وسائط فيلم')
        verbose_name_plural = _('وسائط الأفلام')
        ordering = ['kind', '-created_at']

    def __str__(self):
        return f'{self.movie.title} — {self.get_kind_display()}: {self.title}'


class Booking(models.Model):
    """حجز تذاكر"""
    class Status(models.TextChoices):
        CONFIRMED = 'CONFIRMED', _('مؤكد')
        CANCELLED = 'CANCELLED', _('ملغي')

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cinema_bookings', verbose_name=_('المستخدم'))
    showtime = models.ForeignKey(Showtime, on_delete=models.CASCADE, related_name='bookings', verbose_name=_('الجلسة'))
    quantity = models.PositiveIntegerField(verbose_name=_('عدد التذاكر'))
    total_price = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name=_('الإجمالي'))
    seat_numbers = models.CharField(max_length=500, blank=True, verbose_name=_('أرقام المقاعد'))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED, verbose_name=_('الحالة'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('حجز')
        verbose_name_plural = _('الحجوزات')
        ordering = ['-created_at']

    def __str__(self):
        return f"حجز #{self.id} - {self.user.username} - {self.showtime}"
