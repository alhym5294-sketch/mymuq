# -*- coding: utf-8 -*-
"""فنادق دلال — تصنيف ديناميكي حسب بلد المستخدم.

البلد يُحسم بالترتيب:
  1) ?home=XX في الرابط (اختيار صريح — يُحفظ في الجلسة والملف الشخصي)
  2) request.session['home_country']
  3) UserProfile.country (المحفوظ في قاعدة البيانات)
  4) كوكي preferred_country
  5) الافتراضي: العراق (IQ)
"""
import logging

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render

logger = logging.getLogger(__name__)

DEFAULT_COUNTRY_CODE = 'IQ'

# Job.country slugs (Job.location_type choices) → ISO codes
JOB_COUNTRY_SLUG_TO_CODE = {
    'uae': 'AE', 'saudi': 'SA', 'kuwait': 'KW', 'qatar': 'QA',
    'bahrain': 'BH', 'oman': 'OM', 'jordan': 'JO', 'egypt': 'EG',
    'turkey': 'TR', 'iran': 'IR', 'syria': 'SY', 'lebanon': 'LB',
}


def job_home_slug(home_code):
    """يعيد slug الدولة في Job.country المطابق لكود البلد (مثل 'sa' → 'saudi')."""
    inv = {v: k for k, v in JOB_COUNTRY_SLUG_TO_CODE.items()}
    return inv.get((home_code or '').upper(), '')


def job_in_home_q(home_code):
    """Q expression: الوظائف الموجودة داخل بلد المستخدم.
    للعراق: location_type='inside_iraq' (محافظات عراقية).
    لغيره: وظائف خارجية مسجلة على slug الدولة المطابق."""
    from django.db.models import Q
    code = (home_code or 'IQ').upper()
    if code == 'IQ':
        return Q(location_type='inside_iraq')
    slug = job_home_slug(code)
    if not slug:
        return Q(pk__in=[])
    return Q(location_type='outside_iraq', country=slug)


def job_location_for_home(location_type, home_code, city='', governorate=''):
    """يوحّد موقع الوظيفة حسب بلد المستخدم.
    'داخل بلدي' لبلد غير العراق تُخزَّن كوظيفة خارجية على slug بلده.
    يعيد (location_type, country_slug, outside_city)."""
    code = (home_code or 'IQ').upper()
    if location_type == 'inside_iraq' and code != 'IQ':
        slug = job_home_slug(code)
        if slug:
            return 'outside_iraq', slug, (city or governorate or '')
    return location_type, '', ''


def _active_countries():
    from properties.models import Country
    return {c.code.upper(): c for c in Country.objects.filter(is_active=True)}


def _resolve_user_country(request):
    """يعيد (country_obj, code, countries_dict, was_explicit)."""
    countries = _active_countries()
    if not countries:
        from properties.models import Country
        c = Country.objects.filter(code='IQ').first()
        return c, (c.code.upper() if c else 'IQ'), countries, False

    code = None
    explicit = False

    raw = (request.GET.get('home') or '').strip().upper()
    if raw and raw in countries:
        code, explicit = raw, True

    if code is None:
        sess = (request.session.get('home_country') or '').strip().upper()
        if sess in countries:
            code = sess

    if code is None and request.user.is_authenticated:
        try:
            prof = request.user.user_profile
            if prof.country_id:
                prof_code = prof.country.code.upper()
                if prof_code in countries:
                    code = prof_code
        except Exception:
            pass

    if code is None:
        cookie = (request.COOKIES.get('preferred_country') or '').strip().upper()
        if cookie in countries:
            code = cookie

    if code is None:
        code = DEFAULT_COUNTRY_CODE if DEFAULT_COUNTRY_CODE in countries else next(iter(countries))

    country_obj = countries.get(code)

    if explicit and country_obj:
        request.session['home_country'] = code
        if request.user.is_authenticated:
            try:
                from properties.models import UserProfile
                prof, _ = UserProfile.objects.get_or_create(user=request.user)
                if prof.country_id != country_obj.id:
                    prof.country = country_obj
                    prof.save(update_fields=['country', 'updated_at'])
            except Exception as e:
                logger.warning('save user country failed: %s', e)
        response_country = country_obj
    else:
        response_country = country_obj

    return response_country, code, countries, explicit


