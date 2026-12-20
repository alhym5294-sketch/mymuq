"""
Middleware for Analytics, Performance Monitoring, and Security
"""
import time
import logging
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.contrib.auth.models import AnonymousUser
import threading

logger = logging.getLogger(__name__)

# Thread-local storage for request timing
_request_data = threading.local()


class PerformanceMonitoringMiddleware(MiddlewareMixin):
    """
    Monitor response times and slow requests
    """
    
    def process_request(self, request):
        _request_data.start_time = time.time()
        _request_data.query_count = 0
    
    def process_response(self, request, response):
        if hasattr(_request_data, 'start_time'):
            duration = time.time() - _request_data.start_time
            
            # Log slow requests (> 1 second)
            if duration > 1.0:
                logger.warning(
                    f"Slow request: {request.method} {request.path} "
                    f"took {duration:.3f}s"
                )
            
            # Add performance header
            response['X-Response-Time'] = f"{duration:.3f}s"
        
        return response


class AnalyticsMiddleware(MiddlewareMixin):
    """
    Track page views and user interactions
    """
    
    def process_request(self, request):
        # Skip certain paths
        skip_paths = ['/health/', '/static/', '/media/', '/admin/jsi18n/']
        if any(request.path.startswith(path) for path in skip_paths):
            return None
        
        # Track page view
        self.track_page_view(request)
    
    def track_page_view(self, request):
        """Track page view in cache for analytics"""
        if not request.user.is_authenticated:
            return
        
        user_id = request.user.id
        path = request.path
        
        # Increment page view counter
        cache_key = f"page_views:{path}"
        try:
            cache.incr(cache_key)
        except ValueError:
            cache.set(cache_key, 1, timeout=3600)
        
        # Track user activity
        activity_key = f"user_activity:{user_id}"
        cache.set(activity_key, time.time(), timeout=3600)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add security headers to all responses
    """
    
    def process_response(self, request, response):
        # Security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # HSTS (only in production with HTTPS)
        if not settings.DEBUG and request.is_secure():
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response


class RateLimitMiddleware(MiddlewareMixin):
    """
    Basic rate limiting for API endpoints
    """
    
    def process_request(self, request):
        # Only apply to API endpoints
        if not request.path.startswith('/api/'):
            return None
        
        # Get client identifier
        if request.user.is_authenticated:
            identifier = f"user:{request.user.id}"
        else:
            identifier = f"ip:{self.get_client_ip(request)}"
        
        # Check rate limit
        cache_key = f"rate_limit:{identifier}"
        requests = cache.get(cache_key, 0)
        
        if requests >= 100:  # 100 requests per minute
            return JsonResponse(
                {'error': 'Rate limit exceeded'},
                status=429
            )
        
        # Increment counter
        cache.set(cache_key, requests + 1, timeout=60)
    
    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class CacheControlMiddleware(MiddlewareMixin):
    """
    Add cache control headers for static and API responses
    """
    
    def process_response(self, request, response):
        # Static files - cache for 1 year
        if request.path.startswith('/static/'):
            response['Cache-Control'] = 'public, max-age=31536000, immutable'
            return response
        
        # API responses - cache for 5 minutes if GET
        if request.path.startswith('/api/') and request.method == 'GET':
            response['Cache-Control'] = 'public, max-age=300'
            return response
        
        # HTML pages - no cache
        if response.get('Content-Type', '').startswith('text/html'):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        
        return response


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Log all requests for debugging and monitoring
    """
    
    def process_request(self, request):
        # Log request details
        logger.info(
            f"{request.method} {request.path} - "
            f"User: {request.user.username if request.user.is_authenticated else 'Anonymous'}"
        )
    
    def process_exception(self, request, exception):
        # Log exceptions
        logger.error(
            f"Exception in {request.method} {request.path}: {str(exception)}",
            exc_info=True
        )


class DatabaseQueryMiddleware(MiddlewareMixin):
    """
    Monitor database query count and slow queries
    """
    
    def process_request(self, request):
        from django.db import connection
        _request_data.initial_queries = len(connection.queries)
    
    def process_response(self, request, response):
        from django.db import connection
        
        if hasattr(_request_data, 'initial_queries'):
            query_count = len(connection.queries) - _request_data.initial_queries
            
            # Log queries in debug mode
            if settings.DEBUG:
                logger.debug(f"Queries: {query_count} for {request.path}")
            
            # Add query count header in debug mode
            if settings.DEBUG:
                response['X-DB-Queries'] = str(query_count)
            
            # Warn about too many queries
            if query_count > 50:
                logger.warning(
                    f"High query count: {query_count} queries for {request.path}"
                )
        
        return response


class MaintenanceModeMiddleware(MiddlewareMixin):
    """
    Maintenance mode middleware
    """
    
    def process_request(self, request):
        # Check if maintenance mode is enabled
        maintenance_mode = cache.get('maintenance_mode', False)
        
        if maintenance_mode:
            # Allow superusers and staff
            if request.user.is_authenticated and (
                request.user.is_superuser or request.user.is_staff
            ):
                return None
            
            # Allow health check
            if request.path == '/health/':
                return None
            
            # Return maintenance page
            return JsonResponse(
                {
                    'error': 'System under maintenance',
                    'message': 'The system is currently under maintenance. Please try again later.'
                },
                status=503
            )


class BaseURLMiddleware(MiddlewareMixin):
    """Expose the configured site origin on the request."""

    def process_request(self, request):
        request.base_url = getattr(settings, 'BASE_URL', 'https://daluailiraq.com')


class ImageOptimizationMiddleware(MiddlewareMixin):
    """Attach image delivery settings to the request."""

    def process_request(self, request):
        request.image_optimization_enabled = getattr(settings, 'IMAGE_OPTIMIZATION_ENABLED', True)
        request.image_convert_to_webp = getattr(settings, 'IMAGE_CONVERT_TO_WEBP', True)
        request.image_quality = getattr(settings, 'IMAGE_QUALITY', 85)
        request.cdn_enabled = getattr(settings, 'CDN_ENABLED', False)


class CDNMiddleware(MiddlewareMixin):
    """Cache static and media responses immutably when a CDN fronting is enabled."""

    def process_response(self, request, response):
        cdn_enabled = getattr(settings, 'CDN_ENABLED', False)
        if cdn_enabled and request.path.startswith(('/static/', '/media/')):
            response['Cache-Control'] = 'public, max-age=31536000, immutable'
            response['X-Content-Type-Options'] = 'nosniff'
        return response


class GymUserCompatMiddleware(MiddlewareMixin):
    """توافق حسابات auth.User مع شاشات نظام الأندية (gym).

    شاشات /gym/ مصممة لمستخدمي accounts.User الذين يملكون account_type.
    عند دخول مستخدم دلال (auth.User) إلى هذه الشاشات كان request.user.account_type
    يرمي AttributeError → 500. نضبط السمة على None فتعمل فحوصات الصلاحية
    كرفض نظيف (redirect) بدل الانهيار.
    """

    def process_request(self, request):
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated and not hasattr(user, 'account_type'):
            try:
                user.account_type = None
            except Exception:
                pass
