"""
Analytics Utilities for Dalal Platform
Track user interactions, property views, and engagement metrics
"""
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from .models import Property


class PropertyView(models.Model):
    """Track property views"""
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, blank=True)
    
    class Meta:
        app_label = 'properties'
        indexes = [
            models.Index(fields=['property', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.property.title} - {self.timestamp}"


class SearchQuery(models.Model):
    """Track search queries for analytics"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    query = models.CharField(max_length=500)
    filters = models.JSONField(default=dict, blank=True)
    results_count = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        app_label = 'properties'
        indexes = [
            models.Index(fields=['query']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.query} - {self.timestamp}"


def track_property_view(property_id, request):
    """Track a property view"""
    from .models import Property
    
    try:
        property_obj = Property.objects.get(id=property_id)
        
        # Get session ID
        session_id = request.session.session_key or 'anonymous'
        
        # Create view record
        PropertyView.objects.create(
            property=property_obj,
            user=request.user if request.user.is_authenticated else None,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            session_id=session_id
        )
        
        # Update property view count
        property_obj.view_count = models.F('view_count') + 1
        property_obj.save(update_fields=['view_count'])
        
        return True
    except Exception as e:
        return False


def track_search_query(query, filters, results_count, request):
    """Track a search query"""
    SearchQuery.objects.create(
        user=request.user if request.user.is_authenticated else None,
        query=query,
        filters=filters,
        results_count=results_count,
        ip_address=get_client_ip(request)
    )


def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_property_analytics(property_id, days=30):
    """Get analytics for a specific property"""
    from django.db.models import Count
    from datetime import timedelta
    
    start_date = timezone.now() - timedelta(days=days)
    
    views = PropertyView.objects.filter(
        property_id=property_id,
        timestamp__gte=start_date
    ).aggregate(
        total=Count('id'),
        unique_users=Count('user', distinct=True)
    )
    
    daily_views = PropertyView.objects.filter(
        property_id=property_id,
        timestamp__gte=start_date
    ).extra(
        select={'day': 'date(timestamp)'}
    ).values('day').annotate(
        count=Count('id')
    ).order_by('day')
    
    return {
        'total_views': views['total'],
        'unique_viewers': views['unique_users'],
        'daily_views': list(daily_views)
    }


def get_popular_searches(limit=10, days=7):
    """Get popular search queries"""
    from datetime import timedelta
    from django.db.models import Count
    
    start_date = timezone.now() - timedelta(days=days)
    
    popular = SearchQuery.objects.filter(
        timestamp__gte=start_date
    ).values('query').annotate(
        count=Count('id')
    ).order_by('-count')[:limit]
    
    return list(popular)
