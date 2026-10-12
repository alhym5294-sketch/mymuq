"""
Push Notifications API Views
API endpoints for subscribing/unsubscribing browser push devices and
sending push notifications.
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import Notification, PushSubscription
from .web_push_service import web_push_service, _is_push_enabled


def _parse_subscription_payload(data):
    """Accept both structures:
       1. subscription.toJSON() -> {'endpoint':..., 'keys': {'p256dh','auth'}}
       2. wrapped              -> {'subscription': {...same...}}
    Returns (endpoint, p256dh, auth) or raises ValueError.
    """
    sub = data.get('subscription') if isinstance(data.get('subscription'), dict) else data
    endpoint = (sub.get('endpoint') or '').strip()
    keys = sub.get('keys') or {}
    p256dh = (keys.get('p256dh') or sub.get('p256dh') or '').strip()
    auth = (keys.get('auth') or sub.get('auth') or '').strip()

    if not endpoint or not endpoint.startswith(('http://', 'https://')):
        raise ValueError('endpoint غير صالح')
    if len(endpoint) > 2000:
        raise ValueError('endpoint طويل جداً')
    if not p256dh or not auth:
        raise ValueError('مفاتيح الاشتراك (p256dh/auth) مفقودة')
    if len(p256dh) > 255 or len(auth) > 255:
        raise ValueError('مفاتيح الاشتراك غير صالحة')
    return endpoint, p256dh, auth


def _detect_device(request):
    ua = (request.META.get('HTTP_USER_AGENT') or '')[:500]
    browser, platform = '', ''
    ua_l = ua.lower()
    if 'edg' in ua_l:
        browser = 'Edge'
    elif 'chrome' in ua_l or 'chromium' in ua_l:
        browser = 'Chrome'
    elif 'firefox' in ua_l:
        browser = 'Firefox'
    elif 'safari' in ua_l:
        browser = 'Safari'
    if 'android' in ua_l:
        platform = 'Android'
    elif 'iphone' in ua_l or 'ipad' in ua_l:
        platform = 'iOS'
    elif 'windows' in ua_l:
        platform = 'Windows'
    elif 'mac os' in ua_l or 'macos' in ua_l:
        platform = 'macOS'
    elif 'linux' in ua_l:
        platform = 'Linux'
    return ua, browser, platform


def _mask_endpoint(endpoint):
    try:
        host = endpoint.split('/', 3)[2]
    except Exception:
        host = 'unknown'
    return f"{host}/…{endpoint[-12:] if len(endpoint) > 12 else ''}"


@api_view(['GET'])
@permission_classes([])
def vapid_public_key(request):
    """Return the VAPID PUBLIC key only (the private key is never exposed)."""
    from django.conf import settings as django_settings
    enabled = _is_push_enabled()
    return Response({
        'enabled': enabled,
        'publicKey': django_settings.VAPID_PUBLIC_KEY if enabled else None,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def push_subscribe(request):
    """Register / refresh a browser push subscription for the current user.

    Body: subscription.toJSON() flat, or {'subscription': {...}}.
    Stores endpoint + p256dh + auth + user + device info in PushSubscription.
    Deduplicates by (user, endpoint); refreshes keys and reactivates.
    """
    try:
        endpoint, p256dh, auth = _parse_subscription_payload(request.data or {})
    except (ValueError, AttributeError) as e:
        return Response({'success': False, 'error': str(e)},
                        status=status.HTTP_400_BAD_REQUEST)

    ua, browser, platform = _detect_device(request)

    sub = PushSubscription.objects.filter(user=request.user, endpoint=endpoint).first()
    if sub:
        sub.p256dh, sub.auth = p256dh, auth
        sub.is_active = True
        sub.user_agent, sub.browser, sub.platform = ua, browser, platform
        sub.save()
        created = False
    else:
        # Drop any stale duplicate rows for this endpoint (safety)
        sub = PushSubscription.objects.create(
            user=request.user, endpoint=endpoint, p256dh=p256dh, auth=auth,
            user_agent=ua, browser=browser, platform=platform, is_active=True)
        created = True

    # A user pressing the enable button has given push consent:
    try:
        from .models import UserSettings, MessageNotificationSettings
        us, _ = UserSettings.objects.get_or_create(user=request.user)
        if not us.app_notifications:
            us.app_notifications = True
            us.save(update_fields=['app_notifications'])
        mns, _ = MessageNotificationSettings.objects.get_or_create(user=request.user)
        if not mns.browser_notifications:
            mns.browser_notifications = True
            mns.save(update_fields=['browser_notifications'])
    except Exception:
        pass

    return Response({
        'success': True,
        'created': created,
        'subscriptionId': sub.id,
        'endpoint': _mask_endpoint(sub.endpoint),
        'browser': sub.browser,
        'platform': sub.platform,
    }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def push_unsubscribe(request):
    """Deactivate a subscription by endpoint or full subscription JSON."""
    data = request.data or {}
    try:
        endpoint = data.get('endpoint')
        if not endpoint and (data.get('subscription') or data.get('keys')):
            endpoint, _, _ = _parse_subscription_payload(data)
    except ValueError:
        endpoint = None

    if not endpoint:
        return Response({'success': False, 'error': 'endpoint مطلوب'},
                        status=status.HTTP_400_BAD_REQUEST)

    deleted = PushSubscription.objects.filter(
        user=request.user, endpoint=endpoint).update(is_active=False)
    if not deleted:
        return Response({'success': False, 'error': 'subscription_not_found'},
                        status=status.HTTP_404_NOT_FOUND)
    return Response({'success': True, 'deactivated': deleted})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_push_subscriptions(request):
    """List the current user's push devices (keys are never returned)."""
    subs = PushSubscription.objects.filter(user=request.user, is_active=True)
    return Response({
        'count': subs.count(),
        'pushEnabled': _is_push_enabled(),
        'subscriptions': [{
            'id': s.id,
            'endpoint': _mask_endpoint(s.endpoint),
            'browser': s.browser,
            'platform': s.platform,
            'createdAt': s.created_at.isoformat(),
            'updatedAt': s.updated_at.isoformat(),
        } for s in subs],
    })


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_push_subscription(request, subscription_id):
    """Deactivate one of the current user's devices."""
    sub = PushSubscription.objects.filter(
        user=request.user, id=subscription_id).first()
    if not sub:
        return Response({'success': False, 'error': 'not_found'},
                        status=status.HTTP_404_NOT_FOUND)
    sub.is_active = False
    sub.save(update_fields=['is_active', 'updated_at'])
    return Response({'success': True})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_push_notification(request):
    """Really send a test push to the current user's active devices.

    Returns success only if the push service accepted at least one send.
    """
    if not _is_push_enabled():
        return Response({
            'success': False,
            'error': 'push_disabled',
            'message': 'مفاتيح VAPID غير مضبوطة على الخادم',
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    if not PushSubscription.objects.filter(user=request.user, is_active=True).exists():
        return Response({
            'success': False,
            'error': 'no_subscriptions',
            'message': 'لا يوجد اشتراك جهاز مسجّل لهذا الحساب',
        }, status=status.HTTP_400_BAD_REQUEST)

    result = web_push_service.send_notification_to_user(
        user_id=request.user.id,
        title='تجربة إشعارات دلال',
        body='إذا وصلتك هذه الرسالة فالإشعارات تعمل بشكل صحيح',
        link='/notifications/',
        notification_type='system',
    )
    return Response(result,
                    status=status.HTTP_200_OK if result.get('success')
                    else status.HTTP_502_BAD_GATEWAY)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_push_notification(request):
    """Send a push notification to the current user's devices."""
    data = request.data or {}
    title = data.get('title')
    body = data.get('body')
    if not title or not body:
        return Response({'error': 'Title and body are required'},
                        status=status.HTTP_400_BAD_REQUEST)

    result = web_push_service.send_notification_to_user(
        user_id=request.user.id,
        title=title,
        body=body,
        icon=data.get('icon'),
        link=data.get('link', '/'),
        data=data.get('data', {}),
    )
    return Response(result, status=status.HTTP_200_OK if result.get('success')
                    else status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_push_notification_to_user(request, user_id):
    """Send a push notification to a specific user (Admin only)."""
    data = request.data or {}
    title = data.get('title')
    body = data.get('body')
    if not title or not body:
        return Response({'error': 'Title and body are required'},
                        status=status.HTTP_400_BAD_REQUEST)

    result = web_push_service.send_notification_to_user(
        user_id=user_id,
        title=title,
        body=body,
        icon=data.get('icon'),
        link=data.get('link', '/'),
        data=data.get('data', {}),
    )
    return Response(result, status=status.HTTP_200_OK if result.get('success')
                    else status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_push_notification_bulk(request):
    """Send a push notification to multiple users (Admin only).

    Honors each user's notification preference (UserSettings.app_notifications)
    and records per-user results. Sends asynchronously to not block the request.
    """
    data = request.data or {}
    user_ids = data.get('user_ids', [])
    title = data.get('title')
    body = data.get('body')
    if not title or not body:
        return Response({'error': 'Title and body are required'},
                        status=status.HTTP_400_BAD_REQUEST)
    if not user_ids:
        return Response({'error': 'user_ids is required'},
                        status=status.HTTP_400_BAD_REQUEST)

    from .notification_system import admin_bulk_push
    result = admin_bulk_push(
        user_ids=user_ids, title=title, body=body,
        link=data.get('link', '/notifications/'),
        data=data.get('data', {}),
        async_send=True,
    )
    return Response(result, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_property_notification(request):
    """Send a property-related push notification to the current user."""
    data = request.data or {}
    property_id = data.get('property_id')
    property_title = data.get('property_title')
    notification_type = data.get('notification_type', 'new_property')
    if not property_id or not property_title:
        return Response({'error': 'property_id and property_title are required'},
                        status=status.HTTP_400_BAD_REQUEST)

    result = web_push_service.send_property_notification(
        user_id=request.user.id,
        property_id=property_id,
        property_title=property_title,
        notification_type=notification_type,
    )
    return Response(result, status=status.HTTP_200_OK if result.get('success')
                    else status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def send_notification_from_model(request, notification_id):
    """Send web push for an existing Notification to its recipients."""
    try:
        notification = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found'},
                        status=status.HTTP_404_NOT_FOUND)

    result = notification.send_push_notification()
    return Response(result, status=status.HTTP_200_OK)
