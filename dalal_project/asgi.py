"""
ASGI config for dalal_project project.
Supports both HTTP and WebSocket (Django Channels).
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')

# Base Django ASGI application
django_asgi_app = get_asgi_application()

# WebSocket support
USE_WEBSOCKETS = os.getenv('USE_WEBSOCKETS', 'False').lower() == 'true'

if USE_WEBSOCKETS:
    try:
        from channels.routing import ProtocolTypeRouter, URLRouter
        from channels.auth import AuthMiddlewareStack
        from django.urls import re_path

        # Import routing configuration
        try:
            from properties import routing
            websocket_urlpatterns = routing.websocket_urlpatterns
        except ImportError:
            # Fallback to direct import if routing module not found
            try:
                from properties.consumers import ChatConsumer, NotificationConsumer
                websocket_urlpatterns = [
                    re_path(r'ws/chat/(?P<conversation_id>[^/]+)/$', ChatConsumer.as_asgi()),
                    re_path(r'ws/notifications/$', NotificationConsumer.as_asgi()),
                ]
            except ImportError:
                websocket_urlpatterns = []

        if websocket_urlpatterns:
            application = ProtocolTypeRouter({
                "http": django_asgi_app,
                "websocket": AuthMiddlewareStack(
                    URLRouter(websocket_urlpatterns)
                ),
            })
        else:
            # No WebSocket routes configured, use HTTP only
            application = django_asgi_app
    except ImportError as e:
        # Channels not installed, fall back to HTTP only
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Channels not available ({e}), falling back to HTTP-only ASGI")
        application = django_asgi_app
else:
    # WebSockets disabled, use HTTP only
    application = django_asgi_app
