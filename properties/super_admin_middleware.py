"""
Super Admin Security Middleware
This module provides security middleware for protecting Super Admin endpoints.
"""

from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.conf import settings
import time
import logging

from .super_admin_helpers import is_super_admin, log_super_admin_action, get_active_super_admin_session

logger = logging.getLogger('properties')


class SuperAdminSecurityMiddleware:
    """
    Middleware to protect Super Admin endpoints with additional security checks.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        
        # Rate limiting configuration
        self.rate_limit = getattr(settings, 'SUPER_ADMIN_RATE_LIMIT', 100)  # requests per minute
        self.rate_limit_window = getattr(settings, 'SUPER_ADMIN_RATE_LIMIT_WINDOW', 60)  # seconds
        
        # Session timeout configuration
        self.session_timeout = getattr(settings, 'SUPER_ADMIN_SESSION_TIMEOUT', 3600)  # 1 hour
        
        # Store request timestamps for rate limiting
        self.request_timestamps = {}
    
    def __call__(self, request):
        # Only apply to Super Admin paths
        if not request.path.startswith('/super-admin/'):
            return self.get_response(request)
        
        # Check if user is authenticated
        if not request.user.is_authenticated:
            messages.error(request, "يجب تسجيل الدخول للوصول إلى هذه الصفحة.")
            return redirect('login')
        
        # Check if user is Super Admin
        if not is_super_admin(request.user):
            logger.warning(f"Non-super-admin user {request.user.username} attempted to access Super Admin endpoint: {request.path}")
            messages.error(request, "ليس لديك صلاحية للوصول إلى هذه الصفحة.")
            raise PermissionDenied("Super Admin access required")
        
        # Check rate limiting
        if not self.check_rate_limit(request):
            logger.warning(f"Rate limit exceeded for user {request.user.username}")
            messages.error(request, "تم تجاوز حد الطلبات المسموح به. يرجى المحاولة لاحقاً.")
            return redirect('super_admin_overview')
        
        # Check session timeout for view-only mode
        if self.is_view_only_mode_expired(request):
            self.end_view_only_session(request)
            messages.warning(request, "انتهت جلسة المراقبة تلقائياً.")
        
        # Log the access attempt
        self.log_access(request)
        
        # Store request timestamp for rate limiting
        self.record_request(request)
        
        response = self.get_response(request)
        
        # Add security headers
        self.add_security_headers(response)
        
        return response
    
    def check_rate_limit(self, request):
        """Check if user has exceeded rate limit"""
        user_id = request.user.id
        current_time = time.time()
        
        # Clean old timestamps
        if user_id in self.request_timestamps:
            self.request_timestamps[user_id] = [
                ts for ts in self.request_timestamps[user_id]
                if current_time - ts < self.rate_limit_window
            ]
        else:
            self.request_timestamps[user_id] = []
        
        # Check if limit exceeded
        if len(self.request_timestamps[user_id]) >= self.rate_limit:
            return False
        
        return True
    
    def record_request(self, request):
        """Record request timestamp for rate limiting"""
        user_id = request.user.id
        current_time = time.time()
        
        if user_id not in self.request_timestamps:
            self.request_timestamps[user_id] = []
        
        self.request_timestamps[user_id].append(current_time)
    
    def is_view_only_mode_expired(self, request):
        """Check if view-only session has expired"""
        if not hasattr(request, 'session'):
            return False
        
        session_start = request.session.get('super_admin_session_start')
        if not session_start:
            return False
        
        session_duration = timezone.now() - timezone.datetime.fromtimestamp(session_start)
        return session_duration.total_seconds() > self.session_timeout
    
    def end_view_only_session(self, request):
        """End expired view-only session"""
        if hasattr(request, 'session'):
            session_id = request.session.get('super_admin_session_id')
            if session_id:
                try:
                    from .models import SuperAdminSession
                    session = SuperAdminSession.objects.get(id=session_id)
                    session.end_session('Session timeout')
                except Exception:
                    pass
            
            # Clear session flags
            request.session.pop('super_admin_view_only', None)
            request.session.pop('super_admin_session_id', None)
            request.session.pop('super_admin_session_start', None)
            request.session.pop('target_dashboard_type', None)
            request.session.pop('target_dashboard_id', None)
    
    def log_access(self, request):
        """Log Super Admin access to endpoints"""
        try:
            log_super_admin_action(
                request=request,
                action='view',
                target_type='system',
                target_id=None,
                target_name=request.path,
                description=f"Accessed Super Admin endpoint: {request.path}",
                success=True
            )
        except Exception as e:
            logger.error(f"Failed to log Super Admin access: {e}")
    
    def add_security_headers(self, response):
        """Add security headers to response"""
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        # Add Super Admin specific headers
        response['X-Super-Admin-Access'] = 'granted'
        response['X-Super-Admin-User'] = getattr(getattr(response, 'wsgi_request', None), 'user', 'unknown').username if hasattr(response, 'wsgi_request') else 'unknown'
        
        return response


class SuperAdminAuditMiddleware:
    """
    Middleware to automatically log all Super Admin actions.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Only apply to Super Admin paths
        if not request.path.startswith('/super-admin/'):
            return self.get_response(request)
        
        # Store original request data for audit logging
        request._super_admin_audit_data = {
            'path': request.path,
            'method': request.method,
            'user': request.user,
            'ip': request.META.get('REMOTE_ADDR', None),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'timestamp': timezone.now(),
        }
        
        response = self.get_response(request)
        
        # Log the action after processing
        self.log_action(request, response)
        
        return response
    
    def log_action(self, request, response):
        """Log the Super Admin action"""
        try:
            if not hasattr(request, '_super_admin_audit_data'):
                return
            
            audit_data = request._super_admin_audit_data
            
            # Determine action type based on request method and path
            action = self.determine_action_type(request)
            
            # Log only if action is significant
            if action in ['modify', 'delete', 'create', 'impersonate_start', 'impersonate_end']:
                log_super_admin_action(
                    request=request,
                    action=action,
                    target_type='system',
                    target_id=None,
                    target_name=audit_data['path'],
                    description=f"{audit_data['method']} {audit_data['path']}",
                    success=response.status_code < 400,
                    error_message=None if response.status_code < 400 else f"HTTP {response.status_code}",
                )
        except Exception as e:
            logger.error(f"Failed to log Super Admin action in middleware: {e}")
    
    def determine_action_type(self, request):
        """Determine action type based on request method and path"""
        method = request.method.lower()
        path = request.path
        
        if method == 'get':
            return 'view'
        elif method == 'post':
            if 'impersonate' in path or 'view-only' in path:
                return 'impersonate_start' if 'start' in path else 'impersonate_end'
            return 'create'
        elif method == 'put' or method == 'patch':
            return 'modify'
        elif method == 'delete':
            return 'delete'
        
        return 'view'


