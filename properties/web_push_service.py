"""
Web Push Notification Service
Handles sending web push notifications to subscribers using VAPID (pywebpush).

Unified payload structure (must match static/js/sw.js):
    {
        "title": str,
        "body": str,
        "icon": str|None,
        "badge": str|None,
        "link": str,              # internal URL opened on notification click
        "notification_id": int|None,
        "type": str,
        "data": dict,             # extra data
        "timestamp": iso str
    }
"""

import logging
import json
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime

from django.conf import settings

logger = logging.getLogger(__name__)

DEFAULT_ICON = '/static/images/favicon.svg'


def _is_push_enabled():
    return bool(getattr(settings, 'PUSH_NOTIFICATIONS_ENABLED', False))


def _safe_endpoint_label(endpoint: str) -> str:
    """Endpoint host only - never log subscription keys."""
    try:
        return endpoint.split('/', 3)[2]
    except Exception:
        return 'unknown'


class WebPushService:
    """Service for sending web push notifications"""

    def __init__(self):
        self.vapid_public_key = getattr(settings, 'VAPID_PUBLIC_KEY', None)
        self.vapid_private_key = getattr(settings, 'VAPID_PRIVATE_KEY', None)
        self.vapid_subject = getattr(settings, 'VAPID_SUBJECT', None)

    def _get_vapid_claims(self) -> Dict[str, str]:
        return {'sub': self.vapid_subject or 'mailto:admin@localhost'}

    @staticmethod
    def build_payload(title: str, body: str, icon: Optional[str] = None,
                      badge: Optional[str] = None, link: str = '',
                      notification_id: Optional[int] = None,
                      notification_type: str = '',
                      data: Optional[Dict[str, Any]] = None,
                      actions: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """Single payload structure shared with the Service Worker."""
        return {
            'title': title or 'إشعار جديد',
            'body': body or '',
            'icon': icon or DEFAULT_ICON,
            'badge': badge or DEFAULT_ICON,
            'link': link or '/',
            'notification_id': notification_id,
            'type': notification_type,
            'data': data or {},
            'actions': actions or [],
            'timestamp': datetime.now().isoformat(),
        }

    def send_push_notification(
        self,
        subscription_info: Dict[str, str],
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None,
        link: str = '',
        notification_id: Optional[int] = None,
        notification_type: str = '',
        ttl: int = 3600,
        subscription_obj=None,
    ) -> Dict[str, Any]:
        """Send a push notification to a single subscription dict.

        subscription_info: {'endpoint':..., 'keys': {'p256dh':..., 'auth':...}}
        subscription_obj: optional PushSubscription instance - deactivated
        automatically when the push service answers 404/410 (expired/unusable).
        """
        if not _is_push_enabled():
            return {'success': False, 'error': 'push_disabled',
                    'details': 'VAPID keys are not configured'}

        endpoint = subscription_info.get('endpoint') if subscription_info else None
        if not endpoint:
            return {'success': False, 'error': 'missing_endpoint'}

        keys = subscription_info.get('keys') or {}
        if not keys.get('p256dh') or not keys.get('auth'):
            return {'success': False, 'error': 'missing_keys'}

        payload = self.build_payload(
            title=title, body=body, icon=icon, badge=badge, link=link,
            notification_id=notification_id, notification_type=notification_type,
            data=data, actions=actions,
        )

        try:
            from pywebpush import webpush, WebPushException

            response = webpush(
                subscription_info=subscription_info,
                data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                vapid_private_key=self.vapid_private_key,
                vapid_claims=dict(self._get_vapid_claims()),
                ttl=ttl,
            )

            status_code = getattr(response, 'status_code', None)
            if status_code in (404, 410):
                self._deactivate_subscription(endpoint, subscription_obj)
                return {'success': False, 'error': 'subscription_expired',
                        'status_code': status_code}

            return {'success': True, 'status_code': status_code,
                    'endpoint_host': _safe_endpoint_label(endpoint)}

        except Exception as e:
            status_code = self._extract_status_code(e)
            if status_code in (404, 410):
                self._deactivate_subscription(endpoint, subscription_obj)
                return {'success': False, 'error': 'subscription_expired',
                        'status_code': status_code}
            logger.error(
                "Push send failed for %s: %s", _safe_endpoint_label(endpoint or ''), str(e)[:200])
            return {'success': False, 'error': 'send_failed',
                    'details': str(e)[:300], 'status_code': status_code}

    @staticmethod
    def _extract_status_code(exc) -> Optional[int]:
        response = getattr(exc, 'response', None)
        code = getattr(response, 'status_code', None) if response is not None else None
        if code is None:
            code = getattr(exc, 'status_code', None)
        if code is None:
            match = getattr(exc, 'match', None)
            if match:
                m = match('4(04|10)')
                if m:
                    code = int(m.group(0))
        return code

    @staticmethod
    def _deactivate_subscription(endpoint: str, subscription_obj=None):
        try:
            if subscription_obj is not None:
                subscription_obj.is_active = False
                subscription_obj.save(update_fields=['is_active', 'updated_at'])
            else:
                from .models import PushSubscription
                PushSubscription.objects.filter(endpoint=endpoint).update(is_active=False)
            logger.info("Deactivated expired push subscription (%s)", endpoint[:30])
        except Exception as e:
            logger.error("Could not deactivate push subscription: %s", str(e)[:200])

    def send_bulk_push_notification(
        self,
        subscriptions,
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None,
        link: str = '',
        notification_id: Optional[int] = None,
        notification_type: str = '',
        ttl: int = 3600,
    ) -> Dict[str, Any]:
        """Send to a list of PushSubscription model instances OR dicts."""
        results = {'total': 0, 'success': 0, 'failed': 0, 'expired': 0,
                   'errors': [], 'timestamp': datetime.now().isoformat()}

        for sub in subscriptions:
            if hasattr(sub, 'endpoint'):
                sub_obj = sub
                sub_info = {
                    'endpoint': sub.endpoint,
                    'keys': {'p256dh': sub.p256dh, 'auth': sub.auth},
                }
            else:
                sub_obj = None
                sub_info = sub
            results['total'] += 1
            result = self.send_push_notification(
                subscription_info=sub_info,
                title=title, body=body, icon=icon, badge=badge,
                data=data, actions=actions, link=link,
                notification_id=notification_id, notification_type=notification_type,
                ttl=ttl, subscription_obj=sub_obj,
            )
            if result.get('success'):
                results['success'] += 1
            else:
                results['failed'] += 1
                if result.get('error') == 'subscription_expired':
                    results['expired'] += 1
                results['errors'].append({
                    'endpoint_host': _safe_endpoint_label(
                        sub_info.get('endpoint', '') if isinstance(sub_info, dict) else ''),
                    'error': result.get('error'),
                })

        return results

    def send_notification_to_user(
        self,
        user_id: int,
        title: str,
        body: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, str]]] = None,
        link: str = '',
        notification_id: Optional[int] = None,
        notification_type: str = '',
    ) -> Dict[str, Any]:
        """Send push to all ACTIVE subscriptions of one user."""
        from .models import PushSubscription

        if not _is_push_enabled():
            return {'success': False, 'error': 'push_disabled', 'user_id': user_id}

        subscriptions = list(PushSubscription.objects.filter(
            user_id=user_id, is_active=True))

        if not subscriptions:
            return {'success': False, 'error': 'no_subscriptions', 'user_id': user_id}

        results = self.send_bulk_push_notification(
            subscriptions=subscriptions,
            title=title, body=body, icon=icon, badge=badge,
            data=data, actions=actions, link=link,
            notification_id=notification_id, notification_type=notification_type,
        )
        results['user_id'] = user_id
        results['success'] = results['success'] > 0
        return results

    def send_notification_to_user_async(self, user_id: int, title: str, body: str,
                                        **kwargs) -> None:
        """Fire-and-forget push send on a daemon thread (never blocks the request)."""
        if not _is_push_enabled():
            return

        def _worker():
            try:
                result = self.send_notification_to_user(user_id, title, body, **kwargs)
                if not result.get('success'):
                    logger.debug("Async push to user %s not delivered: %s",
                                 user_id, result.get('error'))
            except Exception as e:
                logger.error("Async push error for user %s: %s", user_id, str(e)[:200])

        threading.Thread(target=_worker, daemon=True).start()

    def send_property_notification(self, user_id: int, property_id: int,
                                   property_title: str,
                                   notification_type: str = 'new_property') -> Dict[str, Any]:
        titles = {
            'new_property': 'عقار جديد متاح',
            'price_drop': 'انخفاض سعر العقار',
            'property_update': 'تحديث العقار',
            'message': 'رسالة جديدة',
        }
        bodies = {
            'new_property': f'عقار جديد: {property_title}',
            'price_drop': f'انخفاض سعر: {property_title}',
            'property_update': f'تحديث: {property_title}',
            'message': f'رسالة بخصوص: {property_title}',
        }
        return self.send_notification_to_user(
            user_id=user_id,
            title=titles.get(notification_type, 'إشعار جديد'),
            body=bodies.get(notification_type, property_title),
            link=f'/property/id/{property_id}/',
            notification_type=notification_type,
            data={'property_id': property_id, 'property_title': property_title},
        )


# Singleton instance
web_push_service = WebPushService()
