# -*- coding: utf-8 -*-
"""صفحة تجمع كل أدلة المنصة في مكان واحد."""

from django.db.models import Count, Q, F, Avg
from django.shortcuts import render


def platform_hub(request):
    """مركز استكشاف المنصة — كل الأقسام والأدلة مع أعداد حية."""
    counts = {}
    try:
        from .models import Property, Job, Amenity
        counts['properties'] = Property.objects.filter(status='published').count()
        counts['jobs'] = Job.objects.filter(status='active').count()
        counts['sports_amenities'] = Amenity.objects.filter(amenity_type='gym').count()
    except Exception:
        counts.setdefault('properties', 0)
        counts.setdefault('jobs', 0)
        counts.setdefault('sports_amenities', 0)

    try:
        from .models import ServiceProviderPage
        counts['service_providers'] = ServiceProviderPage.objects.filter(
            status='active').count()
    except Exception:
        counts['service_providers'] = 0

    try:
        from products.models import Store, Product
        counts['stores'] = Store.objects.filter(status='APPROVED').count()
        counts['products'] = Product.objects.filter(status='ACTIVE').count()
    except Exception:
        counts.setdefault('stores', 0)
        counts.setdefault('products', 0)

    try:
        from medical.models import Doctor, Clinic
        counts['doctors'] = Doctor.objects.filter(is_available=True).count()
        counts['clinics'] = Clinic.objects.count()
    except Exception:
        try:
            from medical.models import Doctor
            counts['doctors'] = Doctor.objects.filter(is_available=True).count()
        except Exception:
            counts.setdefault('doctors', 0)
        counts.setdefault('clinics', 0)

    try:
        from cinema.models import Movie, Cinema
        counts['movies'] = Movie.objects.filter(is_published=True).count()
        counts['cinemas'] = Cinema.objects.count()
    except Exception:
        counts.setdefault('movies', 0)
        counts.setdefault('cinemas', 0)

    try:
        from university_activities.models import Activity
        counts['activities'] = Activity.objects.filter(is_active=True).count()
    except Exception:
        counts['activities'] = 0

    try:
        from coaches.models import TrainerProfile
        counts['trainers'] = TrainerProfile.objects.filter(is_available=True).count()
    except Exception:
        counts['trainers'] = 0

    try:
        from schoolx.schools.models import School as SxSchool
        counts['sx_schools'] = SxSchool.objects.count()
    except Exception:
        counts['sx_schools'] = 0

    try:
        from erp.models import Product as ErpProduct
        counts['erp_products'] = ErpProduct.objects.count()
    except Exception:
        counts['erp_products'] = 0

    sections = [
        {'key': 'real_estate', 'title': 'العقارات', 'icon': '🏠',
         'desc': 'بيع وإيجار وبيع خارج العراق', 'url': '/',
         'count': counts.get('properties', 0), 'color': '#2563eb'},
        {'key': 'services', 'title': 'الخدمات', 'icon': '🔧',
         'desc': 'مقدمو الخدمات المعتمدون', 'url': '/services/',
         'count': counts.get('service_providers', 0), 'color': '#0891b2'},
        {'key': 'sports', 'title': 'الرياضة والتدريب', 'icon': '💪',
         'desc': 'نوادي رياضية ومدربون', 'url': '/sports/',
         'count': counts.get('sports_amenities', 0) + counts.get('trainers', 0),
         'color': '#16a34a'},
        {'key': 'medical', 'title': 'الطب والصحة', 'icon': '🏥',
         'desc': 'عيادات وأطباء ومراكز طبية', 'url': '/medical/',
         'count': counts.get('doctors', 0) + counts.get('clinics', 0),
         'color': '#dc2626'},
        {'key': 'beauty', 'title': 'التجميل والصالونات', 'icon': '💅',
         'desc': 'صالونات وأجمل الستايلات', 'url': '/beauty/',
         'count': 0, 'color': '#db2777'},
        {'key': 'stores', 'title': 'المتاجر والمنتجات', 'icon': '🛒',
         'desc': 'متاجر ومنتجات معروضة', 'url': '/stores/',
         'count': counts.get('stores', 0) + counts.get('products', 0),
         'color': '#d97706'},
        {'key': 'entertainment', 'title': 'الترفيه والسينما', 'icon': '🎬',
         'desc': 'أفلام وعروض سينمائية', 'url': '/cinema/',
         'count': counts.get('movies', 0) + counts.get('cinemas', 0),
         'color': '#7c3aed'},
        {'key': 'education', 'title': 'التعليم', 'icon': '🎓',
         'desc': 'مدارس وجامعات', 'url': '/schools/',
         'count': 0, 'color': '#0284c7'},
        {'key': 'student', 'title': 'أنشطة الطلاب', 'icon': '📚',
         'desc': 'فعاليات ونشاطات جامعية', 'url': '/university-activities/',
         'count': counts.get('activities', 0), 'color': '#4f46e5'},
        {'key': 'jobs', 'title': 'الوظائف', 'icon': '💼',
         'desc': 'فرص عمل وتوظيف', 'url': '/jobs/',
         'count': counts.get('jobs', 0), 'color': '#059669'},
        {'key': 'schools_advanced', 'title': 'المدارس — النظام المتقدم', 'icon': '🏫',
         'desc': 'إدارة مدرسية شاملة: طلاب وموظفون ومالية', 'url': '/schoolx/',
         'count': counts.get('sx_schools', 0), 'color': '#0369a1'},
        {'key': 'erp', 'title': 'نظام ERP', 'icon': '🧾',
         'desc': 'تخطيط موارد المؤسسة والمبيعات والمخزون', 'url': '/erp/',
         'count': counts.get('erp_products', 0), 'color': '#57534e'},
        {'key': 'fiers', 'title': 'منصة المستقبل', 'icon': '🌟',
         'desc': 'المنصة الطبية الموحدة', 'url': '/fiers/',
         'count': 0, 'color': '#0e7490'},
        {'key': 'map', 'title': 'الخريطة التفاعلية', 'icon': '🗺️',
         'desc': 'اكتشف كل شيء على الخريطة', 'url': '/map/',
         'count': 0, 'color': '#0d9488'},
    ]

    return render(request, 'properties/platform_hub.html', {
        'sections': sections,
        'total': sum(s['count'] for s in sections),
    })
