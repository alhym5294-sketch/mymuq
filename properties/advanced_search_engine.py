"""
Advanced Search Engine - نظام بحث متقدم وذكي للعقارات
محرك بحث متطور مع AI و ML لتحسين نتائج البحث
"""

import logging
import re
from datetime import datetime, timedelta
from decimal import Decimal
from django.db.models import Q, F, Count, Avg, Min, Max, Case, When, Value, IntegerField
from django.utils import timezone
from django.core.cache import cache
from django.db import connection
from collections import Counter
import json

logger = logging.getLogger('properties')


class SmartSearchEngine:
    """محرك بحث ذكي متقدم"""
    
    def __init__(self, query_text='', filters=None, user=None):
        self.query_text = query_text.strip()
        self.filters = filters or {}
        self.user = user
        self.search_history = []
        self.performance_stats = {}
    
    def search(self):
        """تنفيذ البحث الذكي مع تحسين الأداء"""
        from .models import Property
        import time
        
        start_time = time.time()
        
        # Check cache first
        cache_key = self._get_cache_key()
        cached_results = cache.get(cache_key)
        if cached_results:
            logger.info(f"Cache hit for search: {self.query_text[:50]}")
            return cached_results
        
        # Start with published properties with optimization
        queryset = Property.objects.filter(status='published').select_related(
            'owner', 'broker', 'office'
        ).prefetch_related('gallery_images')
        
        # Apply text search
        if self.query_text:
            queryset = self._apply_smart_text_search(queryset)
        
        # Apply filters
        queryset = self._apply_filters(queryset)
        
        # Apply user preferences if logged in
        if self.user and self.user.is_authenticated:
            queryset = self._apply_user_preferences(queryset)
        
        # Apply intelligent sorting
        queryset = self._apply_smart_sorting(queryset)
        
        # Cache results for 5 minutes
        cache.set(cache_key, queryset, timeout=300)
        
        # Track performance
        duration = time.time() - start_time
        self.performance_stats = {
            'duration': duration,
            'query_count': len(connection.queries),
            'cached': False
        }
        
        if duration > 0.5:
            logger.warning(f"Slow search: {self.query_text[:50]} took {duration:.3f}s")
        
        # Log search
        self._log_search(results_count=queryset.count())
        
        return queryset
    
    def _apply_smart_text_search(self, queryset):
        """بحث نصي ذكي مع معالجة اللغة الطبيعية"""
        query_lower = self.query_text.lower()
        
        # Extract location keywords
        location_keywords = self._extract_location_keywords(query_lower)
        
        # Extract property type keywords
        type_keywords = self._extract_type_keywords(query_lower)
        
        # Extract price range
        price_range = self._extract_price_range(query_lower)
        
        # Extract number of rooms
        rooms = self._extract_rooms(query_lower)
        
        # Build query
        q_objects = Q()
        
        # Location search
        if location_keywords:
            location_q = Q()
            for keyword in location_keywords:
                location_q |= (
                    Q(governorate__icontains=keyword) |
                    Q(city__icontains=keyword) |
                    Q(district__icontains=keyword) |
                    Q(location__icontains=keyword)
                )
            q_objects &= location_q
        
        # Property type search
        if type_keywords:
            type_q = Q()
            for keyword in type_keywords:
                type_q |= Q(type__icontains=keyword)
            q_objects &= type_q
        
        # Price range filter
        if price_range:
            if price_range.get('min'):
                q_objects &= Q(price__gte=price_range['min'])
            if price_range.get('max'):
                q_objects &= Q(price__lte=price_range['max'])
        
        # Rooms filter
        if rooms:
            q_objects &= Q(bedrooms=rooms)
        
        # General text search if no specific patterns found
        if not (location_keywords or type_keywords or price_range or rooms):
            q_objects = (
                Q(title__icontains=self.query_text) |
                Q(description__icontains=self.query_text) |
                Q(governorate__icontains=self.query_text) |
                Q(city__icontains=self.query_text) |
                Q(district__icontains=self.query_text)
            )
        
        return queryset.filter(q_objects)
    
    def _extract_location_keywords(self, query):
        """استخراج كلمات مفتاحية للموقع"""
        from .constants import IRAQ_GOVERNORATES
        
        keywords = []
        
        # Check governorates
        for code, name in IRAQ_GOVERNORATES:
            if name.lower() in query or code.lower() in query:
                keywords.append(name)
        
        # Common location patterns
        location_patterns = [
            r'في\s+(\w+)',
            r'ب(\w+)',
            r'منطقة\s+(\w+)',
            r'حي\s+(\w+)',
        ]
        
        for pattern in location_patterns:
            matches = re.findall(pattern, query)
            keywords.extend(matches)
        
        return list(set(keywords))
    
    def _extract_type_keywords(self, query):
        """استخراج نوع العقار"""
        type_mapping = {
            'شقة': 'apartment',
            'شقق': 'apartment',
            'بيت': 'house',
            'بيوت': 'house',
            'دار': 'house',
            'فيلا': 'villa',
            'أرض': 'land',
            'أراضي': 'land',
            'مكتب': 'office',
            'مكاتب': 'office',
            'محل': 'store',
            'محلات': 'store',
            'مزرعة': 'farm',
            'عمارة': 'building',
        }
        
        keywords = []
        for arabic, english in type_mapping.items():
            if arabic in query:
                keywords.append(english)
        
        return list(set(keywords))
    
    def _extract_price_range(self, query):
        """استخراج نطاق السعر"""
        price_range = {}
        
        # Patterns for price ranges
        patterns = [
            r'من\s+(\d+(?:,\d+)*)\s+إلى\s+(\d+(?:,\d+)*)',
            r'بين\s+(\d+(?:,\d+)*)\s+و\s+(\d+(?:,\d+)*)',
            r'أقل من\s+(\d+(?:,\d+)*)',
            r'أكثر من\s+(\d+(?:,\d+)*)',
        ]
        
        # Min-Max range
        for pattern in patterns[:2]:
            match = re.search(pattern, query)
            if match:
                price_range['min'] = Decimal(match.group(1).replace(',', ''))
                price_range['max'] = Decimal(match.group(2).replace(',', ''))
                break
        
        # Less than
        if not price_range:
            match = re.search(patterns[2], query)
            if match:
                price_range['max'] = Decimal(match.group(1).replace(',', ''))
        
        # More than
        if not price_range:
            match = re.search(patterns[3], query)
            if match:
                price_range['min'] = Decimal(match.group(1).replace(',', ''))
        
        return price_range
    
    def _extract_rooms(self, query):
        """استخراج عدد الغرف"""
        patterns = [
            r'(\d+)\s+غرف?',
            r'غرف?ة?\s+(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                return int(match.group(1))
        
        return None
    
    def _apply_filters(self, queryset):
        """تطبيق الفلاتر"""
        # Governorate filter
        if self.filters.get('governorate'):
            queryset = queryset.filter(governorate=self.filters['governorate'])
        
        # Property type filter
        if self.filters.get('property_type'):
            queryset = queryset.filter(type=self.filters["property_type"])
        
        # Transaction type filter — Property has no transaction_type field;
        # the facet codes exposed by get_available_filters are purpose values.
        if self.filters.get('transaction_type'):
            queryset = queryset.filter(purpose=self.filters['transaction_type'])
        
        # Price range filter
        if self.filters.get('min_price'):
            queryset = queryset.filter(price__gte=self.filters['min_price'])
        if self.filters.get('max_price'):
            queryset = queryset.filter(price__lte=self.filters['max_price'])
        
        # Area range filter
        if self.filters.get('min_area'):
            queryset = queryset.filter(area__gte=self.filters['min_area'])
        if self.filters.get('max_area'):
            queryset = queryset.filter(area__lte=self.filters['max_area'])
        
        # Rooms filter
        if self.filters.get('rooms'):
            queryset = queryset.filter(bedrooms=self.filters["rooms"])
        
        # Bathrooms filter
        if self.filters.get('bathrooms'):
            queryset = queryset.filter(bathrooms=self.filters['bathrooms'])
        
        # Features filter
        if self.filters.get('has_garden'):
            queryset = queryset.filter(has_garden=True)
        if self.filters.get('has_parking'):
            queryset = queryset.filter(has_parking=True)
        if self.filters.get('has_elevator'):
            queryset = queryset.filter(has_elevator=True)
        if self.filters.get('has_swimming_pool'):
            queryset = queryset.filter(has_swimming_pool=True)
        
        # Verified only
        if self.filters.get('verified_only'):
            queryset = queryset.filter(is_verified=True)
        
        # Featured only
        if self.filters.get('featured_only'):
            queryset = queryset.filter(is_featured=True)
        
        # Date range
        if self.filters.get('date_from'):
            queryset = queryset.filter(created_at__gte=self.filters['date_from'])
        if self.filters.get('date_to'):
            queryset = queryset.filter(created_at__lte=self.filters['date_to'])
        
        # Location filters (Iraq)
        if self.filters.get('governorate'):
            queryset = queryset.filter(governorate=self.filters['governorate'])
        if self.filters.get('city'):
            queryset = queryset.filter(city=self.filters['city'])
        if self.filters.get('district'):
            queryset = queryset.filter(district__icontains=self.filters['district'])
        
        # Purpose filter
        if self.filters.get('purpose'):
            queryset = queryset.filter(purpose=self.filters['purpose'])
        
        # Property condition filter
        if self.filters.get('property_condition'):
            queryset = queryset.filter(property_condition=self.filters['property_condition'])
        
        # Ownership status filter
        if self.filters.get('ownership_status'):
            queryset = queryset.filter(ownership_status=self.filters['ownership_status'])
        
        # Furnishing status filter
        if self.filters.get('furnishing_status'):
            queryset = queryset.filter(furnishing_status=self.filters['furnishing_status'])
        
        # Floor range filter
        if self.filters.get('min_floor'):
            queryset = queryset.filter(floor__gte=self.filters['min_floor'])
        if self.filters.get('max_floor'):
            queryset = queryset.filter(floor__lte=self.filters['max_floor'])
        
        # Complex name filter
        if self.filters.get('complex_name'):
            queryset = queryset.filter(complex_name__icontains=self.filters['complex_name'])
        
        return queryset.distinct()
    
    def _get_cache_key(self):
        """Generate cache key for search results"""
        import hashlib
        cache_data = {
            'query': self.query_text,
            'filters': sorted(self.filters.items()),
            'user_id': self.user.id if self.user and self.user.is_authenticated else None
        }
        cache_string = json.dumps(cache_data, sort_keys=True)
        return f"search:{hashlib.md5(cache_string.encode()).hexdigest()}"
    
    def _apply_user_preferences(self, queryset):
        """تطبيق تفضيلات المستخدم على نتائج البحث"""
        if not self.user or not self.user.is_authenticated:
            return queryset
        
        try:
            from .models import UserSettings
            settings = UserSettings.objects.get(user=self.user)
            
            # Preferred governorate
            if settings.governorate:
                queryset = queryset.filter(governorate=settings.governorate)
            
            # Preferred city
            if settings.city:
                queryset = queryset.filter(city=settings.city)
            
            # Preferred property type
            if settings.preferred_property_type:
                queryset = queryset.filter(type=settings.preferred_property_type)
            
            # Preferred purpose
            if settings.preferred_purpose:
                queryset = queryset.filter(purpose=settings.preferred_purpose)
            
        except UserSettings.DoesNotExist:
            pass
        
        return queryset
        
        return queryset
    
    def _apply_user_preferences(self, queryset):
        """تطبيق تفضيلات المستخدم"""
        try:
            # Get user search history and preferences
            from .models import SearchHistory, UserSettings
            
            settings = UserSettings.objects.filter(user=self.user).first()
            if settings:
                # Apply preferred governorate
                if settings.governorate:
                    queryset = queryset.annotate(
                        preferred_location=Case(
                            When(governorate=settings.governorate, then=Value(1)),
                            default=Value(0),
                            output_field=IntegerField()
                        )
                    )
            
            # Get recent searches to understand user interests
            recent_searches = SearchHistory.objects.filter(
                user=self.user
            ).order_by('-created_at')[:10]
            
            # Boost properties similar to recently viewed
            viewed_properties = [s.property for s in recent_searches if s.property]
            if viewed_properties:
                # Boost similar property types
                common_types = Counter([p.type for p in viewed_properties]).most_common(1)
                if common_types:
                    preferred_type = common_types[0][0]
                    queryset = queryset.annotate(
                        preferred_type=Case(
                            When(type=preferred_type, then=Value(1)),
                            default=Value(0),
                            output_field=IntegerField()
                        )
                    )
        except Exception as e:
            logger.error(f"Error applying user preferences: {e}")
        
        return queryset
    
    def _apply_smart_sorting(self, queryset):
        """فرز ذكي للنتائج"""
        sort_by = self.filters.get('sort_by', 'relevance')
        
        if sort_by == 'relevance':
            # Multi-factor relevance sorting
            queryset = queryset.annotate(
                relevance_score=Case(
                    When(is_featured=True, then=Value(100)),
                    When(is_verified=True, then=Value(50)),
                    default=Value(0),
                    output_field=IntegerField()
                ) + Case(
                    When(images__isnull=False, then=Count('images') * 5),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).order_by('-relevance_score', '-created_at')
        
        elif sort_by == 'newest':
            queryset = queryset.order_by('-created_at')
        
        elif sort_by == 'oldest':
            queryset = queryset.order_by('created_at')
        
        elif sort_by == 'price_asc':
            queryset = queryset.filter(price__isnull=False).order_by('price')
        
        elif sort_by == 'price_desc':
            queryset = queryset.filter(price__isnull=False).order_by('-price')
        
        elif sort_by == 'area_asc':
            queryset = queryset.filter(area__isnull=False).order_by('area')
        
        elif sort_by == 'area_desc':
            queryset = queryset.filter(area__isnull=False).order_by('-area')
        
        elif sort_by == 'popular':
            queryset = queryset.annotate(
                popularity=F('views_count') + F('likes_count') * 2 + F('saves_count') * 3
            ).order_by('-popularity')
        
        return queryset
    
    def _log_search(self, results_count=None):
        """تسجيل البحث للتحليلات"""
        if not self.user or not self.user.is_authenticated:
            return
        
        try:
            from .models import SearchHistory
            
            SearchHistory.objects.create(
                user=self.user,
                query=self.query_text,
                filters=json.dumps(self.filters),
                results_count=(results_count if results_count is not None else 0)
            )
        except Exception as e:
            logger.error(f"Error logging search: {e}")
    
    def get_suggestions(self):
        """الحصول على اقتراحات البحث"""
        from .models import Property
        try:
            from .models import SearchHistory
        except ImportError:
            SearchHistory = None
        
        suggestions = []
        
        if not self.query_text:
            # Popular searches
            if SearchHistory and self.user and self.user.is_authenticated:
                recent = SearchHistory.objects.filter(
                    user=self.user
                ).order_by('-created_at')[:5]
                suggestions.extend([s.query for s in recent if s.query])
            
            # Trending locations
            popular_locations = Property.objects.filter(
                status='published'
            ).values('district', 'governorate').annotate(
                count=Count('id')
            ).order_by('-count')[:5]
            
            suggestions.extend([
                f"{loc['district']}, {loc['governorate']}" 
                for loc in popular_locations if loc['district']
            ])
        
        else:
            # Auto-complete based on partial query
            properties = Property.objects.filter(
                status='published'
            ).filter(
                Q(title__icontains=self.query_text) |
                Q(district__icontains=self.query_text) |
                Q(governorate__icontains=self.query_text)
            )[:10]
            
            suggestions.extend([p.title for p in properties])
        
        return list(set(suggestions))[:10]


class FilterBuilder:
    """بناء فلاتر متقدمة للبحث"""
    
    @staticmethod
    def build_price_ranges(governorate=None, property_type=None):
        """بناء نطاقات أسعار ذكية"""
        from .models import Property
        
        queryset = Property.objects.filter(
            status='published',
            price__isnull=False
        )
        
        if governorate:
            queryset = queryset.filter(governorate=governorate)
        if property_type:
            queryset = queryset.filter(type=property_type)
        
        if not queryset.exists():
            return []
        
        stats = queryset.aggregate(
            min_price=Min('price'),
            max_price=Max('price'),
            avg_price=Avg('price')
        )
        
        min_price = float(stats['min_price'] or 0)
        max_price = float(stats['max_price'] or 0)
        
        if max_price - min_price < 10000000:  # Less than 10 million
            step = 5000000  # 5 million steps
        else:
            step = 10000000  # 10 million steps
        
        ranges = []
        current = int(min_price)
        
        while current < max_price:
            next_val = current + step
            count = queryset.filter(
                price__gte=current,
                price__lt=next_val
            ).count()
            
            if count > 0:
                ranges.append({
                    'min': current,
                    'max': next_val,
                    'label': f'{current:,.0f} - {next_val:,.0f} IQD',
                    'count': count
                })
            
            current = next_val
        
        return ranges
    
    @staticmethod
    def get_available_filters():
        """الحصول على الفلاتر المتاحة"""
        from .models import Property
        from .constants import IRAQ_GOVERNORATES, PROPERTY_TYPES
        
        cache_key = 'available_filters'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        published_properties = Property.objects.filter(status='published')
        
        # Count by governorate
        governorate_counts = {}
        for code, name in IRAQ_GOVERNORATES:
            count = published_properties.filter(governorate=code).count()
            if count > 0:
                governorate_counts[code] = {'name': name, 'count': count}
        
        # Count by property type (PROPERTY_TYPES is {category: [(code, name)]})
        type_counts = {}
        for _category, _types in PROPERTY_TYPES.items():
            for code, name in _types:
                count = published_properties.filter(type=code).count()
                if count > 0:
                    type_counts[code] = {'name': name, 'count': count}
        
        # Count by transaction (purpose) — Property has no transaction_type field;
        # purpose (sale/rent/investment/auction) is the real transaction facet.
        transaction_counts = {}
        purpose_labels = dict(Property.PURPOSE_CHOICES)
        purpose_counts = published_properties.exclude(purpose__isnull=True).values('purpose').annotate(count=Count('id'))
        for row in purpose_counts:
            code = row['purpose']
            if row['count'] > 0:
                transaction_counts[code] = {
                    'name': purpose_labels.get(code, code),
                    'count': row['count'],
                }
        
        # Price statistics
        price_stats = published_properties.filter(
            price__isnull=False
        ).aggregate(
            min=Min('price'),
            max=Max('price'),
            avg=Avg('price')
        )
        
        # Area statistics
        area_stats = published_properties.filter(
            area__isnull=False
        ).aggregate(
            min=Min('area'),
            max=Max('area'),
            avg=Avg('area')
        )
        
        # Room options
        room_options = published_properties.filter(
            bedrooms__isnull=False
        ).values("bedrooms").distinct().order_by("bedrooms")
        
        filters = {
            'governorates': governorate_counts,
            'property_types': type_counts,
            'transaction_types': transaction_counts,
            'price_stats': price_stats,
            'area_stats': area_stats,
            'room_options': [r["bedrooms"] for r in room_options],
            'features': {
                'has_garden': published_properties.filter(has_garden=True).count(),
                'has_parking': published_properties.filter(has_parking=True).count(),
                'has_elevator': published_properties.filter(has_elevator=True).count(),
                'has_swimming_pool': published_properties.filter(has_swimming_pool=True).count(),
            }
        }
        
        cache.set(cache_key, filters, 1800)  # Cache for 30 minutes
        return filters


class SearchAnalytics:
    """تحليلات البحث"""
    
    @staticmethod
    def get_trending_searches(days=7, limit=10):
        """الحصول على عمليات البحث الشائعة"""
        from .models import SearchHistory
        
        cache_key = f'trending_searches_{days}_{limit}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        start_date = timezone.now() - timedelta(days=days)
        
        searches = SearchHistory.objects.filter(
            created_at__gte=start_date,
            query__isnull=False
        ).exclude(query='').values('query').annotate(
            count=Count('id')
        ).order_by('-count')[:limit]
        
        result = list(searches)
        cache.set(cache_key, result, 3600)  # Cache for 1 hour
        return result
    
    @staticmethod
    def get_no_result_searches(days=7, limit=10):
        """عمليات البحث بدون نتائج"""
        from .models import SearchHistory
        
        start_date = timezone.now() - timedelta(days=days)
        
        searches = SearchHistory.objects.filter(
            created_at__gte=start_date,
            results_count=0,
            query__isnull=False
        ).exclude(query='').values('query').annotate(
            count=Count('id')
        ).order_by('-count')[:limit]
        
        return list(searches)


# Helper function
def search_properties(query='', filters=None, user=None):
    """البحث عن العقارات"""
    engine = SmartSearchEngine(query, filters, user)
    return engine.search()
