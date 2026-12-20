# -*- coding: utf-8 -*-
"""أدلة عامة للمنصة — معزولة عن views.py الضخم حتى لا تضيع عند استعادته."""

from django.shortcuts import render


def sports_directory(request):
    """دليل عام للنوادي الرياضية ومدربي اللياقة — مرتّب حسب التقييم."""
    from django.db.models import Q, F
    from .models import Amenity, ServiceProviderPage
    from .map_api import SPORTS_CATEGORY_KEYWORDS

    city = (request.GET.get('city') or '').strip()
    sort = request.GET.get('sort') or 'rating'

    order = ('-updated_at',) if sort == 'newest' else (F('rating').desc(nulls_last=True), '-updated_at')
    gyms_qs = Amenity.objects.filter(amenity_type='gym')
    if city:
        gyms_qs = gyms_qs.filter(Q(city__icontains=city) | Q(district__icontains=city) | Q(area__icontains=city))
    gyms = list(gyms_qs.order_by(*order)[:60])

    cat_q = Q()
    for kw in SPORTS_CATEGORY_KEYWORDS:
        cat_q |= Q(category__name_ar__icontains=kw)
    name_q = Q()
    for kw in ('نادي', 'جيم', 'لياقة', 'تدريب', 'يوغا', 'كروس', 'سبور'):
        name_q |= Q(name__icontains=kw)
    providers_qs = (ServiceProviderPage.objects
                    .filter(cat_q | name_q, status='active')
                    .select_related('category'))
    if city:
        providers_qs = providers_qs.filter(
            Q(city__icontains=city) | Q(governorate__icontains=city))
    prov_order = (('-created_at',) if sort == 'newest'
                  else (F('rating').desc(nulls_last=True),
                        '-reviews_count', '-created_at'))
    providers = list(providers_qs.order_by(*prov_order)[:60])

    trainers = []
    try:
        from coaches.models import TrainerProfile
        trainers_qs = (TrainerProfile.objects
                       .filter(is_available=True)
                       .select_related('user'))
        tr_order = (('-created_at',) if sort == 'newest'
                    else (F('rating').desc(nulls_last=True),
                          '-total_reviews', '-created_at'))
        trainers = list(trainers_qs.order_by(*tr_order)[:60])
    except Exception:
        trainers = []

    cities = sorted({
        g.city for g in gyms if g.city
    } | {
        p.city for p in providers if p.city
    })

    return render(request, 'properties/sports_directory.html', {
        'gyms': gyms,
        'providers': providers,
        'trainers': trainers,
        'cities': cities,
        'selected_city': city,
        'selected_sort': sort,
    })


def beauty_directory(request):
    """دليل صالونات التجميل وأجمل الستايلات — مرتّب حسب التقييم."""
    from django.db.models import Q, F
    from .models import ServiceProviderPage
    from .map_api import BEAUTY_CATEGORY_KEYWORDS

    city = (request.GET.get('city') or '').strip()
    sort = request.GET.get('sort') or 'rating'
    salon_order = (('-created_at',) if sort == 'newest'
                   else (F('rating').desc(nulls_last=True),
                         '-review_count', '-is_featured'))

    salons = []
    try:
        from salons.models import Salon
        salons_qs = Salon.objects.filter(status='APPROVED')
        if city:
            salons_qs = salons_qs.filter(city__icontains=city)
        salons = list(salons_qs.order_by(*salon_order)[:60])
    except Exception:
        salons = []

    cat_q = Q()
    for kw in BEAUTY_CATEGORY_KEYWORDS:
        cat_q |= Q(category__name_ar__icontains=kw)
    name_q = Q()
    for kw in ('صالون', 'تجميل', 'حلاق', 'ميك', 'سبا', 'عناية', 'اظافر', 'أظافر'):
        name_q |= Q(name__icontains=kw)
    providers_qs = (ServiceProviderPage.objects
                    .filter(cat_q | name_q, status='active')
                    .select_related('category'))
    if city:
        providers_qs = providers_qs.filter(
            Q(city__icontains=city) | Q(governorate__icontains=city))
    prov_order = (('-created_at',) if sort == 'newest'
                  else (F('rating').desc(nulls_last=True),
                        '-reviews_count', '-created_at'))
    providers = list(providers_qs.order_by(*prov_order)[:60])

    styles = []
    try:
        from .models import StylePost
        styles_qs = (StylePost.objects
                     .filter(is_active=True)
                     .select_related('provider', 'salon',
                                     'provider__category'))
        if city:
            styles_qs = styles_qs.filter(
                Q(provider__city__icontains=city)
                | Q(provider__governorate__icontains=city)
                | Q(salon__city__icontains=city))
        style_order = ('-created_at',) if sort == 'newest' else ('-likes_count', '-created_at')
        styles = list(styles_qs.order_by(*style_order)[:24])
    except Exception:
        styles = []

    cities = sorted({
        s.city for s in salons if getattr(s, 'city', '')
    } | {
        p.city for p in providers if p.city
    } | {
        st.provider.city for st in styles
        if getattr(st, 'provider', None) and st.provider.city
    })

    return render(request, 'properties/beauty_directory.html', {
        'salons': salons,
        'providers': providers,
        'styles': styles,
        'cities': cities,
        'selected_city': city,
        'selected_sort': sort,
    })


