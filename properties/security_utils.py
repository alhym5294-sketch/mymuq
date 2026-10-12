"""
Security Utilities and Rate Limiting
Advanced security features for the platform
"""
import time
import hashlib
import hmac
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class SecurityUtils:
    """Security utility functions"""
    
    @staticmethod
    def get_client_ip(request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @staticmethod
    def generate_csrf_token():
        """Generate secure CSRF token"""
        import secrets
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def hash_password(password, salt=None):
        """Hash password with salt"""
        if salt is None:
            import secrets
            salt = secrets.token_hex(16)
        
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode(),
            salt.encode(),
            100000
        ).hex()
        
        return f"{salt}${key}"
    
    @staticmethod
    def verify_password(password, hashed):
        """Verify password against hash"""
        try:
            salt, key = hashed.split('$')
            new_hash = SecurityUtils.hash_password(password, salt)
            return hmac.compare_digest(new_hash, hashed)
        except:
            return False
    
    @staticmethod
    def sanitize_input(input_string):
        """Sanitize user input"""
        if not input_string:
            return ''
        
        # Remove dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', ';']
        for char in dangerous_chars:
            input_string = input_string.replace(char, '')
        
        return input_string.strip()
    
    @staticmethod
    def is_sql_injection_attempt(input_string):
        """Detect SQL injection attempts"""
        sql_keywords = [
            'DROP', 'DELETE', 'INSERT', 'UPDATE', 'SELECT',
            'UNION', 'OR', 'AND', 'WHERE', 'FROM', 'TABLE',
            '--', ';', '/*', '*/', 'xp_', 'sp_'
        ]
        
        input_upper = input_string.upper()
        
        for keyword in sql_keywords:
            if keyword in input_upper:
                return True
        
        return False
    
    @staticmethod
    def is_xss_attempt(input_string):
        """Detect XSS attempts"""
        xss_patterns = [
            '<script', 'javascript:', 'onerror=', 'onload=',
            'eval(', 'document.cookie', 'window.location',
            '<iframe', '<object', '<embed'
        ]
        
        input_lower = input_string.lower()
        
        for pattern in xss_patterns:
            if pattern in input_lower:
                return True
        
        return False
    
    @staticmethod
    def check_password_strength(password):
        """Check password strength"""
        score = 0
        feedback = []
        
        # Length check
        if len(password) >= 8:
            score += 1
        else:
            feedback.append('كلمة المرور قصيرة جداً (8 أحرف على الأقل)')
        
        if len(password) >= 12:
            score += 1
        
        # Complexity checks
        if any(c.isupper() for c in password):
            score += 1
        else:
            feedback.append('أضف حرفاً كبيراً')
        
        if any(c.islower() for c in password):
            score += 1
        else:
            feedback.append('أضف حرفاً صغيراً')
        
        if any(c.isdigit() for c in password):
            score += 1
        else:
            feedback.append('أضف رقماً')
        
        if any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?/' for c in password):
            score += 1
        else:
            feedback.append('أضف رمزاً خاصاً')
        
        # Overall strength
        if score >= 5:
            strength = 'قوية'
        elif score >= 3:
            strength = 'متوسطة'
        else:
            strength = 'ضعيفة'
        
        return {
            'strength': strength,
            'score': score,
            'feedback': feedback
        }


class RateLimiter:
    """Advanced rate limiting"""
    
    @staticmethod
    def is_rate_limited(identifier, limit, period, cache_prefix='rate_limit'):
        """
        Check if identifier is rate limited
        
        Args:
            identifier: Unique identifier (user ID, IP, etc.)
            limit: Number of requests allowed
            period: Time period in seconds
            cache_prefix: Prefix for cache keys
        
        Returns:
            tuple: (is_limited, remaining_requests, reset_time)
        """
        cache_key = f"{cache_prefix}:{identifier}"
        
        # Get current counter and expiry
        data = cache.get(cache_key, {'count': 0, 'reset_time': time.time() + period})
        
        # Check if period has expired
        if time.time() > data['reset_time']:
            data = {'count': 0, 'reset_time': time.time() + period}
        
        # Check if limit exceeded
        if data['count'] >= limit:
            return True, 0, data['reset_time']
        
        # Increment counter
        data['count'] += 1
        cache.set(cache_key, data, timeout=period)
        
        remaining = limit - data['count']
        return False, remaining, data['reset_time']
    
    @staticmethod
    def get_rate_limit_headers(identifier, limit, period):
        """Get rate limit headers for response"""
        is_limited, remaining, reset_time = RateLimiter.is_rate_limited(
            identifier, limit, period
        )
        
        return {
            'X-RateLimit-Limit': str(limit),
            'X-RateLimit-Remaining': str(remaining),
            'X-RateLimit-Reset': str(int(reset_time)),
            'X-RateLimit-Reset-After': str(int(reset_time - time.time())),
        }


class BruteForceProtection:
    """Brute force attack protection"""
    
    @staticmethod
    def record_failed_login(identifier):
        """Record failed login attempt"""
        cache_key = f"failed_login:{identifier}"
        
        # Get current count
        count = cache.get(cache_key, 0)
        count += 1
        
        # Store with 15 minute expiry
        cache.set(cache_key, count, timeout=900)
        
        # Lock account after 5 failed attempts
        if count >= 5:
            cache.set(f"locked:{identifier}", True, timeout=1800)  # 30 minutes
            return True
        
        return False
    
    @staticmethod
    def is_account_locked(identifier):
        """Check if account is locked"""
        return cache.get(f"locked:{identifier}", False)
    
    @staticmethod
    def reset_failed_login(identifier):
        """Reset failed login counter (on successful login)"""
        cache_key = f"failed_login:{identifier}"
        cache.delete(cache_key)
        
        # Also remove lock if exists
        cache.delete(f"locked:{identifier}")


