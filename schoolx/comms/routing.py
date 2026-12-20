"""توجيه WebSocket للإشعارات والدردشة."""
from django.urls import re_path
from .consumers import NotificationConsumer
from .consumers_chat import ChatConsumer

websocket_urlpatterns = [
    re_path(r'ws/notifications/$', NotificationConsumer.as_asgi()),
    re_path(r'ws/chat/(?P<room_id>\d+)/$', ChatConsumer.as_asgi()),
]