def services_directory(request):
    """دليل عام لمقدمي الخدمات — بحث وفلترة حسب الفئة والنوع والمدينة."""
    from django.db.models import Q, F, Avg, Count
    from django.core.paginator import Paginator
    from .models import ServiceProviderPage, ServiceProviderCategory

    q = (request.GET.get('q') or '').strip()
    city = (request.GET.get('city') or '').strip()
    category_id = (request.GET.get('category') or '').strip()
    page_type = (request.GET.get('type') or '').strip()
    sort = request.GET.get('sort') or 'rating'
    verified_only = request.GET.get('verified') == '1'
    available_only = request.GET.get('available') == '1'
    page_num = request.GET.get('page') or '1'

    providers_qs = (ServiceProviderPage.objects
                    .filter(status='active')
                    .select_related('category'))
    if q:
        providers_qs = providers_qs.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
            | Q(city__icontains=q) | Q(governorate__icontains=q))
    if city:
        providers_qs = providers_qs.filter(
            Q(city__icontains=city) | Q(governorate__icontains=city))
    if category_id:
        providers_qs = providers_qs.filter(category_id=category_id)
    if page_type:
        providers_qs = providers_qs.filter(page_type=page_type)
    if verified_only:
        providers_qs = providers_qs.filter(is_verified=True)
    if available_only:
        providers_qs = providers_qs.filter(availability='available')

    if sort == 'newest':
        providers_qs = providers_qs.order_by('-created_at')
    elif sort == 'reviews':
        providers_qs = providers_qs.order_by('-reviews_count', '-is_verified')
    elif sort == 'projects':
        providers_qs = providers_qs.order_by('-projects_count', '-is_verified')
    elif sort == 'experience':
        providers_qs = providers_qs.order_by('-years_of_experience', '-is_verified')
    else:
        providers_qs = providers_qs.order_by('-is_verified',
                                              F('rating').desc(nulls_last=True),
                                              '-reviews_count', '-projects_count',
                                              '-created_at')

    paginator = Paginator(providers_qs, 24)
    try:
        page_obj = paginator.page(int(page_num))
    except Exception:
        page_obj = paginator.page(1)
    providers = list(page_obj.object_list)

    categories = list(
        ServiceProviderCategory.objects
        .filter(is_active=True, providers__status='active')
        .distinct().order_by('order', 'name_ar')[:40]
    )
    cities = sorted({
        c for c in ServiceProviderPage.objects
        .filter(status='active').exclude(city='')
        .values_list('city', flat=True)
    })

    agg = ServiceProviderPage.objects.filter(status='active').aggregate(
        total=Count('id'),
        verified=Count('id', filter=Q(is_verified=True)),
        avg=Avg('rating'),
    )
    stats = {
        'total': agg['total'] or 0,
        'verified': agg['verified'] or 0,
        'categories': len(categories),
        'avg_rating': round(agg['avg'] or 0, 1),
    }

    return render(request, 'properties/services_directory.html', {
        'providers': providers,
        'categories': categories,
        'cities': cities,
        'stats': stats,
        'page_obj': page_obj,
        'paginator': paginator,
        'selected_city': city,
        'selected_q': q,
        'selected_category': category_id,
        'selected_type': page_type,
        'selected_sort': sort,
        'selected_verified': verified_only,
        'selected_available': available_only,
    })


