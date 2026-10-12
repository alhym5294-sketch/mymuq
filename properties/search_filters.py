"""
Search Filters and Advanced Filtering System
"""
from django.db.models import Q
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)


class PropertySearchFilters:
    """Advanced property search filters"""
    
    @staticmethod
    def apply_location_filters(queryset, filters):
        """Apply location-based filters"""
        if filters.get('governorate'):
            queryset = queryset.filter(governorate=filters['governorate'])
        
        if filters.get('city'):
            queryset = queryset.filter(city=filters['city'])
        
        if filters.get('district'):
            queryset = queryset.filter(district__icontains=filters['district'])
        
        # Geospatial search (if coordinates provided)
        if filters.get('latitude') and filters.get('longitude'):
            radius = filters.get('radius', 5)  # Default 5km
            queryset = PropertySearchFilters.apply_geospatial_search(
                queryset,
                filters['latitude'],
                filters['longitude'],
                radius
            )
        
        return queryset
    
    @staticmethod
    def apply_geospatial_search(queryset, lat, lng, radius_km):
        """Apply geospatial search within radius"""
        # Simple bounding box search (can be improved with PostGIS)
        # 1 degree ≈ 111 km
        lat_delta = radius_km / 111.0
        lng_delta = radius_km / (111.0 * abs(float(lat)))
        
        return queryset.filter(
            latitude__gte=lat - lat_delta,
            latitude__lte=lat + lat_delta,
            longitude__gte=lng - lng_delta,
            longitude__lte=lng + lng_delta
        )
    
    @staticmethod
    def apply_price_filters(queryset, filters):
        """Apply price range filters"""
        min_price = filters.get('min_price')
        max_price = filters.get('max_price')
        
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        # Price per square meter filter
        if filters.get('max_price_per_sqm'):
            queryset = queryset.filter(
                price_per_square_meter__lte=filters['max_price_per_sqm']
            )
        
        return queryset
    
    @staticmethod
    def apply_area_filters(queryset, filters):
        """Apply area size filters"""
        min_area = filters.get('min_area')
        max_area = filters.get('max_area')
        
        if min_area:
            queryset = queryset.filter(area__gte=min_area)
        if max_area:
            queryset = queryset.filter(area__lte=max_area)
        
        return queryset
    
    @staticmethod
    def apply_feature_filters(queryset, filters):
        """Apply feature-based filters"""
        feature_map = {
            'has_garden': 'has_garden',
            'has_parking': 'has_parking',
            'has_elevator': 'has_elevator',
            'has_swimming_pool': 'has_swimming_pool',
            'has_security': 'has_security',
            'has_gym': 'has_gym',
            'has_maintenance': 'has_maintenance',
            'furnished': 'is_furnished',
        }
        
        for filter_key, model_field in feature_map.items():
            if filters.get(filter_key):
                queryset = queryset.filter(**{model_field: True})
        
        return queryset
    
    @staticmethod
    def apply_sorting(queryset, sort_by):
        """Apply sorting to queryset"""
        sort_options = {
            'price_asc': 'price',
            'price_desc': '-price',
            'newest': '-created_at',
            'oldest': 'created_at',
            'popular': '-views_count',
            'area_asc': 'area',
            'area_desc': '-area',
            'featured': '-is_featured',
        }
        
        if sort_by in sort_options:
            return queryset.order_by(sort_options[sort_by])
        
        return queryset.order_by('-is_featured', '-is_promoted', '-created_at')
    
    @staticmethod
    def get_popular_filters():
        """Get popular filter combinations from cache"""
        cache_key = 'popular_filters'
        popular_filters = cache.get(cache_key)
        
        if not popular_filters:
            # Generate default popular filters
            popular_filters = [
                {
                    'name': 'عقارات ميزة',
                    'filters': {'is_featured': True},
                    'icon': '⭐'
                },
                {
                    'name': 'أحدث العقارات',
                    'filters': {'sort_by': 'newest'},
                    'icon': '🆕'
                },
                {
                    'name': 'أرخص العقارات',
                    'filters': {'sort_by': 'price_asc'},
                    'icon': '💰'
                },
                {
                    'name': 'الأكثر مشاهدة',
                    'filters': {'sort_by': 'popular'},
                    'icon': '👁️'
                },
            ]
            cache.set(cache_key, popular_filters, timeout=3600)
        
        return popular_filters


class QuickSearch:
    """Quick search shortcuts"""
    
    @staticmethod
    def search_by_location(location):
        """Quick search by location"""
        from .models import Property
        return Property.objects.filter(
            Q(governorate__icontains=location) |
            Q(city__icontains=location) |
            Q(district__icontains=location),
            status='published'
        )
    
    @staticmethod
    def search_by_type(property_type):
        """Quick search by property type"""
        from .models import Property
        return Property.objects.filter(
            type=property_type,
            status='published'
        )
    
    @staticmethod
    def search_by_price_range(min_price, max_price):
        """Quick search by price range"""
        from .models import Property
        return Property.objects.filter(
            price__gte=min_price,
            price__lte=max_price,
            status='published'
        )
    
    @staticmethod
    def get_similar_properties(property_id, limit=5):
        """Get similar properties based on features"""
        from .models import Property
        
        try:
            reference_property = Property.objects.get(id=property_id)
            
            similar = Property.objects.filter(
                status='published',
                type=reference_property.type,
                governorate=reference_property.governorate
            ).exclude(id=property_id)
            
            # If we have enough results, return them
            if similar.count() >= limit:
                return similar[:limit]
            
            # Otherwise, expand search criteria
            similar = Property.objects.filter(
                status='published',
                type=reference_property.type
            ).exclude(id=property_id)
            
            return similar[:limit]
            
        except Property.DoesNotExist:
            return Property.objects.none()
