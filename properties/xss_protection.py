"""
XSS Protection Utilities
Cross-Site Scripting prevention and sanitization
"""

import re
import html
from django.utils.safestring import mark_safe
from django.utils.html import escape
from bleach import clean
from bleach.css_sanitizer import CSSSanitizer


class XSSSanitizer:
    """Sanitize user input to prevent XSS attacks"""
    
    # Default allowed HTML tags
    ALLOWED_TAGS = [
        'p', 'br', 'strong', 'em', 'u', 'b', 'i',
        'ul', 'ol', 'li', 'a', 'span', 'div',
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'blockquote', 'code', 'pre'
    ]
    
    # Default allowed attributes
    ALLOWED_ATTRIBUTES = {
        'a': ['href', 'title', 'target'],
        'img': ['src', 'alt', 'title'],
        'div': ['class'],
        'span': ['class'],
        'p': ['class'],
    }
    
    # Default allowed protocols
    ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']
    
    @staticmethod
    def sanitize_html(input_html, allowed_tags=None, allowed_attributes=None):
        """
        Sanitize HTML input to prevent XSS
        
        Args:
            input_html: Raw HTML input from user
            allowed_tags: List of allowed HTML tags (default: ALLOWED_TAGS)
            allowed_attributes: Dict of allowed attributes (default: ALLOWED_ATTRIBUTES)
            
        Returns:
            str: Sanitized HTML
        """
        if not input_html:
            return ''
        
        if allowed_tags is None:
            allowed_tags = XSSSanitizer.ALLOWED_TAGS
        
        if allowed_attributes is None:
            allowed_attributes = XSSSanitizer.ALLOWED_ATTRIBUTES
        
        try:
            # Use bleach for HTML sanitization
            sanitized = clean(
                input_html,
                tags=allowed_tags,
                attributes=allowed_attributes,
                protocols=XSSSanitizer.ALLOWED_PROTOCOLS,
                strip=True
            )
            return sanitized
        except ImportError:
            # Fallback to basic escaping if bleach not available
            return escape(input_html)
    
    @staticmethod
    def sanitize_text(input_text):
        """
        Sanitize plain text input
        
        Args:
            input_text: Raw text input from user
            
        Returns:
            str: Escaped text
        """
        if not input_text:
            return ''
        
        return escape(str(input_text))
    
    @staticmethod
    def sanitize_url(input_url):
        """
        Sanitize URL input
        
        Args:
            input_url: Raw URL input from user
            
        Returns:
            str: Sanitized URL or empty string if invalid
        """
        if not input_url:
            return ''
        
        # Basic URL validation
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE
        )
        
        if not url_pattern.match(input_url):
            return ''
        
        return input_url
    
    @staticmethod
    def sanitize_filename(filename):
        """
        Sanitize filename to prevent path traversal
        
        Args:
            filename: Raw filename input
            
        Returns:
            str: Sanitized filename
        """
        if not filename:
            return ''
        
        # Remove path traversal attempts
        filename = filename.replace('..', '').replace('/', '').replace('\\', '')
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"|?*]', '', filename)
        
        # Limit length
        if len(filename) > 255:
            filename = filename[:255]
        
        return filename
    
    @staticmethod
    def sanitize_css(input_css):
        """
        Sanitize CSS input
        
        Args:
            input_css: Raw CSS input
            
        Returns:
            str: Sanitized CSS
        """
        if not input_css:
            return ''
        
        try:
            # Use bleach for CSS sanitization
            css_sanitizer = CSSSanitizer(
                allowed_css_properties=[
                    'color', 'background-color', 'font-size', 'font-family',
                    'margin', 'padding', 'border', 'width', 'height',
                    'display', 'position', 'top', 'left', 'right', 'bottom'
                ],
                allowed_protocols=['http', 'https']
            )
            
            sanitized = clean(
                input_css,
                tags=['style'],
                attributes={'style': ['type']},
                css_sanitizer=css_sanitizer
            )
            return sanitized
        except ImportError:
            # Fallback: remove style tags entirely
            return re.sub(r'<style[^>]*>.*?</style>', '', input_css, flags=re.IGNORECASE | re.DOTALL)


class ContentSecurityPolicy:
    """Content Security Policy headers configuration"""
    
    DEFAULT_DIRECTIVES = {
        'default-src': "'self'",
        'script-src': "'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net",
        'style-src': "'self' 'unsafe-inline' https://cdn.jsdelivr.net",
        'img-src': "'self' data: https:",
        'font-src': "'self' https://cdn.jsdelivr.net",
        'connect-src': "'self' https://api.example.com",
        'frame-src': "'none'",
        'object-src': "'none'",
        'base-uri': "'self'",
        'form-action': "'self'",
        'frame-ancestors': "'none'",
        'report-uri': '/csp-report/',
    }
    
    @staticmethod
    def generate_csp_header(directives=None):
        """
        Generate Content Security Policy header
        
        Args:
            directives: Custom directives (default: DEFAULT_DIRECTIVES)
            
        Returns:
            str: CSP header value
        """
        if directives is None:
            directives = ContentSecurityPolicy.DEFAULT_DIRECTIVES
        
        policy_parts = []
        for directive, value in directives.items():
            policy_parts.append(f"{directive} {value}")
        
        return '; '.join(policy_parts)
    
    @staticmethod
    def get_csp_middleware():
        """
        Get CSP middleware configuration for Django
        
        Returns:
            dict: Middleware configuration
        """
        return {
            'Content-Security-Policy': ContentSecurityPolicy.generate_csp_header(),
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
        }


def sanitize_user_input(input_data, input_type='text'):
    """
    Generic user input sanitization
    
    Args:
        input_data: Raw user input
        input_type: Type of input ('text', 'html', 'url', 'filename', 'css')
        
    Returns:
        str: Sanitized input
    """
    if input_data is None:
        return ''
    
    sanitizers = {
        'text': XSSSanitizer.sanitize_text,
        'html': XSSSanitizer.sanitize_html,
        'url': XSSSanitizer.sanitize_url,
        'filename': XSSSanitizer.sanitize_filename,
        'css': XSSSanitizer.sanitize_css,
    }
    
    sanitizer = sanitizers.get(input_type, XSSSanitizer.sanitize_text)
    return sanitizer(input_data)


def safe_render_template(template, context):
    """
    Safely render template with auto-escaping
    
    Args:
        template: Django template object
        context: Template context
        
    Returns:
        str: Rendered HTML with proper escaping
    """
    # Django templates auto-escape by default in production
    # This function ensures that auto-escaping is respected
    return template.render(context)