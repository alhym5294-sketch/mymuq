from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.http import JsonResponse
from .models import Cinema, Movie, Showtime, Booking, MovieReview, ComingSoonInterest, MovieMedia
from accounts.models import User as AccountsUser


def _cu(request):
    """حساب Cinema مرتبط بـ accounts.User أو None"""
    u = getattr(request, 'user', None)
    return u if isinstance(u, AccountsUser) else None


def cinema_home(request):
    """الصفحة الرئيسية للسينما"""
    now_showing = Movie.objects.filter(is_now_showing=True)
    coming_soon = Movie.objects.filter(is_coming_soon=True, is_now_showing=False)
    cinemas = Cinema.objects.all()
    upcoming_count = Showtime.objects.filter(date__gte=timezone.localdate()).count()

    genre = request.GET.get('genre', '')
    search = request.GET.get('q', '').strip()
    city = request.GET.get('city', '').strip()
    sort = request.GET.get('sort', 'default')
    today = timezone.localdate()
    if genre:
        now_showing = now_showing.filter(genre__icontains=genre)
        coming_soon = coming_soon.filter(genre__icontains=genre)
    if search:
        now_showing = now_showing.filter(
            Q(title__icontains=search) | Q(description__icontains=search))
        coming_soon = coming_soon.filter(
            Q(title__icontains=search) | Q(description__icontains=search))
    if city:
        now_showing = now_showing.filter(
            showtimes__cinema__city=city, showtimes__date__gte=today).distinct()
        coming_soon = coming_soon.none()

    # الترتيب
    if sort == 'rating':
        now_showing = now_showing.order_by('-rating', '-release_date')
        coming_soon = coming_soon.order_by('-release_date')
    elif sort == 'newest':
        now_showing = now_showing.order_by('-release_date')
        coming_soon = coming_soon.order_by('-release_date')
    elif sort == 'title':
        now_showing = now_showing.order_by('title')
        coming_soon = coming_soon.order_by('title')

    genres = Movie.objects.exclude(genre='').values_list('genre', flat=True).distinct()
    cities = Cinema.objects.exclude(city='').values_list('city', flat=True).distinct().order_by('city')

    # أقرب جلسة قادمة لكل فيلم معروض الآن
    movie_ids = list(now_showing.values_list('id', flat=True))
    next_show = {}
    if movie_ids:
        for st in (Showtime.objects
                   .filter(movie_id__in=movie_ids, date__gte=today)
                   .select_related('cinema')
                   .order_by('date', 'time')):
            next_show.setdefault(st.movie_id, st)
    for m in now_showing:
        m.next_showtime = next_show.get(m.id)

    cinemas = Cinema.objects.annotate(
        upcoming=Count('showtimes', filter=Q(showtimes__date__gte=today), distinct=True)
    )

    # جلسات اليوم — شريط سريع على الرئيسية
    today_showtimes = (Showtime.objects
                       .filter(date=timezone.localdate())
                       .select_related('movie', 'cinema')
                       .order_by('time'))
    if city:
        today_showtimes = today_showtimes.filter(cinema__city=city)
    today_showtimes = today_showtimes[:12]

    context = {
        'now_showing': now_showing,
        'coming_soon': coming_soon,
        'cinemas': cinemas,
        'genres': genres,
        'selected_genre': genre,
        'search': search,
        'city': city,
        'sort': sort,
        'cities': cities,
        'next_show': next_show,
        'upcoming_count': upcoming_count,
        'today_showtimes': today_showtimes,
        'stats': {
            'movies': Movie.objects.filter(is_now_showing=True).count(),
            'showtimes_week': Showtime.objects.filter(
                date__gte=today, date__lte=today + timezone.timedelta(days=7)).count(),
            'cinemas': Cinema.objects.count(),
            'bookings': Booking.objects.filter(status='CONFIRMED').count(),
        },
        'interested_ids': set(
            ComingSoonInterest.objects.filter(user_id=_cu(request).id)
            .values_list('movie_id', flat=True)) if _cu(request) else set(),
    }
    return render(request, 'cinema/home.html', context)


