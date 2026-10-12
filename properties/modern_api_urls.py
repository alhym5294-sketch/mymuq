"""
Modern API URLs - مسارات API حديثة وعصرية
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import modern_api

app_name = 'modern_api'

# DRF Router for ViewSets
router = DefaultRouter()
router.register(r'properties', modern_api.PropertyViewSet, basename='property')
router.register(r'search', modern_api.SearchViewSet, basename='search')
router.register(r'notifications', modern_api.NotificationViewSet, basename='notification')
router.register(r'analytics', modern_api.AnalyticsViewSet, basename='analytics')

urlpatterns = [
    # DRF ViewSet endpoints
    path('v2/', include(router.urls)),
    
    # Legacy endpoints (keep for backward compatibility)
    path('properties/', modern_api.properties_list_api, name='properties_list'),
    path('properties/<int:property_id>/', modern_api.property_detail_api, name='property_detail'),
    path('properties/<int:property_id>/like/', modern_api.property_like_api, name='property_like'),
    path('properties/<int:property_id>/save/', modern_api.property_save_api, name='property_save'),
    path('properties/<int:property_id>/similar/', modern_api.property_similar_api, name='property_similar'),
    path('properties/compare/', modern_api.property_compare_api, name='property_compare'),
    
    # Search endpoints
    path('search/suggestions/', modern_api.search_suggestions_api, name='search_suggestions'),
    path('search/filters/', modern_api.filters_api, name='search_filters'),
    
    # Statistics endpoints
    path('statistics/', modern_api.property_statistics_api, name='property_statistics'),
    
    # User endpoints
    path('user/saved-properties/', modern_api.user_saved_properties_api, name='user_saved_properties'),
]
