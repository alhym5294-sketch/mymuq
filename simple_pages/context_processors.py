"""
Context processors for simple_pages app
Replaces properties context processors when properties app is disabled
"""
from django.conf import settings


def oauth_context(request):
    """Context processor to check OAuth configuration status."""
    google_configured = getattr(settings, 'GOOGLE_AUTH_AVAILABLE', False)
    facebook_configured = getattr(settings, 'FACEBOOK_AUTH_AVAILABLE', False)

    return {
        'google_oauth_configured': google_configured,
        'facebook_oauth_configured': facebook_configured,
    }


def site_context(request):
    """Simple site context without models."""
    ctx = {
        'site_settings': None,
        'governorates': [],
        'governorate_cities_json': '{}',
        'reverse': None,
    }
    try:
        if request.user.is_authenticated:
            ctx['current_broker'] = None
            ctx['can_access_dashboard'] = request.user.is_authenticated
            ctx['can_access_admin_panel'] = request.user.is_staff
            ctx['can_manage_brokers'] = request.user.is_superuser
        else:
            ctx['current_broker'] = None
            ctx['can_access_dashboard'] = False
            ctx['can_access_admin_panel'] = False
            ctx['can_manage_brokers'] = False
    except Exception:
        ctx['current_broker'] = None
        ctx['can_access_dashboard'] = False
        ctx['can_access_admin_panel'] = False
        ctx['can_manage_brokers'] = False
    return ctx
