"""
Modern REST API Endpoints
Enhanced API with pagination, filtering, and search
"""
from rest_framework import viewsets, status, filters, serializers as drf_serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q, Count, Avg
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class EnvelopeResponseMixin:
    """Unified {'success', 'data', 'pagination'} response contract for v1."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if 200 <= response.status_code < 300 and isinstance(response.data, (dict, list)):
            body = response.data
            if isinstance(body, dict) and 'count' in body and 'results' in body:
                response.data = {
                    'success': True,
                    'data': body['results'],
                    'pagination': {k: body.get(k) for k in ('count', 'next', 'previous')},
                }
            elif not (isinstance(body, dict) and 'success' in body):
                response.data = {'success': True, 'data': body, 'pagination': None}
        return response


class PropertyViewSet(EnvelopeResponseMixin, viewsets.ModelViewSet):
    """
    Modern Property API ViewSet
    """
    from .models import Property
    from .serializers import PropertySerializer
    
    queryset = Property.objects.filter(status='published')
    serializer_class = PropertySerializer
    permission_classes = [AllowAny]
    WRITE_ACTIONS = ('create', 'update', 'partial_update', 'destroy')

    def get_permissions(self):
        if self.action in self.WRITE_ACTIONS:
            return [IsAuthenticated()]
        return super().get_permissions()

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description', 'district', 'city']
    ordering_fields = ['price', 'created_at', 'area', 'views_count']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get optimized queryset with filters"""
        queryset = super().get_queryset().select_related(
            'owner', 'broker', 'office'
        ).prefetch_related('gallery_images')
        
        # Apply filters from query params
        filters = self.request.query_params
        
        # Location filters
        if filters.get('governorate'):
            queryset = queryset.filter(governorate=filters['governorate'])
        if filters.get('city'):
            queryset = queryset.filter(city=filters['city'])
        
        # Price range
        if filters.get('min_price'):
            queryset = queryset.filter(price__gte=filters['min_price'])
        if filters.get('max_price'):
            queryset = queryset.filter(price__lte=filters['max_price'])
        
        # Area range
        if filters.get('min_area'):
            queryset = queryset.filter(area__gte=filters['min_area'])
        if filters.get('max_area'):
            queryset = queryset.filter(area__lte=filters['max_area'])
        
        # Property type
        if filters.get('type'):
            queryset = queryset.filter(type=filters['type'])
        
        # Purpose
        if filters.get('purpose'):
            queryset = queryset.filter(purpose=filters['purpose'])
        
        # Featured only
        if filters.get('featured') == 'true':
            queryset = queryset.filter(is_featured=True)
        
        # Verified only
        if filters.get('verified') == 'true':
            queryset = queryset.filter(is_verified=True)
        
        return queryset.distinct()
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured properties"""
        queryset = self.get_queryset().filter(is_featured=True)[:20]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get latest properties"""
        queryset = self.get_queryset().order_by('-created_at')[:20]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get most viewed properties"""
        queryset = self.get_queryset().order_by('-views_count')[:20]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        """Record property view"""
        from .analytics_utils import track_property_view
        
        property_obj = self.get_object()
        track_property_view(pk, request)
        
        return Response({
            'success': True,
            'views_count': property_obj.views_count
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def like(self, request, pk=None):
        """Like/unlike property"""
        from .models import PropertyLike
        
        property_obj = self.get_object()
        like, created = PropertyLike.objects.get_or_create(
            user=request.user,
            property=property_obj
        )
        
        if not created:
            like.delete()
            return Response({'liked': False})
        
        return Response({'liked': True})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def save(self, request, pk=None):
        """Save/unsave property to favorites"""
        from .models import PropertySave
        
        property_obj = self.get_object()
        save, created = PropertySave.objects.get_or_create(
            user=request.user,
            property=property_obj
        )
        
        if not created:
            save.delete()
            return Response({'saved': False})
        
        return Response({'saved': True})
    
    @action(detail=True, methods=['get'])
    def similar(self, request, pk=None):
        """Get similar properties"""
        from .search_filters import QuickSearch
        
        similar = QuickSearch.get_similar_properties(pk, limit=6)
        serializer = self.get_serializer(similar, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get property statistics"""
        from .models import Property
        
        stats = {
            'total': Property.objects.count(),
            'total_properties': Property.objects.count(),
            'published': Property.objects.filter(status='published').count(),
            'featured': Property.objects.filter(is_featured=True).count(),
            'verified': Property.objects.filter(is_verified=True).count(),
            'average_price': Property.objects.filter(status='published').aggregate(
                avg=Avg('price')
            )['avg'] or 0,
            'by_type': list(
                Property.objects.filter(status='published')
                .values('type')
                .annotate(count=Count('id'))
                .order_by('-count')
            ),
            'by_governorate': list(
                Property.objects.filter(status='published')
                .values('governorate')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            ),
        }
        
        return Response(stats)


