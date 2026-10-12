"""
SEO Utilities for Dalal Platform
Provides meta tags, structured data, and SEO optimization helpers
"""
from django.utils.html import format_html
from django.conf import settings


def generate_meta_tags(title, description, keywords=None, image=None, url=None):
    """
    Generate comprehensive meta tags for SEO
    """
    meta_tags = {
        'title': title,
        'description': description,
        'keywords': keywords or '',
        'og_title': title,
        'og_description': description,
        'og_image': image or f"{settings.STATIC_URL}images/default-og.jpg",
        'og_url': url or settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else '',
        'twitter_card': 'summary_large_image',
    }
    return meta_tags


def generate_structured_data_property(property_obj):
    """
    Generate structured data (JSON-LD) for a property listing
    """
    from .models import Property
    
    if not isinstance(property_obj, Property):
        return None
    
    structured_data = {
        "@context": "https://schema.org",
        "@type": "RealEstateListing",
        "name": property_obj.title,
        "description": property_obj.description[:200] if property_obj.description else '',
        "price": str(property_obj.price),
        "priceCurrency": "IQD",
        "location": {
            "@type": "Place",
            "address": {
                "@type": "PostalAddress",
                "addressLocality": property_obj.city,
                "addressRegion": property_obj.governorate,
                "addressCountry": "IQ"
            }
        },
        "numberOfRooms": property_obj.rooms if hasattr(property_obj, 'rooms') else None,
        "floorSize": {
            "@type": "QuantitativeValue",
            "value": property_obj.area if hasattr(property_obj, 'area') else 0,
            "unitCode": "MTK"
        }
    }
    
    return structured_data


def generate_sitemap_urls():
    """
    Generate sitemap URLs for the platform
    """
    from django.urls import reverse
    from .models import Property
    
    urls = []
    
    # Static pages
    static_pages = [
        ('home', ''),
        ('explore', ''),
        ('about', ''),
    ]
    
    for name, args in static_pages:
        try:
            url = reverse(name, args=args)
            urls.append({
                'url': url,
                'priority': 0.8,
                'changefreq': 'daily'
            })
        except:
            pass
    
    # Property listings
    properties = Property.objects.filter(status='active')[:1000]
    for prop in properties:
        urls.append({
            'url': f'/property/{prop.id}/',
            'priority': 0.7,
            'changefreq': 'weekly'
        })
    
    return urls