def stores_directory(request):
    """دليل المتاجر والمنتجات — مرتّب حسب التقييم وكمية المنتجات المعروضة."""
    from django.db.models import Q, F, Count, Min, Avg
    from django.db.models.functions import Coalesce
    from django.core.paginator import Paginator
    from products.models import Store, Product, Category

    city = (request.GET.get('city') or '').strip()
    q = (request.GET.get('q') or '').strip()
    category_id = request.GET.get('category') or ''
    sort = request.GET.get('sort') or 'rating'
    delivery_only = request.GET.get('delivery') == '1'
    store_type = (request.GET.get('store_type') or '').strip()
    page_num = request.GET.get('page') or '1'

    stores_qs = (Store.objects
                 .filter(status='APPROVED')
                 .annotate(
                     product_count=Count(
                         'products',
                         filter=Q(products__status='ACTIVE'),
                         distinct=True),
                     min_price=Min(
                         Coalesce('products__discount_price', 'products__price'),
                         filter=Q(products__status='ACTIVE')),
                     discounted_count=Count(
                         'products',
                         filter=Q(products__status='ACTIVE',
                                  products__discount_price__isnull=False),
                         distinct=True),
                 )
                 .select_related('owner'))
    if city:
        stores_qs = stores_qs.filter(city__icontains=city)
    if q:
        stores_qs = stores_qs.filter(
            Q(name__icontains=q) | Q(description__icontains=q) | Q(city__icontains=q))
    if delivery_only:
        stores_qs = stores_qs.filter(delivery_enabled=True)
    if store_type:
        stores_qs = stores_qs.filter(store_type=store_type)

    if sort == 'newest':
        stores_qs = stores_qs.order_by('-created_at')
    elif sort == 'products':
        stores_qs = stores_qs.order_by('-product_count', '-is_featured')
    elif sort == 'price_asc':
        stores_qs = stores_qs.order_by(F('min_price').asc(nulls_last=True))
    elif sort == 'price_desc':
        stores_qs = stores_qs.order_by(F('min_price').desc(nulls_last=True))
    else:
        stores_qs = stores_qs.order_by('-is_featured',
                                       F('rating').desc(nulls_last=True),
                                       '-product_count', '-created_at')

    paginator = Paginator(stores_qs, 24)
    try:
        page_obj = paginator.page(int(page_num))
    except Exception:
        page_obj = paginator.page(1)
    stores = list(page_obj.object_list)

    products_qs = (Product.objects
                   .filter(status='ACTIVE', store__status='APPROVED')
                   .select_related('store', 'category')
                   .prefetch_related('images'))
    if city:
        products_qs = products_qs.filter(
            Q(store__city__icontains=city)
            | Q(store__name__icontains=city))
    if category_id:
        products_qs = products_qs.filter(category_id=category_id)
    if q:
        products_qs = products_qs.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
            | Q(store__name__icontains=q))
    products = list(
        products_qs.order_by('-is_featured', '-created_at')[:24]
    )

    cities = sorted(set(Store.objects.filter(
        status='APPROVED').exclude(city='').values_list('city', flat=True)))
    categories = list(
        Category.objects.filter(products__status='ACTIVE',
                                products__store__status='APPROVED')
        .distinct().order_by('name')[:30])

    stats = {
        'total_stores': Store.objects.filter(status='APPROVED').count(),
        'total_products': Product.objects.filter(
            status='ACTIVE', store__status='APPROVED').count(),
        'cities': len(cities),
        'delivery_stores': Store.objects.filter(
            status='APPROVED', delivery_enabled=True).count(),
        'avg_rating': round(
            Store.objects.filter(status='APPROVED')
            .aggregate(a=Avg('rating'))['a'] or 0, 1),
    }

    return render(request, 'properties/stores_directory.html', {
        'stores': stores,
        'products': products,
        'cities': cities,
        'categories': categories,
        'stats': stats,
        'page_obj': page_obj,
        'paginator': paginator,
        'selected_city': city,
        'selected_q': q,
        'selected_category': category_id,
        'selected_sort': sort,
        'selected_delivery': delivery_only,
        'selected_store_type': store_type,
        'store_types': Store.StoreType.choices,
    })