def movie_detail(request, movie_id):
    """تفاصيل فيلم + جلسات العرض القادمة"""
    movie = get_object_or_404(Movie, id=movie_id)
    today = timezone.localdate()
    date_filter = request.GET.get('when', 'all')
    showtimes = (Showtime.objects
                 .filter(movie=movie, date__gte=today)
                 .select_related('cinema'))
    if date_filter == 'today':
        showtimes = showtimes.filter(date=today)
    elif date_filter == 'tomorrow':
        showtimes = showtimes.filter(date=today + timezone.timedelta(days=1))
    elif date_filter == 'week':
        showtimes = showtimes.filter(date__lte=today + timezone.timedelta(days=7))
    showtimes = showtimes.order_by('date', 'time')

    cu = _cu(request)
    user_bookings = []
    if cu:
        user_bookings = Booking.objects.filter(
            user=cu, showtime__movie=movie, status='CONFIRMED'
        ).select_related('showtime__cinema')

    reviews = movie.reviews.select_related('user')[:20]
    avg_rating = movie.reviews.aggregate(a=Avg('rating'))['a']
    user_review = None
    if cu:
        user_review = movie.reviews.filter(user=cu).first()

    user_interested = (cu is not None and
                       ComingSoonInterest.objects.filter(movie=movie, user=cu).exists())

    # توزيع التقييمات + أفلام مشابهة
    rating_dist = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    for r_ in movie.reviews.values_list('rating', flat=True):
        if r_ in rating_dist:
            rating_dist[r_] += 1
    rating_total = sum(rating_dist.values()) or 1
    rating_bars = [{'star': s, 'count': rating_dist[s],
                    'pct': round(rating_dist[s] * 100 / rating_total)}
                   for s in (5, 4, 3, 2, 1)]
    related = (Movie.objects
               .filter(is_now_showing=True, genre=movie.genre)
               .exclude(id=movie.id)[:4])

    media = movie.media.all()
    media_by_kind = {
        'VIDEO': [m for m in media if m.kind == 'VIDEO'],
        'AUDIO': [m for m in media if m.kind == 'AUDIO'],
        'BOOK': [m for m in media if m.kind == 'BOOK'],
    }

    context = {
        'movie': movie,
        'showtimes': showtimes,
        'user_bookings': user_bookings,
        'date_filter': date_filter,
        'today': today,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'reviews_count': movie.reviews.count(),
        'user_review': user_review,
        'user_interested': user_interested,
        'rating_bars': rating_bars,
        'related': related,
        'media_by_kind': media_by_kind,
    }
    return render(request, 'cinema/movie_detail.html', context)


@login_required
def coming_soon_interest(request, movie_id):
    """تبديل «ذكّرني» لفيلم قريب"""
    cu = _cu(request)
    if cu is None:
        messages.error(request, 'هذه الميزة تتطلب حساب مستخدمين النظام')
        return redirect('cinema:home')
    movie = get_object_or_404(Movie, id=movie_id)
    interest, created = ComingSoonInterest.objects.get_or_create(
        movie=movie, user=cu)
    if not created:
        interest.delete()
        messages.success(request, f'تم إلغاء التذكير بـ«{movie.title}»')
    else:
        messages.success(request, f'🔔 سنذكّرك عند بدء عرض «{movie.title}»')
    from django.utils.http import url_has_allowed_host_and_scheme
    ref = request.POST.get('next') or ''
    if not url_has_allowed_host_and_scheme(ref, allowed_hosts={request.get_host()}):
        ref = request.META.get('HTTP_REFERER') or ''
    if not url_has_allowed_host_and_scheme(ref, allowed_hosts={request.get_host()}):
        ref = 'cinema:home'
    return redirect(ref)


@login_required
def movie_review(request, movie_id):
    """إضافة/تعديل تقييم فيلم"""
    cu = _cu(request)
    if cu is None:
        messages.error(request, 'هذه الميزة تتطلب حساب مستخدمين النظام')
        return redirect('cinema:movie_detail', movie_id=movie_id)
    if request.method != 'POST':
        return redirect('cinema:movie_detail', movie_id=movie_id)
    movie = get_object_or_404(Movie, id=movie_id)
    try:
        rating = int(request.POST.get('rating', 0))
    except (TypeError, ValueError):
        rating = 0
    if rating < 1 or rating > 5:
        messages.error(request, 'التقييم يجب أن يكون بين 1 و 5')
        return redirect('cinema:movie_detail', movie_id=movie_id)
    MovieReview.objects.update_or_create(
        movie=movie, user=cu,
        defaults={'rating': rating,
                  'comment': request.POST.get('comment', '').strip()[:300]})
    messages.success(request, 'شكراً لتقييمك الفيلم ⭐')
    return redirect('cinema:movie_detail', movie_id=movie_id)


