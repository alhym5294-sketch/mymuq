"""
Performance Optimization Utilities
Tools for improving database query performance and application speed
"""

import logging
from django.db import connection, reset_queries
from django.db.models import Prefetch, Q, Count, Sum, Avg
from django.core.cache import cache
from django.conf import settings
from functools import wraps


logger = logging.getLogger(__name__)


class QueryOptimizer:
    """Database query optimization utilities"""
    
    @staticmethod
    def optimize_property_queryset(queryset):
        """
        Optimize property queryset with select_related and prefetch_related
        
        Args:
            queryset: Property queryset
            
        Returns:
            Optimized queryset
        """
        return queryset.select_related(
            'owner', 'broker', 'broker__user'
        ).prefetch_related(
            'images', 'videos', 'features'
        )
    
    @staticmethod
    def optimize_user_queryset(queryset):
        """
        Optimize user queryset
        
        Args:
            queryset: User queryset
            
        Returns:
            Optimized queryset
        """
        return queryset.select_related('userprofile').prefetch_related(
            'saved_properties', 'userbehavior_set'
        )
    
    @staticmethod
    def optimize_auction_queryset(queryset):
        """
        Optimize auction queryset
        
        Args:
            queryset: Auction queryset
            
        Returns:
            Optimized queryset
        """
        return queryset.select_related(
            'property', 'broker', 'broker__user'
        ).prefetch_related(
            'bids', 'participants'
        )
    
    @staticmethod
    def get_count_with_cache(queryset, cache_key, timeout=300):
        """
        Get queryset count with caching
        
        Args:
            queryset: Django queryset
            cache_key: Cache key
            timeout: Cache timeout in seconds
            
        Returns:
            Count of queryset
        """
        count = cache.get(cache_key)
        if count is None:
            count = queryset.count()
            cache.set(cache_key, count, timeout)
        return count
    
    @staticmethod
    def bulk_create_objects(model_class, objects, batch_size=100):
        """
        Bulk create objects efficiently
        
        Args:
            model_class: Django model class
            objects: List of model instances
            batch_size: Batch size for bulk creation
            
        Returns:
            Created objects
        """
        return model_class.objects.bulk_create(objects, batch_size=batch_size)
    
    @staticmethod
    def bulk_update_objects(model_class, objects, fields, batch_size=100):
        """
        Bulk update objects efficiently
        
        Args:
            model_class: Django model class
            objects: List of model instances
            fields: Fields to update
            batch_size: Batch size for bulk update
            
        Returns:
            Updated objects
        """
        return model_class.objects.bulk_update(objects, fields, batch_size=batch_size)


class CacheManager:
    """Cache management utilities"""
    
    @staticmethod
    def get_or_set(cache_key, callback, timeout=300):
        """
        Get value from cache or set using callback
        
        Args:
            cache_key: Cache key
            callback: Function to generate value
            timeout: Cache timeout in seconds
            
        Returns:
            Cached or generated value
        """
        value = cache.get(cache_key)
        if value is None:
            value = callback()
            cache.set(cache_key, value, timeout)
        return value
    
    @staticmethod
    def invalidate_pattern(pattern):
        """
        Invalidate cache keys matching pattern
        
        Args:
            pattern: Pattern to match
        """
        # This requires cache backend that supports pattern-based invalidation
        # For Redis, we can use scan and delete
        try:
            from django.core.cache import cache
            if hasattr(cache, 'delete_pattern'):
                cache.delete_pattern(pattern)
            else:
                logger.warning(f"Cache backend doesn't support pattern invalidation: {pattern}")
        except Exception as e:
            logger.error(f"Error invalidating cache pattern {pattern}: {e}")
    
    @staticmethod
    def warmup_cache():
        """Warmup common cache entries"""
        from .models import Property, Broker, User
        
        # Cache common counts
        cache.set('property_count', Property.objects.filter(status='published').count(), 300)
        cache.set('broker_count', Broker.objects.filter(is_active=True).count(), 300)
        cache.set('user_count', User.objects.filter(is_active=True).count(), 300)
        
        logger.info("Cache warmed up successfully")


