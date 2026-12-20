# -*- coding: utf-8 -*-
"""
DALAL GLOBAL GYM - World Gym & Fitness Directory
Views for global gym and fitness club directory
"""

import json

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db.models import Q, Avg
from django.views.decorators.http import require_POST

from .global_gym_models import (
    GlobalGymCountry as Country,
    GlobalGymCity as City,
    GymCategory,
    GlobalGym,
    GymImage,
    GymReview,
    GymFavorite,
)


def _get_user_country_code(request):
    """Resolve the visitor's country ISO code.

    Priority: explicit session choice -> logged-in user's profile country
    -> default 'IQ'.
    """
    session_country = request.session.get('user_country')
    if session_country:
        return session_country

    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        try:
            profile = getattr(user, 'profile', None)
            country = getattr(profile, 'country', None) if profile else None
            if country is not None:
                code = (getattr(country, 'code', '') or '').strip().upper()
                if Country.objects.filter(iso_code=code[:2], is_active=True).exists():
                    return code[:2]
        except Exception:
            pass

    return 'IQ'


def global_gym_directory(request):
    """الدليل العالمي للأندية الرياضية"""
    # Get filters
    country_code = request.GET.get('country', '').strip()
    city_slug = request.GET.get('city', '').strip()
    category_type = request.GET.get('category', '').strip()
    search_query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'rating')
    view_type = request.GET.get('view', 'domestic')  # domestic or international
    
    # Base queryset - only active and verified gyms
    gyms_qs = GlobalGym.objects.filter(
        status='active',
        is_verified=True
    ).select_related('country', 'city', 'category').prefetch_related('images')
    
    # Resolve the visitor's country once (session > profile > default)
    user_country = _get_user_country_code(request)

    # Apply view type filter
    if view_type == 'domestic':
        gyms_qs = gyms_qs.filter(country__iso_code=user_country)
    elif view_type == 'international':
        gyms_qs = gyms_qs.exclude(country__iso_code=user_country)
    
    # Apply country filter
    if country_code:
        gyms_qs = gyms_qs.filter(country__iso_code=country_code)
    
    # Apply city filter
    if city_slug:
        gyms_qs = gyms_qs.filter(city__slug=city_slug)
    
    # Apply category filter
    if category_type:
        gyms_qs = gyms_qs.filter(category__category_type=category_type)
    
    # Apply search
    if search_query:
        gyms_qs = gyms_qs.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(address__icontains=search_query) |
            Q(district__icontains=search_query) |
            Q(city__name_ar__icontains=search_query) |
            Q(city__name_en__icontains=search_query) |
            Q(country__name_ar__icontains=search_query) |
            Q(country__name_en__icontains=search_query)
        )
    
    # Apply sorting
    if sort == 'rating':
        gyms_qs = gyms_qs.order_by('-rating', '-reviews_count')
    elif sort == 'newest':
        gyms_qs = gyms_qs.order_by('-created_at')
    elif sort == 'popular':
        gyms_qs = gyms_qs.order_by('-views_count', '-favorites_count')
    elif sort == 'reviews':
        gyms_qs = gyms_qs.order_by('-reviews_count', '-rating')
    else:
        gyms_qs = gyms_qs.order_by('-is_featured', '-rating', '-created_at')
    
    # Pagination
    paginator = Paginator(gyms_qs, 24)
    page_number = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        page_obj = paginator.page(1)
    
    # Get filter options
    countries = Country.objects.filter(is_active=True, gyms__isnull=False).distinct().order_by('display_order', 'name_ar')
    categories = GymCategory.objects.filter(is_active=True).order_by('display_order', 'name_ar')
    
    # Get cities for selected country
    cities = []
    if country_code:
        cities = City.objects.filter(
            country__iso_code=country_code,
            is_active=True,
            gyms__isnull=False
        ).distinct().order_by('display_order', 'name_ar')
    
    # Statistics
    stats = {
        'total_gyms': GlobalGym.objects.filter(status='active', is_verified=True).count(),
        'total_countries': Country.objects.filter(gyms__isnull=False).distinct().count(),
        'total_cities': City.objects.filter(gyms__isnull=False).distinct().count(),
        'total_categories': categories.count(),
    }
    
    # Favorite gym ids for the current session (for heart icons)
    session_key = request.session.session_key
    favorite_ids = set()
    if session_key:
        favorite_ids = set(
            GymFavorite.objects.filter(
                session_key=session_key,
                gym__in=page_obj.object_list
            ).values_list('gym_id', flat=True)
        )

    user_country_obj = Country.objects.filter(iso_code=user_country, is_active=True).first()

    return render(request, 'properties/global_gym_directory.html', {
        'gyms': page_obj,
        'page_obj': page_obj,
        'countries': countries,
        'cities': cities,
        'categories': categories,
        'favorite_ids': favorite_ids,
        'user_country': user_country_obj,
        'selected_country': country_code,
        'selected_city': city_slug,
        'selected_category': category_type,
        'selected_search': search_query,
        'selected_sort': sort,
        'selected_view': view_type,
        'stats': stats,
    })