def _common_context(request, country_obj, code, countries):
    return {
        'home_country': country_obj,
        'home_country_name': country_obj.name_ar if country_obj else 'العراق',
        'home_country_code': code,
        'home_country_flag': country_obj.flag_emoji if country_obj else '🏳️',
        'is_iraq': code == 'IQ',
        'country_code': code.lower(),
        'all_countries': sorted(countries.values(), key=lambda c: c.order if hasattr(c, 'order') else 0),
        'can_create_hotel': request.user.is_authenticated,
    }


def _apply_hotel_filters(request, qs):
    """فلاتر مشتركة لصفحتي الفنادق — كلها على حقول Property/PropertyHotel الحقيقية."""
    q = (request.GET.get('search') or request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(
            Q(hotel_name__icontains=q) |
            Q(property__title__icontains=q) |
            Q(property__city__icontains=q) |
            Q(property__district__icontains=q) |
            Q(property__neighborhood__icontains=q) |
            Q(property__city_outside__name_ar__icontains=q)
        )

    star = request.GET.get('star_rating', '').strip()
    if star.isdigit():
        qs = qs.filter(star_rating=int(star))

    loc = (request.GET.get('location') or request.GET.get('governorate')
           or request.GET.get('city') or request.GET.get('district') or '').strip()
    if loc:
        qs = qs.filter(
            Q(property__governorate__icontains=loc) |
            Q(property__city__icontains=loc) |
            Q(property__district__icontains=loc) |
            Q(property__neighborhood__icontains=loc) |
            Q(property__city_outside__name_ar__icontains=loc)
        )

    try:
        pmin = request.GET.get('price_min', '').strip()
        if pmin:
            qs = qs.filter(price_per_night__gte=pmin)
        pmax = request.GET.get('price_max', '').strip()
        if pmax:
            qs = qs.filter(price_per_night__lte=pmax)
    except Exception:
        pass

    return qs


def _sort_hotels(request, qs):
    sort = request.GET.get('sort', 'newest')
    if sort == 'price_low':
        return qs.order_by('price_per_night')
    if sort == 'price_high':
        return qs.order_by('-price_per_night')
    if sort == 'rating':
        return qs.order_by('-overall_rating', '-review_count')
    if sort == 'name':
        return qs.order_by('hotel_name')
    return qs.order_by('-created_at')


def _paginate(request, qs, per_page=12):
    from django.core.paginator import Paginator
    try:
        per_page = min(48, max(6, int(request.GET.get('per_page', per_page))))
    except (ValueError, TypeError):
        pass
    return Paginator(qs, per_page).get_page(request.GET.get('page'))


def _location_options(qs, is_iraq):
    """قائمة مواقع مع عدد الفنادق — محافظات للعراق، مدن/مناطق لغيره."""
    counts = {}
    if is_iraq:
        for row in qs.values('property__governorate').annotate(n=Count('id')):
            g = row['property__governorate']
            if g:
                counts[g] = counts.get(g, 0) + row['n']
    else:
        for row in qs.values('property__city_outside__name_ar').annotate(n=Count('id')):
            c = row['property__city_outside__name_ar']
            if c:
                counts[c] = counts.get(c, 0) + row['n']
        for row in qs.values('property__city').annotate(n=Count('id')):
            c = row['property__city']
            if c:
                counts[c] = counts.get(c, 0) + row['n']
    return sorted(counts.items(), key=lambda kv: -kv[1])


def hotels_category_view(request):
    """فنادق داخل بلد المستخدم — ديناميكي حسب ?home= / الجلسة / الملف الشخصي."""
    from properties.models import PropertyHotel

    country_obj, code, countries, _ = _resolve_user_country(request)
    ctx = _common_context(request, country_obj, code, countries)

    qs = (PropertyHotel.objects
          .select_related('property', 'property__country', 'property__city_outside')
          .filter(property__country=country_obj)
          if country_obj else PropertyHotel.objects.none())

    qs = _apply_hotel_filters(request, qs)
    cur = (request.GET.get('currency') or '').strip()
    if cur:
        qs = qs.filter(currency__iexact=cur)
    total = qs.count()
    page_obj = _paginate(request, _sort_hotels(request, qs))

    ctx.update({
        'hotels': page_obj.object_list,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'paginator': page_obj.paginator,
        'total_count': total,
        'location_options': _location_options(qs, ctx['is_iraq']),
        'currencies': sorted({c for c in qs.values_list('currency', flat=True) if c}),
        'category_title': f"فنادق داخل {ctx['home_country_name']}",
        'category_icon': country_obj.flag_emoji if country_obj else '🏨',
    })
    return render(request, 'properties/categories/hotels.html', ctx)


def hotels_outside_category_view(request):
    """فنادق خارج بلد المستخدم — مع فلتر دولة/مدينة/عملة."""
    from properties.models import PropertyHotel, Country, City

    country_obj, code, countries, _ = _resolve_user_country(request)
    ctx = _common_context(request, country_obj, code, countries)

    # فلتر الدولة الوجهة — يقبل كوداً ثنائي الحرف أو معرفاً رقمياً قديماً
    dest_code = (request.GET.get('dest') or '').strip().upper()
    dest_id = (request.GET.get('country') or '').strip()
    dest_country = None
    if dest_code and dest_code in countries:
        dest_country = countries[dest_code]
    elif dest_id.isdigit():
        dest_country = Country.objects.filter(pk=int(dest_id)).first()

    qs = (PropertyHotel.objects
          .select_related('property', 'property__country', 'property__city_outside')
          .filter(property__country__isnull=False))
    if country_obj:
        qs = qs.exclude(property__country=country_obj)
    else:
        qs = qs.exclude(property__country__code=DEFAULT_COUNTRY_CODE)

    # فلتر المدينة (City FK على العقار)
    city_id = (request.GET.get('city_id') or '').strip()
    if city_id.isdigit():
        qs = qs.filter(property__city_outside_id=int(city_id))

    if dest_country:
        qs = qs.filter(property__country=dest_country)

    qs = _apply_hotel_filters(request, qs)

    # عملة منفصلة (الفنادق الخارجية تُسعَّر بعملات مختلفة)
    cur = (request.GET.get('currency') or '').strip()
    if cur:
        qs = qs.filter(currency__iexact=cur)

    page_obj = _paginate(request, _sort_hotels(request, qs))

    # دول مع عدد فنادق + مدن الدولة المحددة
    country_counts = (qs.values('property__country__code', 'property__country__name_ar',
                                 'property__country__flag_emoji')
                      .annotate(n=Count('id'))
                      .order_by('-n'))
    cities = []
    if dest_country:
        cities = list(City.objects.filter(country=dest_country, is_active=True)
                      .order_by('name_ar'))
    currencies = sorted({c for c in qs.values_list('currency', flat=True) if c})

    ctx.update({
        'hotels': page_obj.object_list,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'paginator': page_obj.paginator,
        'total_count': qs.count(),
        'dest_country': dest_country,
        'dest_code': dest_country.code.upper() if dest_country else '',
        'country_counts': country_counts,
        'countries': ctx['all_countries'],
        'cities': cities,
        'currencies': currencies,
        'location_options': _location_options(qs, False),
        'category_title': f"فنادق خارج {ctx['home_country_name']}",
        'category_icon': '🌍',
    })
    return render(request, 'properties/categories/hotels_outside.html', ctx)
