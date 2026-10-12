"""
Unified Notification System
Single dispatch layer for the real Notification / NotificationRecipient models.

Responsibilities:
- Create the in-app notification (Notification + NotificationRecipient)
- Then (optionally) attempt web push on the user's active devices, async
- Respect per-user preferences (UserSettings / MessageNotificationSettings)
- Deduplicate repeated events within a short window
- Never claim delivery/read - only record that the push service accepted
"""
import logging
import hashlib

from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)


class NotificationChannel:
    IN_APP = 'in_app'
    EMAIL = 'email'
    SMS = 'sms'
    PUSH = 'push'
    WEBHOOK = 'webhook'


class NotificationPriority:
    LOW = 'low'
    NORMAL = 'normal'
    HIGH = 'high'
    URGENT = 'urgent'


# event kind -> UserSettings boolean field (None = not gated by a specific pref)
_USERSETTING_FIELD = {
    'message': 'notification_messages',
    'inquiry': 'notification_messages',
    'property': 'notification_new_properties',
    'saved_search': 'notification_matching',
    'offer': 'notification_offers',
    'auction': None,
    'security': None,
    'system': None,
    'admin': None,
}


def _get_user_settings(user):
    from .models import UserSettings
    try:
        return user.settings
    except (UserSettings.DoesNotExist, AttributeError):
        return None


def _get_message_settings(user):
    from .models import MessageNotificationSettings
    try:
        return user.message_notification_settings
    except MessageNotificationSettings.DoesNotExist:
        return None


def user_wants_channel(user, event_kind, push=False):
    """Check the user's preferences for this notification kind."""
    us = _get_user_settings(user)
    if us is not None:
        if event_kind != 'security' and not us.app_notifications:
            return False
        field = _USERSETTING_FIELD.get(event_kind)
        if field and not getattr(us, field, True):
            return False

    if push:
        mns = _get_message_settings(user)
        if mns is not None:
            if mns.is_quiet_hours():
                return False
            if event_kind in ('message', 'inquiry') and not mns.browser_notifications:
                return False
    return True


def _dedupe_ok(dedupe_key, window=120):
    """Return True if this event was NOT already dispatched recently."""
    if not dedupe_key:
        return True
    token = hashlib.sha1(str(dedupe_key).encode('utf-8')).hexdigest()
    cache_key = f'notif_dedupe:{token}'
    if cache.get(cache_key):
        return False
    cache.set(cache_key, 1, timeout=window)
    return True