def global_gym_detail(request, slug):
    """صفحة تفاصيل النادي الرياضي"""
    gym = get_object_or_404(
        GlobalGym.objects.filter(status='active'),
        slug=slug
    )
    
    # Increment views
    gym.increment_views()
    
    # Get images
    images = gym.images.all()
    cover_image = images.filter(is_cover=True).first() or images.first()
    
    # Get reviews
    reviews = gym.reviews.filter(is_approved=True).order_by('-created_at')[:10]
    
    # Calculate average rating
    avg_rating = gym.reviews.filter(is_approved=True).aggregate(avg=Avg('rating'))['avg']
    
    # Check if user favorited this gym
    session_key = request.session.session_key
    is_favorited = bool(session_key) and GymFavorite.objects.filter(
        gym=gym,
        session_key=session_key
    ).exists()
    
    # Get nearby gyms (same city, different gym)
    nearby_gyms = GlobalGym.objects.filter(
        city=gym.city,
        status='active',
        is_verified=True
    ).exclude(pk=gym.pk)[:6]
    
    return render(request, 'properties/global_gym_detail.html', {
        'gym': gym,
        'images': images,
        'cover_image': cover_image,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
        'is_favorited': is_favorited,
        'nearby_gyms': nearby_gyms,
    })


@require_POST
def add_gym_review(request, slug):
    """إضافة تقييم لنادي رياضي"""
    gym = get_object_or_404(GlobalGym, slug=slug)
    
    user_name = request.POST.get('user_name', '').strip()[:100]
    user_email = request.POST.get('user_email', '').strip()[:254] or None
    rating = request.POST.get('rating')
    title = request.POST.get('title', '').strip()
    content = request.POST.get('content', '').strip()
    pros = request.POST.get('pros', '').strip()
    cons = request.POST.get('cons', '').strip()
    
    if not all([user_name, rating, title, content]):
        messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
        return redirect('global_gym_detail', slug=slug)
    
    try:
        rating_int = int(rating)
        if rating_int < 1 or rating_int > 5:
            messages.error(request, 'التقييم يجب أن يكون بين 1 و 5')
            return redirect('global_gym_detail', slug=slug)
    except ValueError:
        messages.error(request, 'التقييم غير صالح')
        return redirect('global_gym_detail', slug=slug)
    
    # Check if user already reviewed
    if user_email:
        existing = GymReview.objects.filter(gym=gym, user_email=user_email).exists()
        if existing:
            messages.warning(request, 'لقد قمت بتقييم هذا النادي مسبقاً')
            return redirect('global_gym_detail', slug=slug)
    else:
        # Anonymous reviewers: dedupe per session so blank emails don't collide
        session_key = request.session.session_key or 'anon'
        existing = GymReview.objects.filter(gym=gym, user_email=f'guest-{session_key}').exists()
        if existing:
            messages.warning(request, 'لقد قمت بتقييم هذا النادي مسبقاً')
            return redirect('global_gym_detail', slug=slug)
        user_email = f'guest-{session_key}'
    
    # Create review
    review = GymReview.objects.create(
        gym=gym,
        user_name=user_name,
        user_email=user_email,
        rating=rating_int,
        title=title,
        content=content,
        pros=pros,
        cons=cons,
    )
    
    # Update gym rating
    gym_reviews = gym.reviews.filter(is_approved=True)
    if gym_reviews.exists():
        avg = gym_reviews.aggregate(avg=Avg('rating'))['avg']
        gym.rating = round(avg, 1) if avg else None
        gym.reviews_count = gym_reviews.count()
        gym.save(update_fields=['rating', 'reviews_count'])
    
    messages.success(request, 'تم إرسال تقييمك بنجاح. سيظهر بعد المراجعة.')
    return redirect('global_gym_detail', slug=slug)


@require_POST
def toggle_gym_favorite(request, slug):
    """إضافة/إزالة نادي من المفضلات"""
    gym = get_object_or_404(GlobalGym, slug=slug)

    # Anonymous sessions may not have a session_key yet — force one to be created
    if not request.session.session_key:
        request.session.save()
    session_key = request.session.session_key

    favorite, created = GymFavorite.objects.get_or_create(
        gym=gym,
        session_key=session_key
    )
    
    if created:
        gym.favorites_count += 1
        gym.save(update_fields=['favorites_count'])
        messages.success(request, f'تمت إضافة {gym.name} إلى المفضلات')
    else:
        favorite.delete()
        gym.favorites_count -= 1
        gym.save(update_fields=['favorites_count'])
        messages.info(request, f'تمت إزالة {gym.name} من المفضلات')
    
    return redirect('global_gym_detail', slug=slug)


