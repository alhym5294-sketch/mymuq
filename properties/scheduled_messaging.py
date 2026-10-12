"""
Advanced messaging: scheduling, drafts, undo-send, pin expiry, reply reminders.

All flows are idempotent and safe under retry: a scheduled message is claimed
with an atomic conditional UPDATE before it is sent, so two workers can never
send the same row twice.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import ChatMessage, MessageDraft, ScheduledMessage

logger = logging.getLogger(__name__)

SCHEDULED_MAX_ATTEMPTS = 3


def schedule_message(user, conversation, content, scheduled_at,
                     message_type=ChatMessage.TYPE_TEXT, reply_to=None,
                     idempotency_key=None):
    """Create a scheduled message. Raises ValidationError on bad input."""
    content = (content or '').strip()
    if not content:
        raise ValidationError('محتوى الرسالة مطلوب للجدولة')
    if not conversation.participants.filter(id=user.id).exists():
        raise ValidationError('لست مشاركاً في هذه المحادثة')
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())

    now = timezone.now()
    if scheduled_at <= now:
        raise ValidationError('وقت الجدولة يجب أن يكون في المستقبل')
    if scheduled_at > now + timedelta(days=30):
        raise ValidationError('لا يمكن الجدولة لأبعد من 30 يوماً')

    if idempotency_key:
        existing = ScheduledMessage.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return existing

    return ScheduledMessage.objects.create(
        conversation=conversation,
        sender=user,
        content=content,
        message_type=message_type,
        reply_to=reply_to,
        scheduled_at=scheduled_at,
        idempotency_key=idempotency_key,
    )


def process_due_scheduled(limit=50):
    """Send scheduled messages whose time has come. Returns number sent."""
    from .message_service import MessageService

    sent = 0
    due = ScheduledMessage.objects.filter(
        status=ScheduledMessage.STATUS_PENDING,
        scheduled_at__lte=timezone.now(),
    ).order_by('scheduled_at')[:limit]

    for item in due:
        # Atomic claim: only one worker can move pending -> processing
        claimed = ScheduledMessage.objects.filter(
            pk=item.pk, status=ScheduledMessage.STATUS_PENDING
        ).update(status=ScheduledMessage.STATUS_PROCESSING, attempts=item.attempts + 1)
        if not claimed:
            continue

        try:
            with transaction.atomic():
                # Re-check it was not cancelled while being processed
                live = ScheduledMessage.objects.filter(
                    pk=item.pk, status=ScheduledMessage.STATUS_PROCESSING
                ).first()
                if live is None:
                    continue
                message = MessageService.send_message(
                    sender=live.sender,
                    conversation=live.conversation,
                    message_type=live.message_type,
                    content=live.content,
                    reply_to=live.reply_to,
                )
                ScheduledMessage.objects.filter(pk=item.pk).update(
                    status=ScheduledMessage.STATUS_SENT,
                    created_message=message,
                    processed_at=timezone.now(),
                )
                sent += 1
        except Exception as exc:
            logger.error('Scheduled message %s failed: %s', item.pk, exc)
            new_status = (
                ScheduledMessage.STATUS_FAILED
                if item.attempts + 1 >= SCHEDULED_MAX_ATTEMPTS
                else ScheduledMessage.STATUS_PENDING
            )
            ScheduledMessage.objects.filter(pk=item.pk).update(
                status=new_status, error=str(exc)[:2000]
            )
    return sent


def process_due_reminders(limit=50):
    """Notify participants who still have not replied to reminded messages."""
    from .notification_system import notify_user

    due = ChatMessage.objects.filter(
        remind_at__isnull=False,
        remind_at__lte=timezone.now(),
        reminder_sent=False,
        is_deleted=False,
        is_recalled=False,
    ).select_related('sender', 'conversation')[:limit]

    sent = 0
    for msg in due:
        recipients = msg.conversation.participants.exclude(id=msg.sender_id).filter(is_active=True)
        reminded = 0
        for recipient in recipients:
            has_replied = ChatMessage.objects.filter(
                conversation=msg.conversation,
                sender=recipient,
                created_at__gt=msg.created_at,
                is_deleted=False,
            ).exists()
            if has_replied:
                continue
            notify_user(
                recipient, 'message',
                'تذكير بالرد',
                f'رسالة من {msg.sender.username if msg.sender else "مستخدم"} بانتظار ردك',
                link=f'/dashboard/messages/?conversation_id={msg.conversation.conversation_id}',
                metadata={'message_id': str(msg.message_id), 'event': 'reply_reminder'},
                dedupe_key=f'notif:dedup:remind:{msg.message_id}:user:{recipient.id}',
            )
            reminded += 1
        ChatMessage.objects.filter(pk=msg.pk).update(reminder_sent=True)
        sent += reminded
    return sent


def process_due_messaging():
    """Combined due-processing hook (scheduled sends + reminders)."""
    sent = process_due_scheduled()
    sent += process_due_reminders()
    return sent


def undo_send(user, message):
    """Recall a message within the undo window. Returns True on success."""
    window = getattr(settings, 'MESSAGE_UNDO_WINDOW_SECONDS', 60)
    cutoff = timezone.now() - timedelta(seconds=window)
    updated = ChatMessage.objects.filter(
        pk=message.pk,
        sender=user,
        is_recalled=False,
        is_deleted=False,
        created_at__gte=cutoff,
    ).update(is_recalled=True, recalled_at=timezone.now(), content='')
    return bool(updated)


def pin_message(user, message, until=None):
    """Pin a message, optionally with an expiry. Sender or any participant may pin.

    A past-dated ``until`` is persisted as-is; ``is_effectively_pinned`` then
    reports it as inactive, so an already-expired pin never displays.
    """
    if not message.conversation.participants.filter(id=user.id).exists():
        return False
    message.is_pinned = True
    message.pinned_until = until
    message.pinned_by = user
    message.pinned_at = timezone.now()
    message.save(update_fields=[
        'is_pinned', 'pinned_until', 'pinned_by', 'pinned_at', 'updated_at'])
    return True


def unpin_message(message):
    message.is_pinned = False
    message.pinned_until = None
    message.pinned_by = None
    message.pinned_at = None
    message.save(update_fields=[
        'is_pinned', 'pinned_until', 'pinned_by', 'pinned_at', 'updated_at'])
    return True


def is_effectively_pinned(message, now=None):
    if not message.is_pinned:
        return False
    now = now or timezone.now()
    return message.pinned_until is None or message.pinned_until > now


def save_draft(user, conversation, content, reply_to=None):
    draft, _ = MessageDraft.objects.update_or_create(
        user=user,
        conversation=conversation,
        defaults={'content': content or '', 'reply_to': reply_to},
    )
    return draft


def get_draft(user, conversation):
    return MessageDraft.objects.filter(user=user, conversation=conversation).first()


def delete_draft(user, conversation):
    deleted, _ = MessageDraft.objects.filter(user=user, conversation=conversation).delete()
    return deleted
