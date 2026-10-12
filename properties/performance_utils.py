"""
Performance Optimization Utilities
Cache helpers, query optimization, and performance monitoring
"""
from django.core.cache import cache
from django.db import connection
from django.conf import settings
import time
import logging

logger = logging.getLogger(__name__)


class QueryTimer:
    """Context manager to time database queries"""
    
    def __init__(self, operation_name):
        self.operation_name = operation_name
        self.start_time = None
        self.query_count = 0
    
    def __enter__(self):
        self.start_time = time.time()
        self.query_count = len(connection.queries)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = time.time()
        elapsed = end_time - self.start_time
        query_count = len(connection.queries) - self.query_count
        
        logger.info(
            f"{self.operation_name}: {elapsed:.3f}s, "
            f"{query_count} queries"
        )
        
        if elapsed > 1.0:
            logger.warning(f"Slow query detected: {self.operation_name} took {elapsed:.3f}s")


def cache_with_timeout(key, timeout, func, *args, **kwargs):
    """
    Cache function result with timeout
    """
    cached_value = cache.get(key)
    if cached_value is not None:
        return cached_value
    
    result = func(*args, **kwargs)
    cache.set(key, result, timeout)
    return result


def clear_property_cache(property_id):
    """Clear cache for a specific property"""
    cache_keys = [
        f'property_{property_id}',
        f'property_detail_{property_id}',
        f'property_images_{property_id}',
    ]
    for key in cache_keys:
        cache.delete(key)


def clear_user_cache(user_id):
    """Clear cache for a specific user"""
    cache_keys = [
        f'user_properties_{user_id}',
        f'user_favorites_{user_id}',
        f'user_dashboard_{user_id}',
    ]
    for key in cache_keys:
        cache.delete(key)


def get_optimized_property_queryset():
    """
    Get optimized property queryset with select_related and prefetch_related
    """
    from .models import Property
    
    return Property.objects.select_related(
        'user',
        'city',
        'governorate'
    ).prefetch_related(
        'images',
        'propertylike_set',
        'propertysave_set'
    ).only(
        'id', 'title', 'price', 'area', 'city', 'governorate',
        'property_type', 'transaction_type', 'status', 'created_at',
        'user__username', 'user__first_name', 'user__last_name'
    )


def bulk_create_with_efficiency(model, objects, batch_size=100):
    """
    Bulk create objects with efficiency monitoring
    """
    with QueryTimer(f"Bulk create {model.__name__}"):
        return model.objects.bulk_create(objects, batch_size=batch_size)


def monitor_slow_queries(threshold=0.5):
    """
    Monitor and log slow queries
    """
    queries = connection.queries
    slow_queries = []
    
    for query in queries:
        time_taken = float(query.get('time', 0))
        if time_taken > threshold:
            slow_queries.append({
                'sql': query['sql'],
                'time': time_taken
            })
    
    if slow_queries:
        logger.warning(f"Found {len(slow_queries)} slow queries")
        for sq in slow_queries:
            logger.warning(f"Query took {sq['time']:.3f}s: {sq['sql'][:200]}")
    
    return slow_queries


class PerformanceMonitor:
    """Monitor application performance metrics"""
    
    def __init__(self):
        self.metrics = {}
        self.start_time = time.time()
    
    def start_operation(self, operation_name):
        """Start timing an operation"""
        self.metrics[operation_name] = {
            'start_time': time.time(),
            'end_time': None,
            'duration': None
        }
    
    def end_operation(self, operation_name):
        """End timing an operation"""
        if operation_name in self.metrics:
            self.metrics[operation_name]['end_time'] = time.time()
            self.metrics[operation_name]['duration'] = (
                self.metrics[operation_name]['end_time'] - 
                self.metrics[operation_name]['start_time']
            )
    
    def get_metrics(self):
        """Get all performance metrics"""
        return self.metrics
    
    def get_slow_operations(self, threshold=1.0):
        """Get operations that took longer than threshold"""
        return {
            name: metric for name, metric in self.metrics.items()
            if metric['duration'] and metric['duration'] > threshold
        }
    
    def log_summary(self):
        """Log performance summary"""
        total_duration = time.time() - self.start_time
        logger.info(f"Total session duration: {total_duration:.3f}s")
        
        for name, metric in self.metrics.items():
            if metric['duration']:
                logger.info(f"{name}: {metric['duration']:.3f}s")