def notify_user(user, event_kind, title, message, link='', metadata=None,
                send_push=None, dedupe_key=None, channels=('in_app', 'push')):
    """Create an in-app notification for `user` and optionally push it.

    Returns the NotificationRecipient (in-app channel) or None if suppressed.
    In-app creation and push ATTEMPT are distinct: push success/failure is
    recorded in logs only - the recipient row never claims delivery or read.
    """
    from .models import Notification

    if user is None:
        return None
    if not _dedupe_ok(dedupe_key):
        logger.debug("Notification deduplicated: %s", dedupe_key)
        return None

    in_app_enabled = user_wants_channel(user, event_kind, push=False)
    recipient = None
    if 'in_app' in channels and in_app_enabled:
        try:
            recipient = Notification.create_for_user(
                user=user,
                notification_type=event_kind,
                title=title,
                message=message,
                link=link,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("Failed to create in-app notification for %s: %s",
                         getattr(user, 'username', '?'), str(e)[:200])
            return None

    if recipient is not None:
        try:
            from . import realtime
            realtime.send_user_notification_event(user.id, {
                'id': recipient.notification_id,
                'recipient_id': recipient.id,
                'type': event_kind,
                'title': title,
                'body': message,
                'link': link,
                'is_read': False,
                'created_at': timezone.now().isoformat(),
            })
        except Exception:
            pass

    want_push = 'push' in channels and (
        send_push if send_push is not None else in_app_enabled)
    if want_push and event_kind != 'security':
        if user_wants_channel(user, event_kind, push=True):
            try:
                from .web_push_service import web_push_service, _is_push_enabled
                if _is_push_enabled():
                    web_push_service.send_notification_to_user_async(
                        user_id=user.id,
                        title=title,
                        body=message,
                        link=link,
                        notification_id=recipient.notification_id if recipient else None,
                        notification_type=event_kind,
                        data={'metadata': metadata or {}},
                    )
            except Exception as e:
                logger.error("Push dispatch failed for %s: %s",
                             getattr(user, 'username', '?'), str(e)[:200])

    return recipient


def notify_users(users, event_kind, title, message, link='', metadata=None,
                 exclude_user_ids=(), dedupe_prefix=None, **kwargs):
    """Dispatch the same notification to several users. Returns count created."""
    created = 0
    exclude_ids = set(exclude_user_ids or ())
    for u in users:
        if u is None or u.id in exclude_ids:
            continue
        dk = f'{dedupe_prefix}:{u.id}' if dedupe_prefix else None
        r = notify_user(u, event_kind, title, message, link=link,
                        metadata=metadata, dedupe_key=dk, **kwargs)
        if r:
            created += 1
    return created


def notify_admins(event_kind, title, message, link='', metadata=None, **kwargs):
    """Notify active superusers (security & admin events)."""
    from django.contrib.auth.models import User
    admins = User.objects.filter(is_active=True, is_superuser=True).distinct()[:50]
    return notify_users(admins, event_kind, title, message, link=link,
                        metadata=metadata, **kwargs)


def admin_bulk_push(user_ids, title, body, link='/notifications/', data=None,
                    async_send=True):
    """Admin bulk push honoring each user's preferences; records NotificationLog.

    Only targets users explicitly selected by the admin (no unbounded blasts).
    """
    from django.contrib.auth.models import User
    from .models import Notification, NotificationLog, NotificationRecipient
    from .web_push_service import web_push_service, _is_push_enabled

    results = {'total': len(user_ids), 'sent': 0, 'failed': 0, 'skipped': 0,
               'errors': []}

    if not _is_push_enabled():
        results['error'] = 'push_disabled'
        return results

    notification = Notification.objects.create(
        title=title,
        description=body,
        notification_type='system',
        status='sent',
        delivery_type='push',
        button_link=link,
        sent_at=timezone.now(),
    )

    users = User.objects.filter(id__in=user_ids, is_active=True)
    for user in users:
        if not user_wants_channel(user, 'system', push=True):
            results['skipped'] += 1
            continue
        NotificationRecipient.objects.create(notification=notification, user=user)
        if async_send:
            web_push_service.send_notification_to_user_async(
                user_id=user.id, title=title, body=body, link=link,
                notification_id=notification.id, data=data or {})
            results['sent'] += 1
        else:
            r = web_push_service.send_notification_to_user(
                user_id=user.id, title=title, body=body, link=link,
                notification_id=notification.id, data=data or {})
            if r.get('success'):
                results['sent'] += 1
            else:
                results['failed'] += 1
                results['errors'].append({'user_id': user.id,
                                          'error': r.get('error')})

    NotificationLog.objects.create(
        notification=notification,
        total_sent=results['sent'],
        total_failed=results['failed'],
        error_message='; '.join(
            f"{e['user_id']}:{e['error']}" for e in results['errors'][:20]),
    )
    return results


# ---------------------------------------------------------------------------
# Event helpers (called from real system events)
# ---------------------------------------------------------------------------

def notify_new_chat_message(sender, conversation, message):
    """Chat message created -> notify other participants (never the sender)."""
    recipients = conversation.participants.exclude(id=sender.id)
    base_link = f'/dashboard/messages/?conversation_id={conversation.conversation_id}'
    prop = getattr(message, 'property', None)
    preview = (message.content or '')[:100] or (
        '📎 مرفق' if message.message_type != 'text' else '(رسالة)')

    for recipient in recipients:
        if prop is not None and _is_property_owner(recipient, prop):
            kind = 'inquiry'
            title = f'استفسار جديد عن عقارك: {prop.title}'
            body = f'{sender.username}: {preview}'
            link = '/property/id/{}/'.format(prop.id)
        else:
            kind = 'message'
            title = f'رسالة جديدة من {sender.username}'
            body = preview
            link = base_link
        notify_user(
            recipient, kind, title, body, link=link,
            metadata={
                'conversation_id': str(conversation.conversation_id),
                'sender_id': sender.id,
                'sender_name': sender.username,
                'message_id': str(message.message_id),
                'property_id': getattr(prop, 'id', None),
            },
            dedupe_key=f'msg:{message.message_id}:{recipient.id}',
        )


def _is_property_owner(user, prop):
    owner_user = getattr(getattr(prop, 'broker', None), 'user', None)
    pu = getattr(prop, 'user', None)
    return user.id in (getattr(owner_user, 'id', None), getattr(pu, 'id', None))


def notify_message_reaction(message, reactor, emoji='👍'):
    """Reaction added to someone else's message."""
    if message.sender_id == reactor.id:
        return
    mns = _get_message_settings(message.sender)
    if mns is not None and not mns.reaction_notifications:
        return
    link = f'/dashboard/messages/?conversation_id={message.conversation.conversation_id}'
    notify_user(
        message.sender, 'message',
        f'تفاعل {reactor.username} مع رسالتك',
        f'{emoji} على: {(message.content or "مرفق")[:60]}',
        link=link,
        metadata={'message_id': str(message.message_id), 'reactor_id': reactor.id},
        dedupe_key=f'react:{message.message_id}:{reactor.id}',
    )


def notify_message_reply(message, replier):
    """Reply to someone's message."""
    original = getattr(message, 'reply_to', None)
    if original is None or original.sender_id == replier.id:
        return
    mns = _get_message_settings(original.sender)
    if mns is not None and not mns.reply_notifications:
        return
    link = f'/dashboard/messages/?conversation_id={message.conversation.conversation_id}'
    notify_user(
        original.sender, 'message',
        f'{replier.username} رد على رسالتك',
        (message.content or 'مرفق')[:100],
        link=link,
        metadata={'message_id': str(message.message_id),
                  'reply_to_id': str(original.message_id)},
        dedupe_key=f'reply:{message.message_id}:{original.sender_id}',
    )


def _property_owner(property_obj):
    broker = getattr(property_obj, 'broker', None)
    if broker is not None and getattr(broker, 'user_id', None):
        return broker.user
    return getattr(property_obj, 'user', None)


def notify_property_status(property_obj, old_status, new_status, actor=None):
    """Property approved/rejected/published -> notify owner + matching saved searches."""
    from .models import Property
    owner = _property_owner(property_obj)
    if owner is None:
        return
    labels = {
        Property.STATUS_PUBLISHED: 'تمت الموافقة على إعلانك ونشره',
        'active': 'تمت الموافقة على إعلانك ونشره',
        'approved': 'تمت الموافقة على إعلانك',
        Property.STATUS_REJECTED: 'تم رفض إعلانك',
        'rejected': 'تم رفض إعلانك',
    }
    title = labels.get(new_status, 'تحديث حالة إعلانك')
    link = (f"/property/{property_obj.slug}/" if property_obj.slug
            else f"/property/id/{property_obj.id}/")
    notify_user(
        owner, 'property', f'{title}: {property_obj.title}',
        f'تغيّرت حالة العقار من "{old_status}" إلى "{new_status}"',
        link=link,
        metadata={'property_id': property_obj.id, 'old_status': old_status,
                  'new_status': new_status},
        dedupe_key=f'prop_status:{property_obj.id}:{new_status}',
    )
    if new_status in (Property.STATUS_PUBLISHED, 'active', 'approved'):
        exclude = {owner.id}
        if getattr(actor, 'id', None):
            exclude.add(actor.id)
        notify_saved_search_matches(property_obj, exclude_ids=exclude)


def _saved_search_matches_filter(search, prop):
    """Lenient matching of a SavedSearch.filters JSON against a Property."""
    filters = search.filters or {}

    def _check(key, value):
        if value in (None, '', [], {}):
            return True
        prop_value = getattr(prop, key, None)
        if prop_value is None:
            return False
        if isinstance(value, (list, tuple)):
            return str(prop_value) in [str(v) for v in value]
        return str(prop_value) == str(value)

    checks = [
        _check('governorate', filters.get('governorate')),
        _check('city', filters.get('city')),
        _check('district', filters.get('district')),
        _check('type', filters.get('type') or filters.get('property_type')),
        _check('category', filters.get('category')),
        _check('purpose', filters.get('purpose') or filters.get('transaction_type')),
    ]
    price = filters.get('min_price') or filters.get('price_min')
    if price not in (None, '', 0):
        try:
            if float(prop.price or 0) < float(price):
                checks.append(False)
        except (TypeError, ValueError):
            pass
    max_price = filters.get('max_price') or filters.get('price_max')
    if max_price not in (None, '', 0):
        try:
            if float(prop.price or 0) > float(max_price):
                checks.append(False)
        except (TypeError, ValueError):
            pass
    q = (filters.get('q') or filters.get('query') or '').strip()
    if q:
        haystack = ' '.join(filter(None, [
            prop.title or '', prop.description or '', prop.city or '',
            prop.district or '']))
        checks.append(q.lower() in haystack.lower())
    return all(checks)


def notify_saved_search_matches(property_obj, exclude_ids=frozenset()):
    """Notify owners of saved searches whose filters match a newly published property."""
    from .models import SavedSearch
    matches = SavedSearch.objects.select_related('user').filter(
        user__is_active=True).exclude(user_id__in=set(exclude_ids))
    for search in matches:
        try:
            if not _saved_search_matches_filter(search, property_obj):
                continue
        except Exception:
            continue
        link = (f"/property/{property_obj.slug}/" if property_obj.slug
                else f"/property/id/{property_obj.id}/")
        notify_user(
            search.user, 'saved_search',
            f'عقار جديد يطابق بحثك "{search.name}"',
            f'{property_obj.title} - {property_obj.city or property_obj.governorate or ""}'.strip(),
            link=link,
            metadata={'property_id': property_obj.id,
                      'saved_search_id': search.id},
            dedupe_key=f'search:{search.id}:prop:{property_obj.id}',
        )


def notify_auction(auction, notification_type, title, message, user=None,
                   amount=None, link=None):
    """Write an AuctionNotification for a user + unified in-app/push dispatch."""
    from .models import AuctionNotification
    if user is None:
        return
    link = link or f'/auction/{auction.id}/'
    try:
        AuctionNotification.objects.create(
            auction=auction, user=user, notification_type=notification_type,
            title=title, message=message, amount=amount)
    except Exception as e:
        logger.error("AuctionNotification create failed: %s", str(e)[:200])
    notify_user(
        user, 'auction', title, message, link=link,
        metadata={'auction_id': auction.id, 'type': notification_type},
        dedupe_key=f'auc:{auction.id}:{notification_type}:{user.id}:{amount}',
    )


def notify_auction_bid(auction, bid):
    """After a new bid: notify the previous highest bidder (outbid) + owner."""
    from .models import Bid
    try:
        prev = (Bid.objects.filter(auction=auction)
                .exclude(id=bid.id)
                .exclude(user_id=bid.user_id)
                .select_related('user')
                .order_by('-amount', '-created_at').first())
        if prev:
            notify_auction(
                auction, 'outbid', 'تم تجاوز مزايدتك',
                f'تمت تجاوز مزايدتك في مزاد "{auction.title}" بمبلغ {bid.amount}',
                user=prev.user, amount=bid.amount)
        owner = getattr(getattr(auction, 'broker', None), 'user', None)
        if owner is not None and owner.id != bid.user_id:
            notify_auction(
                auction, 'new_bid', 'مزايدة جديدة على مزادك',
                f'قام {bid.user.username} بالمزايدة بمبلغ {bid.amount} على "{auction.title}"',
                user=owner, amount=bid.amount)
    except Exception as e:
        logger.error("notify_auction_bid failed: %s", str(e)[:200])


def notify_security(user, title, message, link='/settings/security/'):
    """Important security notification (password changed, suspension...)."""
    notify_user(user, 'security', title, message, link=link,
                dedupe_key=f'sec:{user.id}:{title}')
