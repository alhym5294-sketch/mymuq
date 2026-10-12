"""
Rate Limiting Middleware
Prevent abuse and protect against DDoS attacks
"""

import time
import logging
from django.core.cache import cache
from django.http import JsonResponse
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


logger = logging.getLogger(__name__)


class RateLimitMiddleware(MiddlewareMixin):
    """
    Rate limiting middleware to prevent abuse
    """
    
    # Default rate limits (requests per minute)
    DEFAULT_LIMITS = {
        'default': 60,  # 60 requests per minute
        'api': 100,    # 100 requests per minute for API
        'auth': 10,    # 10 requests per minute for auth endpoints
        'upload': 20,  # 20 requests per minute for uploads
    }
    
    # Rate limit window in seconds
    WINDOW_SIZE = 60
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.limits = getattr(settings, 'RATE_LIMITS', self.DEFAULT_LIMITS)
        self.enabled = getattr(settings, 'RATE_LIMIT_ENABLED', True)
        self.burst_limit = getattr(settings, 'RATE_LIMIT_BURST', 10)
        # Add sync/async compatibility
        self.async_mode = False
    
    def process_request(self, request):
        """Process incoming request for rate limiting"""
        if not self.enabled:
            return None
        
        # Skip rate limiting for health checks
        if request.path == '/health/':
            return None
        
        # Get client identifier
        client_id = self._get_client_id(request)
        
        # Determine rate limit based on request type
        limit = self._get_rate_limit(request)
        
        # Check rate limit
        if self._is_rate_limited(client_id, limit):
            logger.warning(f"Rate limit exceeded for {client_id} on {request.path}")
            return JsonResponse({
                'error': 'Rate limit exceeded',
                'message': 'Too many requests. Please try again later.',
                'retry_after': self.WINDOW_SIZE
            }, status=429)
        
        # Record request
        self._record_request(client_id)
        
        return None
    
    def _get_client_id(self, request):
        """Get unique client identifier"""
        # Try to get user ID if authenticated
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            return f"user_{user.id}"
        
        # Fall back to IP address
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', 'unknown')
        
        return f"ip_{ip}"
    
    def _get_rate_limit(self, request):
        """Determine rate limit based on request type"""
        path = request.path.lower()
        
        # Auth endpoints
        if any(endpoint in path for endpoint in ['/login', '/register', '/logout', '/password']):
            return self.limits.get('auth', self.limits['default'])
        
        # Upload endpoints
        if any(endpoint in path for endpoint in ['/upload', '/media', '/file']):
            return self.limits.get('upload', self.limits['default'])
        
        # API endpoints
        if path.startswith('/api/'):
            return self.limits.get('api', self.limits['default'])
        
        # Default limit
        return self.limits.get('default', 60)
    
    def _is_rate_limited(self, client_id, limit):
        """Check if client has exceeded rate limit"""
        cache_key = f"rate_limit_{client_id}"
        
        # Get current request count
        request_count = cache.get(cache_key, 0)
        
        # Check burst limit
        if request_count >= self.burst_limit:
            # Check if in burst window
            burst_key = f"rate_limit_burst_{client_id}"
            burst_count = cache.get(burst_key, 0)
            
            if burst_count >= self.burst_limit:
                return True
        
        # Check regular limit
        return request_count >= limit
    
    def _record_request(self, client_id):
        """Record request for rate limiting"""
        cache_key = f"rate_limit_{client_id}"
        burst_key = f"rate_limit_burst_{client_id}"
        
        # Increment request count
        # Redis returns None for non-existent keys, LocMemCache raises ValueError
        try:
            request_count = cache.incr(cache_key)
        except ValueError:
            # LocMemCache throws ValueError for non-existent keys
            cache.set(cache_key, 1, self.WINDOW_SIZE)
            request_count = 1
        
        # Set initial value with expiry (for Redis behavior)
        if request_count is None:
            cache.set(cache_key, 1, self.WINDOW_SIZE)
            request_count = 1
        else:
            # Ensure expiry is set
            cache.touch(cache_key, self.WINDOW_SIZE)
        
        # Track burst requests
        try:
            burst_count = cache.incr(burst_key)
        except ValueError:
            # LocMemCache throws ValueError for non-existent keys
            cache.set(burst_key, 1, 10)
            burst_count = 1
        
        if burst_count is None:
            cache.set(burst_key, 1, 10)  # 10 second burst window
        else:
            cache.touch(burst_key, 10)


class APIRateLimitMiddleware(MiddlewareMixin):
    """
    Specific rate limiting for API endpoints
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.enabled = getattr(settings, 'API_RATE_LIMIT_ENABLED', True)
        self.requests_per_minute = getattr(settings, 'API_RATE_LIMIT', 100)
        self.requests_per_hour = getattr(settings, 'API_RATE_LIMIT_HOUR', 1000)
        # Add sync/async compatibility
        self.async_mode = False
    
    def process_request(self, request):
        """Process API request for rate limiting"""
        if not self.enabled or not request.path.startswith('/api/'):
            return None
        
        client_id = self._get_client_id(request)
        
        # Check minute limit
        minute_key = f"api_rate_minute_{client_id}"
        minute_count = cache.get(minute_key, 0)
        
        if minute_count >= self.requests_per_minute:
            return JsonResponse({
                'error': 'API rate limit exceeded',
                'message': f'Maximum {self.requests_per_minute} requests per minute',
                'retry_after': 60
            }, status=429)
        
        # Check hour limit
        hour_key = f"api_rate_hour_{client_id}"
        hour_count = cache.get(hour_key, 0)
        
        if hour_count >= self.requests_per_hour:
            return JsonResponse({
                'error': 'API rate limit exceeded',
                'message': f'Maximum {self.requests_per_hour} requests per hour',
                'retry_after': 3600
            }, status=429)
        
        # Record requests
        # Initialize counters if they don't exist
        if not cache.get(minute_key):
            cache.set(minute_key, 1, 60)
        else:
            cache.incr(minute_key)
        
        if not cache.get(hour_key):
            cache.set(hour_key, 1, 3600)
        else:
            cache.incr(hour_key)
        
        return None
    
    def _get_client_id(self, request):
        """Get unique client identifier"""
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            return f"api_user_{user.id}"
        
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', 'unknown')
        
        return f"api_ip_{ip}"


def check_rate_limit(client_id, limit, window=60):
    """
    Check if client has exceeded rate limit
    
    Args:
        client_id: Unique client identifier
        limit: Maximum requests allowed
        window: Time window in seconds (default: 60)
        
    Returns:
        tuple: (is_limited, remaining_requests)
    """
    cache_key = f"rate_limit_{client_id}"
    request_count = cache.get(cache_key, 0)
    
    is_limited = request_count >= limit
    remaining = max(0, limit - request_count)
    
    return is_limited, remaining


def record_request(client_id, window=60):
    """
    Record a request for rate limiting
    
    Args:
        client_id: Unique client identifier
        window: Time window in seconds (default: 60)
    """
    cache_key = f"rate_limit_{client_id}"
    request_count = cache.incr(cache_key)
    
    if request_count is None:
        cache.set(cache_key, 1, window)
    else:
        cache.touch(cache_key, window)