class SearchViewSet(EnvelopeResponseMixin, viewsets.ViewSet):
    """
    Advanced Search API
    """
    permission_classes = [AllowAny]
    
    @action(detail=False, methods=['post'])
    def search(self, request):
        """Advanced property search"""
        from .advanced_search_engine import SmartSearchEngine
        
        query = request.data.get('query', '')
        filters = request.data.get('filters', {})
        
        engine = SmartSearchEngine(query_text=query, filters=filters, user=request.user)
        results = engine.search()
        
        # Paginate results
        page = int(request.data.get('page', 1))
        page_size = int(request.data.get('page_size', 20))
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total = results.count()
        properties = results[start:end]
        
        from .serializers import PropertySerializer
        serializer = PropertySerializer(properties, many=True)
        
        return Response({
            'results': serializer.data,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size
        })
    
    @action(detail=False, methods=['get'])
    def suggestions(self, request):
        """Get search suggestions"""
        query = request.query_params.get('q', '')
        
        if len(query) < 2:
            return Response({'suggestions': []})
        
        from .models import Property
        
        # Get matching locations
        locations = Property.objects.filter(
            Q(governorate__icontains=query) |
            Q(city__icontains=query) |
            Q(district__icontains=query)
        ).values('governorate', 'city', 'district').distinct()[:10]
        
        # Get matching property types
        types = Property.objects.filter(
            type__icontains=query
        ).values_list('type', flat=True).distinct()[:5]
        
        suggestions = []
        
        for loc in locations:
            if loc['governorate']:
                suggestions.append({
                    'type': 'location',
                    'value': loc['governorate'],
                    'label': loc['governorate']
                })
            if loc['city']:
                suggestions.append({
                    'type': 'location',
                    'value': loc['city'],
                    'label': loc['city']
                })
        
        for t in types:
            suggestions.append({
                'type': 'property_type',
                'value': t,
                'label': t
            })
        
        return Response({'suggestions': suggestions[:10]})

    @action(detail=False, methods=['get'])
    def filters(self, request):
        """Available filter facets for the search UI"""
        from .advanced_search_engine import FilterBuilder
        return Response(FilterBuilder.get_available_filters())


class NotificationInboxSerializer(drf_serializers.ModelSerializer):
    """Per-user notification inbox entry (NotificationRecipient + its Notification)."""

    title = drf_serializers.CharField(source='notification.title', read_only=True)
    message = drf_serializers.CharField(source='notification.description', read_only=True)
    notification_type = drf_serializers.CharField(read_only=True)
    priority = drf_serializers.CharField(source='notification.priority', read_only=True)
    link = drf_serializers.SerializerMethodField()
    icon = drf_serializers.CharField(source='notification.icon', read_only=True)
    metadata = drf_serializers.JSONField(source='notification.metadata', read_only=True)

    class Meta:
        # String ref: modern_api avoids module-level model imports; nested Meta
        # cannot see enclosing class-body names anyway.
        model = 'properties.NotificationRecipient'
        fields = [
            'id', 'title', 'message', 'notification_type', 'priority',
            'link', 'icon', 'metadata', 'is_read', 'is_clicked',
            'is_archived', 'created_at', 'read_at',
        ]
        read_only_fields = fields

    def get_link(self, obj):
        return obj.notification.button_link or ''


class NotificationViewSet(EnvelopeResponseMixin, viewsets.ReadOnlyModelViewSet):
    """
    Notification inbox API — scoped to the requesting user's
    NotificationRecipient rows (the model notify_user actually dispatches to).
    List is read-only-safe: create/update/destroy are not meaningful here.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationInboxSerializer
    http_method_names = ['get', 'post']

    def get_serializer_class(self):
        from .models import NotificationRecipient
        class _BoundSerializer(NotificationInboxSerializer):
            class Meta(NotificationInboxSerializer.Meta):
                model = NotificationRecipient
        return _BoundSerializer

    def get_queryset(self):
        from .models import NotificationRecipient
        qs = NotificationRecipient.objects.filter(
            user=self.request.user
        ).select_related('notification').order_by('-created_at')
        if self.request.GET.get('include_archived') != '1':
            qs = qs.filter(is_archived=False)
        unread = self.request.GET.get('unread')
        if unread in ('1', 'true'):
            qs = qs.filter(is_read=False)
        return qs

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all of the user's (non-archived) notifications as read"""
        self.get_queryset().update(is_read=True, read_at=timezone.now())
        return Response({'success': True})

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark one notification as read (404 if it belongs to someone else)"""
        recipient = self.get_object()
        if not recipient.is_read:
            recipient.is_read = True
            recipient.read_at = timezone.now()
            recipient.save(update_fields=['is_read', 'read_at'])
        return Response({'success': True})

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive one notification for the current user"""
        recipient = self.get_object()
        if not recipient.is_archived:
            recipient.is_archived = True
            recipient.archived_at = timezone.now()
            recipient.save(update_fields=['is_archived', 'archived_at'])
        return Response({'success': True})

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get unread notification count"""
        from .models import NotificationRecipient
        count = NotificationRecipient.objects.filter(
            user=request.user, is_read=False, is_archived=False
        ).count()
        return Response({'count': count})


class AnalyticsViewSet(viewsets.ViewSet):
    """
    Analytics API
    """
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get user dashboard analytics"""
        from .models import Property, PropertyView
        
        user = request.user
        
        # User's properties
        user_properties = Property.objects.filter(owner=user)
        
        analytics = {
            'total_properties': user_properties.count(),
            'published_properties': user_properties.filter(status='published').count(),
            'total_views': user_properties.aggregate(total=Count('views'))['total'] or 0,
            'recent_views': PropertyView.objects.filter(
                property__owner=user,
                timestamp__gte=timezone.now() - timedelta(days=7)
            ).count(),
        }
        
        return Response(analytics)
    
    @action(detail=False, methods=['get'])
    def popular_searches(self, request):
        """Get popular search terms"""
        from .analytics_utils import get_popular_searches
        
        popular = get_popular_searches(limit=10, days=7)
        return Response({'popular_searches': popular})
