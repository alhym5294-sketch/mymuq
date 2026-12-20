"""Public v1 API mount (read-open / write-authenticated).

Mounted under /api/v1/ in dalal_project/urls.py. Notifications are exposed
as a per-user inbox backed by NotificationRecipient (what notify_user
dispatches to), not by Notification.user (which doesn't exist).
"""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .modern_api import PropertyViewSet, SearchViewSet, NotificationViewSet

router = DefaultRouter()
router.register(r'properties', PropertyViewSet, basename='property')
router.register(r'search', SearchViewSet, basename='search')
router.register(r'notifications', NotificationViewSet, basename='notification')

urlpatterns = [
    path('', include(router.urls)),
    path('statistics/',
         PropertyViewSet.as_view({'get': 'statistics'}),
         name='v1-statistics'),
]