class AuditLog:
    """Security audit logging"""
    
    @staticmethod
    def log_security_event(event_type, user, details=None, ip_address=None):
        """Log security event"""
        try:
            from .models import ActivityLog
            
            ActivityLog.objects.create(
                user=user,
                action=event_type,
                details=details or {},
                ip_address=ip_address,
                timestamp=timezone.now()
            )
        except Exception as e:
            logger.error(f"Failed to log security event: {e}")
    
    @staticmethod
    def log_login_attempt(user, success, ip_address):
        """Log login attempt"""
        event_type = 'login_success' if success else 'login_failed'
        AuditLog.log_security_event(
            event_type,
            user,
            details={'success': success},
            ip_address=ip_address
        )
    
    @staticmethod
    def log_password_change(user, ip_address):
        """Log password change"""
        AuditLog.log_security_event(
            'password_change',
            user,
            ip_address=ip_address
        )
    
    @staticmethod
    def log_admin_action(user, action, details, ip_address):
        """Log admin action"""
        AuditLog.log_security_event(
            f'admin_{action}',
            user,
            details=details,
            ip_address=ip_address
        )


class IPWhitelist:
    """IP whitelist management"""
    
    @staticmethod
    def is_whitelisted(ip_address):
        """Check if IP is whitelisted"""
        cache_key = 'ip_whitelist'
        whitelist = cache.get(cache_key, set())
        
        return ip_address in whitelist
    
    @staticmethod
    def add_to_whitelist(ip_address):
        """Add IP to whitelist"""
        cache_key = 'ip_whitelist'
        whitelist = cache.get(cache_key, set())
        whitelist.add(ip_address)
        cache.set(cache_key, whitelist, timeout=86400)  # 24 hours
    
    @staticmethod
    def remove_from_whitelist(ip_address):
        """Remove IP from whitelist"""
        cache_key = 'ip_whitelist'
        whitelist = cache.get(cache_key, set())
        whitelist.discard(ip_address)
        cache.set(cache_key, whitelist, timeout=86400)


class ContentModeration:
    """Content moderation utilities"""
    
    @staticmethod
    def moderate_text(text):
        """Moderate text content"""
        if not text:
            return {'approved': True, 'reason': ''}
        
        # Check for banned words
        banned_words = cache.get('banned_words', [])
        
        text_lower = text.lower()
        for word in banned_words:
            if word in text_lower:
                return {
                    'approved': False,
                    'reason': f'Contains banned word: {word}'
                }
        
        # Check for spam patterns
        spam_patterns = [
            r'http[s]?://[^\s]+',  # URLs
            r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',  # Email
            r'\$\d+',  # Money patterns
        ]
        
        import re
        for pattern in spam_patterns:
            if re.search(pattern, text):
                return {
                    'approved': False,
                    'reason': 'Contains spam pattern'
                }
        
        return {'approved': True, 'reason': ''}
    
    @staticmethod
    def moderate_image(image):
        """Moderate image content"""
        # Placeholder for image moderation
        # Could integrate with services like:
        # - Google Cloud Vision API
        # - AWS Rekognition
        # - Clarifai
        
        return {'approved': True, 'reason': ''}


class SessionSecurity:
    """Session security utilities"""
    
    @staticmethod
    def validate_session(request):
        """Validate session security"""
        if not request.user.is_authenticated:
            return True
        
        # Check session age
        session_age = timezone.now() - request.user.last_login
        
        # Force re-authentication after 24 hours
        if session_age.total_seconds() > 86400:
            return False
        
        # Check for session hijacking (IP change)
        current_ip = SecurityUtils.get_client_ip(request)
        session_ip = request.session.get('login_ip')
        
        if session_ip and session_ip != current_ip:
            logger.warning(f"Session IP change for user {request.user.username}")
            return False
        
        return True
    
    @staticmethod
    def update_session_security(request):
        """Update session security information"""
        if request.user.is_authenticated:
            request.session['login_ip'] = SecurityUtils.get_client_ip(request)
            request.session['login_time'] = timezone.now().isoformat()
            request.session.save()


class TwoFactorAuth:
    """Two-factor authentication utilities"""
    
    @staticmethod
    def generate_otp(user):
        """Generate one-time password"""
        import pyotp
        
        # Generate secret key for user
        secret = pyotp.random_base32()
        
        # Store secret
        cache.set(f"2fa_secret:{user.id}", secret, timeout=86400)
        
        # Generate TOTP
        totp = pyotp.TOTP(secret)
        otp = totp.now()
        
        return otp
    
    @staticmethod
    def verify_otp(user, otp_code):
        """Verify one-time password"""
        secret = cache.get(f"2fa_secret:{user.id}")
        
        if not secret:
            return False
        
        import pyotp
        totp = pyotp.TOTP(secret)
        
        return totp.verify(otp_code)
    
    @staticmethod
    def enable_2fa(user):
        """Enable 2FA for user"""
        from .models import UserSettings
        
        try:
            settings = UserSettings.objects.get(user=user)
            settings.two_factor_enabled = True
            settings.save()
            return True
        except UserSettings.DoesNotExist:
            return False


class SecurityHeaders:
    """Security header utilities"""
    
    @staticmethod
    def get_security_headers():
        """Get security headers dictionary"""
        return {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Permissions-Policy': 'geolocation=(self), microphone=()',
            'Cross-Origin-Opener-Policy': 'same-origin',
            'Cross-Origin-Resource-Policy': 'same-origin',
        }
