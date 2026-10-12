"""
Template Utilities and Helpers
Common template tags, filters, and context processors
"""
from django import template
from django.utils import timezone
from django.contrib.humanize.templatetags import humanize
import re

register = template.Library()


@register.filter
def format_price(price):
    """Format price with IQD currency"""
    if not price:
        return '0 د.ع'
    
    try:
        price = int(price)
        # Add commas for thousands
        formatted = f"{price:,}"
        return f"{formatted} د.ع"
    except (ValueError, TypeError):
        return str(price)


@register.filter
def format_area(area):
    """Format area with square meters"""
    if not area:
        return '0 م²'
    
    try:
        area = int(area)
        return f"{area:,} م²"
    except (ValueError, TypeError):
        return str(area)


@register.filter
def truncate_arabic(text, length=50):
    """Truncate Arabic text preserving word boundaries"""
    if not text:
        return ''
    
    if len(text) <= length:
        return text
    
    # Find last space before length
    truncated = text[:length]
    last_space = truncated.rfind(' ')
    
    if last_space > 0:
        truncated = truncated[:last_space]
    
    return truncated + '...'


@register.filter
def relative_time(date):
    """Show relative time in Arabic"""
    if not date:
        return ''
    
    now = timezone.now()
    diff = now - date
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return 'منذ لحظات'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f'منذ {minutes} دقيقة'
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f'منذ {hours} ساعة'
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f'منذ {days} يوم'
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f'منذ {weeks} أسبوع'
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f'منذ {months} شهر'
    else:
        years = int(seconds / 31536000)
        return f'منذ {years} سنة'


@register.simple_tag
def get_property_thumbnail(property_obj):
    """Get property thumbnail image"""
    if property_obj.images.exists():
        return property_obj.images.first().image.url
    return '/static/images/placeholder-property.jpg'


@register.simple_tag
def get_property_images(property_obj):
    """Get all property images"""
    return property_obj.images.all()


@register.simple_tag
def get_property_main_image(property_obj):
    """Get main property image"""
    main_image = property_obj.images.filter(is_main=True).first()
    if main_image:
        return main_image.image.url
    if property_obj.images.exists():
        return property_obj.images.first().image.url
    return '/static/images/placeholder-property.jpg'


@register.filter
def stars_rating(rating):
    """Convert rating to stars"""
    if not rating:
        return '☆☆☆☆☆'
    
    stars = '★' * int(rating)
    empty = '☆' * (5 - int(rating))
    return stars + empty


@register.filter
def percentage(value, total):
    """Calculate percentage"""
    if not total or total == 0:
        return 0
    
    try:
        return round((value / total) * 100, 1)
    except (ValueError, TypeError):
        return 0


@register.filter
def add_class(value, arg):
    """Add CSS class to element"""
    return f"{value} {arg}"


@register.simple_tag
def load_notifications(user):
    """Load user notifications"""
    from .models import Notification
    
    notifications = Notification.objects.filter(
        user=user,
        is_read=False
    )[:5]
    
    return notifications


@register.simple_tag
def unread_notifications_count(user):
    """Get unread notifications count"""
    from .models import Notification
    
    return Notification.objects.filter(
        user=user,
        is_read=False
    ).count()


@register.filter
def sanitize_filename(filename):
    """Sanitize filename for display"""
    if not filename:
        return ''
    
    # Remove path
    filename = filename.split('/')[-1]
    
    # Truncate if too long
    if len(filename) > 30:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:20] + '...' + (f'.{ext}' if ext else '')
    
    return filename


@register.filter
def strip_protocol(url):
    """Strip protocol from URL"""
    if not url:
        return ''
    
    return url.replace('https://', '').replace('http://', '')


@register.simple_tag
def get_site_settings():
    """Get site settings"""
    from .models import SiteSettings
    return SiteSettings.get_solo()


@register.filter
def ar_number(number):
    """Convert number to Arabic numerals"""
    if not number:
        return ''
    
    arabic_numerals = {
        '0': '٠',
        '1': '١',
        '2': '٢',
        '3': '٣',
        '4': '٤',
        '5': '٥',
        '6': '٦',
        '7': '٧',
        '8': '٨',
        '9': '٩',
    }
    
    result = str(number)
    for english, arabic in arabic_numerals.items():
        result = result.replace(english, arabic)
    
    return result


@register.filter
def is_new(date, days=7):
    """Check if item is new (within specified days)"""
    if not date:
        return False
    
    from datetime import timedelta
    return date > timezone.now() - timedelta(days=days)


@register.simple_tag
def get_user_favorites(user):
    """Get user's favorite properties"""
    if not user or not user.is_authenticated:
        return []
    
    from .models import PropertySave
    saves = PropertySave.objects.filter(user=user).select_related('property')
    return [save.property for save in saves]


@register.filter
def highlight_text(text, query):
    """Highlight search query in text"""
    if not query or not text:
        return text
    
    # Escape HTML
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    
    # Highlight matches
    pattern = re.compile(f'({re.escape(query)})', re.IGNORECASE)
    highlighted = pattern.sub(r'<mark>\1</mark>', text)
    
    return highlighted


@register.simple_tag
def get_property_features(property_obj):
    """Get property features as list"""
    features = []
    
    if property_obj.has_garden:
        features.append('حديقة')
    if property_obj.has_parking:
        features.append('موقف سيارات')
    if property_obj.has_elevator:
        features.append('مصعد')
    if property_obj.has_swimming_pool:
        features.append('مسبح')
    if property_obj.has_security:
        features.append('أمن')
    if property_obj.has_gym:
        features.append('صالة رياضية')
    if property_obj.is_furnished:
        features.append('مفروش')
    
    return features


@register.filter
def calculate_price_per_sqm(price, area):
    """Calculate price per square meter"""
    if not price or not area or area == 0:
        return 0
    
    try:
        return int(price / area)
    except (ValueError, TypeError):
        return 0


@register.simple_tag
def get_featured_properties(limit=6):
    """Get featured properties"""
    from .models import Property
    
    return Property.objects.filter(
        status='published',
        is_featured=True
    ).select_related('owner', 'broker')[:limit]


@register.simple_tag
def get_latest_properties(limit=6):
    """Get latest properties"""
    from .models import Property
    
    return Property.objects.filter(
        status='published'
    ).select_related('owner', 'broker').order_by('-created_at')[:limit]


@register.filter
def get_safe_url(url):
    """Get safe URL without protocol"""
    if not url:
        return '#'
    
    if url.startswith('http://') or url.startswith('https://'):
        return url
    
    return f'https://{url}'


@register.simple_tag
def get_broker_info(broker):
    """Get broker information"""
    if not broker:
        return None
    
    return {
        'name': broker.display_name,
        'phone': broker.phone,
        'rating': broker.rating if hasattr(broker, 'rating') else 0,
        'properties_count': broker.properties.count() if hasattr(broker, 'properties') else 0,
        'verified': broker.is_verified if hasattr(broker, 'is_verified') else False,
    }
