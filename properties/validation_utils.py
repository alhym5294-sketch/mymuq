"""
Validation Utilities
Advanced validation helpers for forms and API requests
"""
import re
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _


class IraqiPhoneNumberValidator:
    """Validate Iraqi phone numbers"""
    
    @staticmethod
    def validate(phone_number):
        """Validate Iraqi phone number format"""
        # Remove spaces and dashes
        phone = re.sub(r'[\s-]', '', phone_number)
        
        # Iraqi phone number patterns
        patterns = [
            r'^07[0-9]{9}$',  # Mobile: 07XXXXXXXXX
            r'^0[0-9]{9}$',   # Landline: 0XXXXXXXXX
            r'^\+9647[0-9]{9}$',  # Mobile with country code
            r'^\+964[0-9]{9}$',   # Landline with country code
        ]
        
        for pattern in patterns:
            if re.match(pattern, phone):
                return True
        
        raise ValidationError(
            _('رقم الهاتف غير صحيح. يجب أن يكون رقم عراقي صحيح.'),
            code='invalid_phone'
        )


class IraqiIDValidator:
    """Validate Iraqi national ID"""
    
    @staticmethod
    def validate(national_id):
        """Validate Iraqi national ID format"""
        # Iraqi national ID is 12 digits
        if not re.match(r'^[0-9]{12}$', national_id):
            raise ValidationError(
                _('رقم الهوية الوطنية غير صحيح. يجب أن يكون 12 رقم.'),
                code='invalid_national_id'
            )
        return True


class PriceValidator:
    """Validate property prices"""
    
    @staticmethod
    def validate(price):
        """Validate price is reasonable"""
        try:
            price = int(price)
            
            if price < 0:
                raise ValidationError(
                    _('السعر لا يمكن أن يكون سالباً.'),
                    code='negative_price'
                )
            
            if price < 100000:
                raise ValidationError(
                    _('السعر منخفض جداً. يرجى التحقق من السعر.'),
                    code='price_too_low'
                )
            
            if price > 1000000000000:  # 1 trillion IQD
                raise ValidationError(
                    _('السعر مرتفع جداً. يرجى التحقق من السعر.'),
                    code='price_too_high'
                )
            
            return True
        except (ValueError, TypeError):
            raise ValidationError(
                _('السعر يجب أن يكون رقماً.'),
                code='invalid_price'
            )


class AreaValidator:
    """Validate property area"""
    
    @staticmethod
    def validate(area):
        """Validate area is reasonable"""
        try:
            area = int(area)
            
            if area < 10:
                raise ValidationError(
                    _('المساحة صغيرة جداً. الحد الأدنى 10 متر مربع.'),
                    code='area_too_small'
                )
            
            if area > 100000:  # 100,000 sq meters (10 hectares)
                raise ValidationError(
                    _('المساحة كبيرة جداً. يرجى التحقق من المساحة.'),
                    code='area_too_large'
                )
            
            return True
        except (ValueError, TypeError):
            raise ValidationError(
                _('المساحة يجب أن تكون رقماً.'),
                code='invalid_area'
            )


class CoordinateValidator:
    """Validate GPS coordinates for Iraq"""
    
    @staticmethod
    def validate_latitude(latitude):
        """Validate latitude is within Iraq's bounds"""
        try:
            lat = float(latitude)
            
            # Iraq approximate bounds
            if lat < 29.0 or lat > 37.5:
                raise ValidationError(
                    _('خط العرض خارج حدود العراق.'),
                    code='invalid_latitude'
                )
            
            return True
        except (ValueError, TypeError):
            raise ValidationError(
                _('خط العرض يجب أن يكون رقماً.'),
                code='invalid_latitude_format'
            )
    
    @staticmethod
    def validate_longitude(longitude):
        """Validate longitude is within Iraq's bounds"""
        try:
            lng = float(longitude)
            
            # Iraq approximate bounds
            if lng < 38.0 or lng > 48.5:
                raise ValidationError(
                    _('خط الطول خارج حدود العراق.'),
                    code='invalid_longitude'
                )
            
            return True
        except (ValueError, TypeError):
            raise ValidationError(
                _('خط الطول يجب أن يكون رقماً.'),
                code='invalid_longitude_format'
            )