@login_required
def book_showtime(request, showtime_id):
    """حجز تذاكر لجلسة عرض"""
    cu = _cu(request)
    if cu is None:
        messages.error(request, 'الحجز يتطلب حساب مستخدمين النظام')
        return redirect('cinema:home')
    showtime = get_object_or_404(Showtime.objects.select_related('movie', 'cinema'), id=showtime_id)

    if showtime.date < timezone.localdate() or showtime.is_full:
        messages.error(request, 'هذه الجلسة غير متاحة للحجز')
        return redirect('cinema:movie_detail', movie_id=showtime.movie_id)

    # ===== خريطة المقاعد =====
    COLS = 12
    rows = (showtime.seats_total + COLS - 1) // COLS
    letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

    def seat_label(r, c):
        return f'{letters[r]}{c + 1}'

    occupied = set()
    for bn in (Booking.objects
               .filter(showtime=showtime, status='CONFIRMED')
               .values_list('seat_numbers', flat=True)):
        for s in (bn or '').split(','):
            s = s.strip()
            if s:
                occupied.add(s)

    seat_map = [
        [seat_label(r, c) for c in range(COLS)]
        for r in range(rows)
    ]
    # إخفاء المقاعد الزائدة عن سعة القاعة
    seat_map = [row[:max(0, showtime.seats_total - r * COLS)] if r * COLS < showtime.seats_total else [] for r, row in enumerate(seat_map)]
    seat_map = [row for row in seat_map if row]

    if request.method == 'POST':
        seats = [s.strip() for s in request.POST.getlist('seats') if s.strip()]
        valid_labels = {seat_label(r, c) for r, row in enumerate(seat_map) for c in range(len(row))}
        bad = [s for s in seats if s not in valid_labels or s in occupied]
        seats = list(dict.fromkeys(seats))

        if not seats:
            messages.error(request, 'اختر مقعداً واحداً على الأقل')
        elif bad:
            messages.error(request, 'بعض المقاعد المختارة غير متاحة')
        elif len(seats) > showtime.seats_available or len(seats) > 10:
            messages.error(request, f'يمكن حجز حتى {min(showtime.seats_available, 10)} مقاعد فقط')
        else:
            with transaction.atomic():
                locked = Showtime.objects.select_for_update().get(id=showtime.id)
                if locked.seats_available < len(seats):
                    messages.error(request, f'المقاعد المتاحة {locked.seats_available} فقط')
                else:
                    total = locked.price * len(seats)
                    Booking.objects.create(
                        user=cu,
                        showtime=locked,
                        quantity=len(seats),
                        total_price=total,
                        seat_numbers=','.join(seats),
                        status='CONFIRMED',
                    )
                    locked.seats_booked += len(seats)
                    locked.save(update_fields=['seats_booked'])
                    messages.success(request, f'تم حجز {len(seats)} تذكرة ({", ".join(seats)}) — الإجمالي: {total} د.ع')
                    return redirect('cinema:my_bookings')

    context = {
        'showtime': showtime,
        'seat_map': seat_map,
        'occupied': occupied,
        'max_qty': min(showtime.seats_available, 10),
    }
    return render(request, 'cinema/book.html', context)


@login_required
def my_bookings(request):
    """حجوزات المستخدم"""
    bookings = (Booking.objects
                .filter(user=_cu(request))
                .select_related('showtime__movie', 'showtime__cinema')
                .order_by('-created_at'))
    context = {'bookings': bookings, 'today': timezone.localdate()}
    return render(request, 'cinema/my_bookings.html', context)


@login_required
def booking_ticket(request, booking_id):
    """تذكرة حجز قابلة للطباعة"""
    booking = get_object_or_404(
        Booking.objects.select_related('showtime__movie', 'showtime__cinema'),
        id=booking_id)
    cu = _cu(request)
    if (cu is None or booking.user_id != cu.id) and not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية')
        return redirect('cinema:my_bookings')

    # QR حقيقي يحتوي بيانات التذكرة
    qr_b64 = ''
    try:
        import qrcode, io, base64
        payload = (f'CINEMA|{booking.id}|{booking.showtime.movie.title}|'
                   f'{booking.showtime.date}|{booking.showtime.time}|'
                   f'{booking.seat_numbers}|{booking.user.username}')
        qr = qrcode.QRCode(box_size=8, border=2)
        qr.add_data(payload)
        qr.make(fit=True)
        buf = io.BytesIO()
        qr.make_image(fill_color='#1f2937', back_color='white').save(buf, 'PNG')
        qr_b64 = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        pass

    return render(request, 'cinema/ticket.html', {'booking': booking, 'qr_b64': qr_b64})


@login_required
def cancel_booking(request, booking_id):
    """إلغاء حجز"""
    if request.method != 'POST':
        return redirect('cinema:my_bookings')

    booking = get_object_or_404(Booking, id=booking_id, user=_cu(request), status='CONFIRMED')
    if booking.showtime.date < timezone.localdate():
        messages.error(request, 'لا يمكن إلغاء حجز لجلسة فاتت')
        return redirect('cinema:my_bookings')

    with transaction.atomic():
        booking.status = 'CANCELLED'
        booking.save(update_fields=['status'])
        showtime = Showtime.objects.select_for_update().get(id=booking.showtime_id)
        showtime.seats_booked = max(showtime.seats_booked - booking.quantity, 0)
        showtime.save(update_fields=['seats_booked'])

    messages.success(request, 'تم إلغاء الحجز وإرجاع المقاعد')
    return redirect('cinema:my_bookings')