class SuperAdminCSRFProtection:
    """
    Enhanced CSRF protection for Super Admin endpoints.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Only apply to Super Admin paths with POST/PUT/DELETE/PATCH
        if not request.path.startswith('/super-admin/'):
            return self.get_response(request)
        
        if request.method in ['POST', 'PUT', 'DELETE', 'PATCH']:
            # Additional CSRF checks for Super Admin
            if not self.validate_csrf(request):
                logger.warning(f"CSRF validation failed for Super Admin endpoint: {request.path}")
                messages.error(request, "فشل التحقق من CSRF. يرجى المحاولة مرة أخرى.")
                return redirect('super_admin_overview')
        
        return self.get_response(request)
    
    def validate_csrf(self, request):
        """Enhanced CSRF validation"""
        # Django's built-in CSRF protection should handle this
        # This is an additional layer for Super Admin endpoints
        from django.middleware.csrf import CsrfViewMiddleware
        
        csrf_middleware = CsrfViewMiddleware(lambda x: None)
        try:
            csrf_middleware.process_request(request)
            return True
        except Exception:
            return False


class SuperAdminSessionSecurity:
    """
    Enhanced session security for Super Admin users.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Only apply to Super Admin paths
        if not request.path.startswith('/super-admin/'):
            return self.get_response(request)
        
        # Check session security
        if not self.validate_session(request):
            logger.warning(f"Session validation failed for Super Admin: {request.user.username}")
            messages.error(request, "جلسة غير صالحة. يرجى تسجيل الدخول مرة أخرى.")
            return redirect('login')
        
        return self.get_response(request)
    
    def validate_session(self, request):
        """Validate session security"""
        if not hasattr(request, 'session'):
            return False
        
        # Check if session exists
        if not request.session.exists(request.session.session_key):
            return False
        
        # Check session age
        session_age = timezone.now() - request.session.get('creation_time', timezone.now())
        max_session_age = getattr(settings, 'SUPER_ADMIN_MAX_SESSION_AGE', 86400)  # 24 hours
        
        if session_age.total_seconds() > max_session_age:
            return False
        
        # Check for session fixation attempts
        if request.session.get('authenticated_at') != request.session.get('session_start'):
            return False
        
        return True