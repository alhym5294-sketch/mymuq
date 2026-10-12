"""
Real-time event broadcasting for chat and notifications.

Sends events through the Channels layer when WebSockets are enabled.
All functions are safe no-ops when the channel layer is unavailable,
so HTTP/polling flows keep working unchanged.
"""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings

logger = logging.getLogger(__name__)


def _group_send(group_name, event):
    if not getattr(settings, 'USE_WEBSOCKETS', False):
        return False
    try:
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return False
        async_to_sync(channel_layer.group_send)(group_name, event)
        return True
    except Exception as exc:
        logger.debug("Realtime broadcast failed for group %s: %s", group_name, exc)
        return False


def chat_group_name(conversation_id):
    return f"chat_{conversation_id}"


def notification_group_name(user_id):
    return f"notifications_{user_id}"


def serialize_chat_message(message):
    """Delegate to the single message serializer shared by REST and WebSocket reads.

    Keeping a second, leaner shape here meant live-delivered messages rendered without
    attachments, cards or status while reloaded ones had them.
    """
    from .message_service import serialize_chat_message as _serialize
    return _serialize(message)


def broadcast_message_created(message):
    return _group_send(chat_group_name(message.conversation.conversation_id), {
        'type': 'chat_message',
        'message': serialize_chat_message(message),
        'sender_id': message.sender_id,
        'timestamp': message.created_at.isoformat(),
    })


def broadcast_message_updated(message):
    return _group_send(chat_group_name(message.conversation.conversation_id), {
        'type': 'message_edited',
        'message': serialize_chat_message(message),
        'timestamp': message.updated_at.isoformat() if message.updated_at else '',
    })


def broadcast_message_deleted(message):
    return _group_send(chat_group_name(message.conversation.conversation_id), {
        'type': 'message_deleted',
        'message_id': str(message.message_id),
        'deleted_by': message.sender_id,
        'timestamp': '',
    })


def broadcast_read_receipt(message, user):
    return _group_send(chat_group_name(message.conversation.conversation_id), {
        'type': 'message_read',
        'message_id': str(message.message_id),
        'user_id': user.id,
        'timestamp': '',
    })


def broadcast_reaction(message, actor, action, reactions_data, reaction_type=''):
    return _group_send(chat_group_name(message.conversation.conversation_id), {
        'type': 'reaction',
        'message_id': str(message.message_id),
        'reaction_type': reaction_type,
        'action': action,
        'user_id': actor.id,
        'username': actor.username,
        'reactions': reactions_data,
        'timestamp': '',
    })


def send_user_notification_event(user_id, notification_payload):
    """Push an in-app notification event to a user's WebSocket channel(s)."""
    return _group_send(notification_group_name(user_id), {
        'type': 'notification',
        'notification': notification_payload,
        'timestamp': notification_payload.get('created_at', ''),
    })