@login_required
def cinema_super_admin(request):
    """لوحة إدارة السينما للسوبر أدمن"""
    if not request.user.is_superuser:
        messages.error(request, 'ليس لديك صلاحية')
        return redirect('cinema:home')

    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'add_movie':
                Movie.objects.create(
                    title=request.POST.get('title', '').strip(),
                    description=request.POST.get('description', '').strip(),
                    genre=request.POST.get('genre', '').strip(),
                    duration_minutes=int(request.POST.get('duration_minutes') or 0),
                    release_date=request.POST.get('release_date') or None,
                    poster=request.FILES.get('poster'),
                    rating=request.POST.get('rating') or 0,
                    is_now_showing='is_now_showing' in request.POST,
                    is_coming_soon='is_coming_soon' in request.POST,
                )
                messages.success(request, 'تمت إضافة الفيلم')
            elif action == 'add_showtime':
                Showtime.objects.create(
                    movie_id=int(request.POST.get('movie')),
                    cinema_id=int(request.POST.get('cinema')),
                    date=request.POST.get('date'),
                    time=request.POST.get('time'),
                    price=int(request.POST.get('price') or 0),
                    seats_total=int(request.POST.get('seats_total') or 100),
                )
                messages.success(request, 'تمت إضافة الجلسة')
            elif action == 'add_cinema':
                Cinema.objects.create(
                    name=request.POST.get('name', '').strip(),
                    city=request.POST.get('city', '').strip(),
                    address=request.POST.get('address', '').strip(),
                    phone=request.POST.get('phone', '').strip(),
                )
                messages.success(request, 'تمت إضافة الصالة')
            elif action == 'toggle_movie':
                m = Movie.objects.get(id=int(request.POST.get('movie_id')))
                m.is_now_showing = not m.is_now_showing
                m.save(update_fields=['is_now_showing'])
                messages.success(request, f'تم {"إيقاف" if not m.is_now_showing else "تفعيل"} عرض «{m.title}»')
            elif action == 'delete_movie':
                m = Movie.objects.get(id=int(request.POST.get('movie_id')))
                title = m.title
                m.delete()
                messages.success(request, f'تم حذف «{title}»')
            elif action == 'delete_showtime':
                st = Showtime.objects.get(id=int(request.POST.get('showtime_id')))
                st.delete()
                messages.success(request, 'تم حذف الجلسة')
            elif action == 'cancel_booking':
                b = Booking.objects.select_related('showtime').get(id=int(request.POST.get('booking_id')))
                if b.status == 'CONFIRMED':
                    with transaction.atomic():
                        b.status = 'CANCELLED'
                        b.save(update_fields=['status'])
                        st = Showtime.objects.select_for_update().get(id=b.showtime_id)
                        st.seats_booked = max(st.seats_booked - b.quantity, 0)
                        st.save(update_fields=['seats_booked'])
                    messages.success(request, f'تم إلغاء الحجز #{b.id}')
            elif action == 'add_media':
                media_file = request.FILES.get('file')
                if not media_file:
                    raise ValueError('يرجى اختيار ملف')
                MovieMedia.objects.create(
                    movie_id=int(request.POST.get('movie')),
                    kind=request.POST.get('kind'),
                    title=request.POST.get('title', '').strip() or media_file.name,
                    file=media_file,
                )
                messages.success(request, 'تم رفع الوسائط بنجاح')
            elif action == 'delete_media':
                media = MovieMedia.objects.get(id=int(request.POST.get('media_id')))
                media.file.delete(save=False)
                media.delete()
                messages.success(request, 'تم حذف الوسائط')
        except Exception as e:
            messages.error(request, f'حدث خطأ: {e}')
        return redirect('cinema:super_admin')

    context = {
        'movies': Movie.objects.all()[:50],
        'cinemas': Cinema.objects.all(),
        'showtimes': Showtime.objects.select_related('movie', 'cinema').order_by('-date', '-time')[:50],
        'bookings_count': Booking.objects.count(),
        'total_revenue': sum(b.total_price for b in Booking.objects.filter(status='CONFIRMED')),
        'recent_bookings': (Booking.objects
                            .select_related('user', 'showtime__movie', 'showtime__cinema')
                            .order_by('-created_at')[:30]),
        'media_items': (MovieMedia.objects
                        .select_related('movie')
                        .order_by('-created_at')[:50]),
    }
    return render(request, 'cinema/super_admin.html', context)
