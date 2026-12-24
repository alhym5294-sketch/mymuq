from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import path, include, re_path
from django.views.generic import RedirectView
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

from properties.sitemaps import PropertySitemap, StaticViewSitemap
from .site_views import fiers_file, erp_file, flma_file, chrome_part

def health_check(request):
    """
    Production healthcheck endpoint for Railway.
    Safely verifies application and database connectivity without leaking credentials.
    """
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()

        db_engine = connection.settings_dict.get('ENGINE', '').split('.')[-1]
        db_name = connection.settings_dict.get('NAME', '')
        safe_db_name = str(db_name).split('/')[-1] if isinstance(db_name, str) else 'database'

        return JsonResponse({
            'status': 'healthy',
            'service': 'dalal-backend',
            'database': {
                'status': 'connected',
                'engine': db_engine,
                'name': safe_db_name,
            },
            'time': str(timezone.now())
        })
    except Exception as e:
        return JsonResponse({
            'status': 'unhealthy',
            'service': 'dalal-backend',
            'database': {
                'status': 'disconnected',
                'error': str(e) if settings.DEBUG else 'Database connection failure'
            },
            'time': str(timezone.now())
        }, status=503)

sitemaps = {
    'properties': PropertySitemap,
    'static': StaticViewSitemap,
}

# Swagger/OpenAPI Schema View
schema_view = get_schema_view(
    openapi.Info(
        title="MUQANO API",
        default_version='v1',
        description="واجهة برمجة التطبيقات لمنصة MUQANO العقارية",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="support@dalal.iq"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # Health check endpoint (first for Railway healthcheck)
    path('health/', health_check, name='health-check'),
    path('chrome/<str:part>/', chrome_part, name='dalal-chrome'),
    # FLMA — منصة الأفلام والمسلسلات (API + واجهة)
    path('flma/api/', include('flma_api.urls')),
    re_path(r'^flma/$', flma_file, name='flma-home'),
    re_path(r'^flma/(?P<path>.*)$', flma_file, name='flma'),
    # Include properties URLs as main path (includes dashboard/)
    path('', include('properties.urls')),
    # Salons Beauty System
    path('salons/', include('salons.urls')),
    # Products System
    path('products/', include('products.urls')),
    # IRAQ GYM System
    path('gym/', RedirectView.as_view(url='/gym/login/', permanent=False)),
    path('gym/login/', include('accounts.urls')),
    path('gym/coaches/', include('coaches.urls')),
    path('gym/trainee/', include('users.urls')),
    path('gym/inventory/', include('inventory.urls')),
    path('gym/admin-panel/', include('admin_panel.urls')),
    # School System
    path('school/', include('school.urls')),
    # SchoolX System (Advanced School Management)
    path('schoolx/', include('schoolx.urls')),
    # University Activities System - MUST come before the general path
    path('university-activities/login', TemplateView.as_view(template_name='university_activities/login.html'), name='university_login'),
    path('university-activities/', include('university_activities.urls')),
    # Medical System
    path('medical/', include('medical.urls')),
    # Cinema System
    path('cinema/', include('cinema.urls')),
    # Dalal Central Identity — حسابي، العضويات، ولوحة الإدارة
    path('id/', include('dalal_id.urls')),
    # Admin panel
    path('admin/', admin.site.urls),
    # API endpoints
    path('api/', include('properties.api_urls')),
    path('api/v1/', include('properties.modern_api_urls')),
    # Social Authentication - disabled due to Django 4.2 compatibility
    # path('social/', include('social_django.urls', namespace='social')),
    # API Documentation
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path('swagger.json', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger.yaml', schema_view.without_ui(cache_timeout=0), name='schema-yaml'),
    # Sitemap and Robots
    path(
        'sitemap.xml',
        sitemap,
        {'sitemaps': sitemaps},
        name='django.contrib.sitemaps.views.sitemap',
    ),
    path(
        'robots.txt',
        TemplateView.as_view(template_name='robots.txt', content_type='text/plain'),
        name='robots',
    ),
    # Fiers Static Site
    re_path(r'^fiers/(?P<path>.*)$', fiers_file, name='fiers'),
    # TOX ERP
    re_path(r'^erp/(?P<path>.*)$', erp_file, name='erp'),
]

import os
from django.views.static import serve
from django.http import Http404, FileResponse
from django.urls import re_path

# Media prefixes that hold sensitive/private uploads (ID documents, contracts,
# payment proofs, private chat attachments). They must never be served anonymously.
PRIVATE_MEDIA_PREFIXES = (
    'verification_documents/',
    'property_documents/',
    'broker_ids/',
    'broker_requests/',
    'payment_proofs/',
    'payment_receipts/',
    'building_deeds/',
    'building_blueprints/',
    'chat_attachments/',
    'chat_attachments/thumbnails/',
    'message_files/',
    'message_attachments/',
    'admin_chats/',
    'voice_messages/',
    'chat_files/',
    'contracts/',
    'contract_documents/',
    'contract_signatures/',
    'document_versions/',
    'paper_contracts/',
    'channel_content/documents/',
    'broker_messages/',
    'jobs/cvs/',
    'medical_records/',
    'medical_tests/',
    'medical_messages/',
    'body_measurements/',
    'chat_rooms/',
    'chat_thumbnails/',
    'private/',
)


def _is_private_media_path(path):
    normalized = path.replace('\\', '/')
    return any(normalized.startswith(prefix) for prefix in PRIVATE_MEDIA_PREFIXES)


def serve_media_with_fallback(request, path, document_root=None, show_indexes=False):
    """Serve media files in all environments; if file does not exist, return 404 so clients/templates trigger fallback.

    Sensitive prefixes require an authenticated user; we return 404 (not 403)
    so file existence is not revealed. TODO(MUQ-043): add per-object
    authorization (conversation participant / owner / staff) and randomize
    stored filenames — login-gating alone does not stop user-to-user access.
    """
    if _is_private_media_path(path):
        user = getattr(request, 'user', None)
        if not (user and user.is_authenticated and user.is_active):
            raise Http404("Media file not found")
    doc_root = document_root or settings.MEDIA_ROOT
    full_path = os.path.join(doc_root, path)
    if os.path.exists(full_path) and os.path.isfile(full_path):
        return serve(request, path, document_root=doc_root, show_indexes=show_indexes)
    raise Http404("Media file not found")

# Serve media files in all environments (development & production on Railway)
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve_media_with_fallback, {'document_root': settings.MEDIA_ROOT}),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
