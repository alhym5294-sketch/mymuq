"""
Unified notification dispatcher for messaging and property events.

Thin, message-aware layer on top of properties.notification_system (the single
core dispatcher: in-app creation, preference gating, dedup, realtime event,
async browser push). Notification bodies never contain message content.

Called from MessageService (send_message / reactions) and property flows.
"""

import logging

from django.utils import timezone

logger = logging.getLogger(__name__)


def _message_settings(user):
    try:
        return user.message_notification_settings
    except Exception:
        return None


def dispatch_new_message(message):
    """Notify conversation participants (except the sender) about a new message."""
    from .notification_system import notify_user

    try:
        if message.message_type == 'system' or message.is_deleted:
            return
        conversation = message.conversation
        sender = message.sender
        recipients = (conversation.participants.exclude(id=sender.id)
                      if sender else conversation.participants).filter(is_active=True)

        from django.conf import settings as dj_settings
        base_url = getattr(dj_settings, 'MESSAGE_NOTIFICATION_LINK_BASE',
                           '/dashboard/messages/')
        link = f"{base_url}?conversation_id={conversation.conversation_id}"
        is_reply = getattr(message, 'reply_to_id', None) is not None
        if sender:
            sender_name = sender.username
        elif getattr(message, 'guest_session_id', None):
            sender_name = f'زائر: {message.guest_session.guest_name}'
        else:
            sender_name = 'مستخدم'

        for recipient in recipients:
            event = ('reply' if (is_reply and message.reply_to
                                 and message.reply_to.sender_id == recipient.id)
                     else 'new_message')
            ms = _message_settings(recipient)
            if ms is not None:
                if not ms.in_app_notifications:
                    continue
                if not ms.should_send_notification(event):
                    continue

            title = ('رد جديد على رسالتك' if event == 'reply' else 'رسالة جديدة')
            body = f'وصلتك رسالة جديدة من {sender_name}'

            notify_user(
                recipient, 'message', title, body, link=link,
                metadata={
                    'message_id': str(message.message_id),
                    'conversation_id': str(conversation.conversation_id),
                    'sender_id': sender.id if sender else None,
                    'event': event,
                },
                dedupe_key=f'notif:dedup:msg:{message.message_id}:user:{recipient.id}',
            )
    except Exception as exc:
        logger.error("dispatch_new_message error: %s", exc)


def dispatch_reaction(message, actor, reaction_type, action='added'):
    """Notify the message author when someone adds a reaction."""
    from .notification_system import notify_message_reaction
    if action != 'added':
        return
    try:
        notify_message_reaction(message, actor, emoji=reaction_type)
    except Exception as exc:
        logger.error("dispatch_reaction error: %s", exc)


def dispatch_property_change(property_obj, changes):
    """Notify users who were shown this property that its price/availability changed.

    `changes` is a dict of {field: {'old': ..., 'new': ...}} for tracked fields.
    """
    from .notification_system import notify_user

    try:
        if not changes:
            return
        from .models import ChatMessage, User

        price_change = changes.get('price')
        status_change = changes.get('status')

        if price_change and str(price_change['old']) == str(price_change['new']) \
                and status_change and status_change['old'] == status_change['new']:
            return

        user_ids = set(
            ChatMessage.objects
            .filter(property=property_obj)
            .values_list('conversation__participants', flat=True)
        )
        user_ids.discard(None)
        users = User.objects.filter(id__in=user_ids, is_active=True)
        owner_id = getattr(property_obj, 'broker_id', None) and \
            getattr(getattr(property_obj, 'broker', None), 'user_id', None)
        owner_id = owner_id or getattr(property_obj, 'user_id', None)

        signature = '|'.join(f"{k}:{changes[k]['new']}" for k in sorted(changes))
        link = f"/property/id/{property_obj.pk}/"

        for recipient in users:
            if owner_id and recipient.pk == owner_id:
                continue

            if price_change:
                title = 'تغيّر سعر عقار تابعته'
                body = f'تم تحديث سعر عقار "{property_obj.title}"'
            else:
                title = 'تحديث حالة عقار'
                body = (f'تغيّرت حالة عقار "{property_obj.title}" إلى '
                        f'{property_obj.get_status_display() if hasattr(property_obj, "get_status_display") else property_obj.status}')

            notify_user(
                recipient, 'property', title, body, link=link,
                metadata={
                    'property_id': property_obj.pk,
                    'event': 'property_change',
                    'changed_fields': {k: str(v['new']) for k, v in changes.items()},
                },
                dedupe_key=f"notif:dedup:prop:{property_obj.pk}:user:{recipient.id}:{hash(signature) & 0xffffff}",
            )
    except Exception as exc:
        logger.error("dispatch_property_change error: %s", exc)