def set_user_country(request):
    """تحديد بلد المستخدم (من جغرافيا المتصفح أو اختيار يدوي)"""
    country_code = request.GET.get('country', '').strip()
    
    if country_code:
        try:
            country = Country.objects.get(iso_code=country_code, is_active=True)
            request.session['user_country'] = country.iso_code
            messages.success(request, f'تم تحديد بلدك: {country.name_ar}')
        except Country.DoesNotExist:
            messages.error(request, 'الدولة المحددة غير موجودة')
    
    return redirect('global_gym_directory')


def _parse_json_field(raw, expected_type):
    """Parse a JSON textarea field; accepts JSON or comma-separated values."""
    raw = (raw or '').strip()
    if not raw:
        return expected_type()
    try:
        value = json.loads(raw)
        if isinstance(value, expected_type):
            return value
    except (ValueError, TypeError):
        pass
    if expected_type is list:
        return [item.strip() for item in raw.split(',') if item.strip()]
    return expected_type()


def gym_submit(request):
    """صفحة إضافة نادي رياضي جديد — تُحفظ كمسودة بانتظار المراجعة."""
    countries = Country.objects.filter(is_active=True).order_by('display_order', 'name_ar')
    categories = GymCategory.objects.filter(is_active=True).order_by('display_order', 'name_ar')
    cities = City.objects.filter(is_active=True).select_related('country').order_by('country', 'display_order', 'name_ar')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category_id = request.POST.get('category', '')
        country_code = request.POST.get('country', '').strip()
        city_id = request.POST.get('city', '')
        address = request.POST.get('address', '').strip()
        district = request.POST.get('district', '').strip()
        postal_code = request.POST.get('postal_code', '').strip()
        phone = request.POST.get('phone', '').strip()
        phone_secondary = request.POST.get('phone_secondary', '').strip()
        email = request.POST.get('email', '').strip()
        website = request.POST.get('website', '').strip()
        description = request.POST.get('description', '').strip()
        about_us = request.POST.get('about_us', '').strip()
        gym_type = request.POST.get('gym_type', 'independent')
        if gym_type not in ('chain', 'independent', 'franchise'):
            gym_type = 'independent'

        try:
            category = GymCategory.objects.get(pk=category_id, is_active=True)
            country = Country.objects.get(iso_code=country_code, is_active=True)
            city = City.objects.get(pk=city_id, country=country, is_active=True)
        except (GymCategory.DoesNotExist, Country.DoesNotExist, City.DoesNotExist, ValueError):
            messages.error(request, 'يرجى اختيار تصنيف ودولة ومدينة صحيحة')
            return redirect('gym_submit')

        if not all([name, address, phone, description]):
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
            return redirect('gym_submit')

        # Duplicate check: same name in the same city
        if GlobalGym.objects.filter(
            name__iexact=name, city=city
        ).exclude(status='closed').exists():
            messages.warning(
                request,
                f'يوجد نادٍ بنفس الاسم في هذه المدينة بالفعل. إذا كان submission لفرع جديد، يرجى توضيح ذلك في الوصف.'
            )

        lat_raw = request.POST.get('latitude', '').strip()
        lng_raw = request.POST.get('longitude', '').strip()

        gym = GlobalGym.objects.create(
            name=name,
            category=category,
            country=country,
            city=city,
            address=address,
            district=district,
            postal_code=postal_code,
            latitude=lat_raw or None,
            longitude=lng_raw or None,
            phone=phone[:30],
            phone_secondary=phone_secondary[:30],
            email=email,
            website=website,
            facebook_url=request.POST.get('facebook_url', '').strip(),
            instagram_url=request.POST.get('instagram_url', '').strip(),
            twitter_url=request.POST.get('twitter_url', '').strip(),
            youtube_url=request.POST.get('youtube_url', '').strip(),
            tiktok_url=request.POST.get('tiktok_url', '').strip(),
            description=description,
            about_us=about_us,
            opening_hours=_parse_json_field(request.POST.get('opening_hours'), dict),
            is_24_7=bool(request.POST.get('is_24_7')),
            services=_parse_json_field(request.POST.get('services'), list),
            facilities=_parse_json_field(request.POST.get('facilities'), list),
            gym_type=gym_type,
            owner_name=request.POST.get('owner_name', '').strip()[:100],
            manager_name=request.POST.get('manager_name', '').strip()[:100],
            status='pending',
            is_verified=False,
        )

        logo = request.FILES.get('logo')
        cover = request.FILES.get('cover_image')
        if logo:
            gym.logo = logo
        if cover:
            gym.cover_image = cover
        if logo or cover:
            gym.save(update_fields=['logo', 'cover_image'])

        messages.success(request, 'تم استلام طلبك! سيظهر النادي في الدليل بعد مراجعته واعتماده.')
        return redirect('global_gym_directory')

    return render(request, 'properties/global_gym_submit.html', {
        'countries': countries,
        'categories': categories,
        'cities': cities,
    })