def query_count_monitor(func):
    """
    Decorator to monitor database query count
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if settings.DEBUG:
            reset_queries()
            initial_queries = len(connection.queries)
        
        result = func(*args, **kwargs)
        
        if settings.DEBUG:
            final_queries = len(connection.queries)
            query_count = final_queries - initial_queries
            
            if query_count > 50:  # Threshold for warning
                logger.warning(
                    f"High query count in {func.__name__}: {query_count} queries"
                )
            else:
                logger.info(f"Query count in {func.__name__}: {query_count}")
        
        return result
    
    return wrapper


def n_plus_one_check(func):
    """
    Decorator to detect N+1 query problems
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if settings.DEBUG:
            reset_queries()
            initial_queries = len(connection.queries)
        
        result = func(*args, **kwargs)
        
        if settings.DEBUG:
            final_queries = len(connection.queries)
            query_count = final_queries - initial_queries
            
            # Check for N+1 pattern (more than expected queries)
            if query_count > 20:  # Adjust threshold based on expected complexity
                logger.warning(
                    f"Possible N+1 query problem in {func.__name__}: {query_count} queries"
                )
                logger.debug(f"Queries: {connection.queries}")
        
        return result
    
    return wrapper


class PerformanceMonitor:
    """Performance monitoring utilities"""
    
    @staticmethod
    def log_slow_queries(threshold=1.0):
        """
        Log slow queries
        
        Args:
            threshold: Query time threshold in seconds
        """
        if settings.DEBUG:
            for query in connection.queries:
                if float(query['time']) > threshold:
                    logger.warning(
                        f"Slow query detected: {query['time']}s - {query['sql'][:200]}"
                    )
    
    @staticmethod
    def measure_function_time(func):
        """
        Decorator to measure function execution time
        
        Args:
            func: Function to measure
            
        Returns:
            Decorated function
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            import time
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            execution_time = end_time - start_time
            
            if execution_time > 1.0:  # Threshold for warning
                logger.warning(
                    f"Slow function execution: {func.__name__} took {execution_time:.2f}s"
                )
            else:
                logger.info(
                    f"Function execution: {func.__name__} took {execution_time:.3f}s"
                )
            
            return result
        
        return wrapper


def get_optimized_property_list(filters=None, limit=20):
    """
    Get optimized property list with caching
    
    Args:
        filters: Dictionary of filters
        limit: Maximum number of results
        
    Returns:
        List of properties
    """
    from .models import Property
    
    cache_key = f"property_list_{str(filters)}_{limit}"
    
    def get_properties():
        queryset = Property.objects.filter(status='published')
        
        if filters:
            if filters.get('category'):
                queryset = queryset.filter(category=filters['category'])
            if filters.get('price_min'):
                queryset = queryset.filter(price__gte=filters['price_min'])
            if filters.get('price_max'):
                queryset = queryset.filter(price__lte=filters['price_max'])
        
        queryset = QueryOptimizer.optimize_property_queryset(queryset)
        return list(queryset[:limit])
    
    return CacheManager.get_or_set(cache_key, get_properties, timeout=300)


def get_optimized_user_stats(user_id):
    """
    Get optimized user statistics with caching
    
    Args:
        user_id: User ID
        
    Returns:
        Dictionary of user statistics
    """
    cache_key = f"user_stats_{user_id}"
    
    def calculate_stats():
        from .models import User, Property, SavedProperty
        
        try:
            user = User.objects.get(id=user_id)
            
            stats = {
                'saved_properties': SavedProperty.objects.filter(user=user).count(),
                'total_views': 0,  # Would need to implement view tracking
                'activity_score': 0,  # Would need to implement activity tracking
            }
            
            return stats
        except User.DoesNotExist:
            return None
    
    return CacheManager.get_or_set(cache_key, calculate_stats, timeout=600)


def paginate_queryset(queryset, page=1, per_page=20):
    """
    Efficient pagination with caching
    
    Args:
        queryset: Django queryset
        page: Page number
        per_page: Items per page
        
    Returns:
        Tuple of (page_obj, paginator)
    """
    from django.core.paginator import Paginator
    
    # Cache total count
    cache_key = f"count_{queryset.model.__name__}_{str(queryset.query)}"
    total_count = CacheManager.get_or_set(
        cache_key,
        lambda: queryset.count(),
        timeout=300
    )
    
    # Create paginator with cached count
    paginator = Paginator(queryset, per_page)
    paginator._count = total_count
    
    try:
        page_obj = paginator.page(page)
    except Exception:
        page_obj = paginator.page(1)
    
    return page_obj, paginator