class ImageValidator:
    """Validate uploaded images"""
    
    @staticmethod
    def validate_image_size(image):
        """Validate image size (max 10MB)"""
        max_size = 10 * 1024 * 1024  # 10MB
        
        if image.size > max_size:
            raise ValidationError(
                _('حجم الصورة كبير جداً. الحد الأقصى 10 ميغابايت.'),
                code='image_too_large'
            )
    
    @staticmethod
    def validate_image_format(image):
        """Validate image format"""
        allowed_formats = ['JPEG', 'PNG', 'WEBP', 'GIF']
        
        if image.format not in allowed_formats:
            raise ValidationError(
                _('صيغة الصورة غير مدعومة. الصيغ المدعومة: JPEG, PNG, WEBP, GIF'),
                code='invalid_image_format'
            )
    
    @staticmethod
    def validate_image_dimensions(image):
        """Validate image dimensions"""
        max_width = 4000
        max_height = 4000
        
        if image.width > max_width or image.height > max_height:
            raise ValidationError(
                _('أبعاد الصورة كبيرة جداً. الحد الأقصى 4000x4000 بكسل.'),
                code='image_dimensions_too_large'
            )


class DescriptionValidator:
    """Validate property description"""
    
    @staticmethod
    def validate_description(description):
        """Validate description length and content"""
        if len(description) < 20:
            raise ValidationError(
                _('الوصف قصير جداً. يجب أن يكون 20 حرف على الأقل.'),
                code='description_too_short'
            )
        
        if len(description) > 5000:
            raise ValidationError(
                _('الوصف طويل جداً. الحد الأقصى 5000 حرف.'),
                code='description_too_long'
            )
        
        # Check for suspicious content
        suspicious_patterns = [
            r'http[s]?://[^\s]+',  # URLs
            r'[<>]',  # HTML tags
            r'@\w+\.\w+',  # Email addresses
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, description):
                raise ValidationError(
                    _('الوصف يحتوي على محتوى غير مسموح.'),
                    code='suspicious_content'
                )
        
        return True


class EmailValidator:
    """Validate email addresses"""
    
    @staticmethod
    def validate_email(email):
        """Validate email format and domain"""
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError as DjangoValidationError
        
        try:
            validate_email(email)
        except DjangoValidationError:
            raise ValidationError(
                _('البريد الإلكتروني غير صحيح.'),
                code='invalid_email'
            )
        
        # Check for common email providers
        allowed_domains = [
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
            'icloud.com', 'protonmail.com', 'mail.ru', 'yandex.com'
        ]
        
        domain = email.split('@')[-1].lower()
        
        # Allow custom domains (伊拉克ية)
        if not any(domain.endswith(d) for d in allowed_domains) and not domain.endswith('.iq'):
            # Log suspicious domain but don't block
            pass
        
        return True


class URLValidator:
    """Validate URLs"""
    
    @staticmethod
    def validate_url(url):
        """Validate URL format"""
        from django.core.validators import URLValidator
        from django.core.exceptions import ValidationError as DjangoValidationError
        
        validator = URLValidator()
        
        try:
            validator(url)
        except DjangoValidationError:
            raise ValidationError(
                _('الرابط غير صحيح.'),
                code='invalid_url'
            )
        
        return True


class CleanTextValidator:
    """Clean and validate text input"""
    
    @staticmethod
    def clean_text(text, max_length=None, remove_html=True):
        """Clean text input"""
        if not text:
            return text
        
        # Remove HTML tags
        if remove_html:
            text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Truncate if needed
        if max_length and len(text) > max_length:
            text = text[:max_length]
        
        return text
    
    @staticmethod
    def sanitize_html(html):
        """Sanitize HTML input"""
        from django.utils.html import strip_tags
        return strip_tags(html)


class BatchValidator:
    """Validate multiple fields together"""
    
    @staticmethod
    def validate_price_per_square_meter(price, area):
        """Validate price per square meter is reasonable"""
        try:
            price = int(price)
            area = int(area)
            
            if area == 0:
                raise ValidationError(
                    _('المساحة لا يمكن أن تكون صفر.'),
                    code='zero_area'
                )
            
            price_per_sqm = price / area
            
            # Iraq average: ~1,000 - 100,000 IQD per sqm
            if price_per_sqm < 100:
                raise ValidationError(
                    _('سعر المتر المربع منخفض جداً.'),
                    code='price_per_sqm_too_low'
                )
            
            if price_per_sqm > 1000000:
                raise ValidationError(
                    _('سعر المتر المربع مرتفع جداً.'),
                    code='price_per_sqm_too_high'
                )
            
            return True
        except (ValueError, TypeError):
            raise ValidationError(
                _('السعر والمساحة يجب أن يكونا أرقاماً.'),
                code='invalid_values'
            )
    
    @staticmethod
    def validate_date_range(start_date, end_date):
        """Validate date range"""
        if start_date and end_date:
            if start_date > end_date:
                raise ValidationError(
                    _('تاريخ البداية يجب أن يكون قبل تاريخ النهاية.'),
                    code='invalid_date_range'
                )
        return True
