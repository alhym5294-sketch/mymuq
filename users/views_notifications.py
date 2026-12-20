"""
Views لنظام الإشعارات الحقيقية
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Notification
from django.db.models import Q


@login_required
def notification_list(request):
    """قائمة الإشعارات"""
    notifications = Notification.objects.filter(
        trainee=request.user
    ).order_by('-created_at')[:20]

    context = {
        'notifications': notifications,
        'unread_count': Notification.objects.filter(
            trainee=request.user,
            is_read=False
        ).count()
    }
    return render(request, 'users/notifications.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """تعليم إشعار كمقروء"""
    try:
        notification = Notification.objects.get(
            id=notification_id,
            trainee=request.user
        )
        notification.is_read = True
        notification.save()
        return JsonResponse({'success': True})
    except Notification.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'الإشعار غير موجود'})


@login_required
def mark_all_read(request):
    """تعليم جميع الإشعارات كمقروءة"""
    Notification.objects.filter(
        trainee=request.user,
        is_read=False
    ).update(is_read=True)
    return JsonResponse({'success': True})


@login_required
def notification_count(request):
    """عدد الإشعارات غير المقروءة"""
    count = Notification.objects.filter(
        trainee=request.user,
        is_read=False
    ).count()
    return JsonResponse({'count': count})


def send_notification(user, title, message, notification_type='system'):
    """
    إرسال إشعار للمستخدم
    """
    notification = Notification.objects.create(
        trainee=user,
        title=title,
        message=message,
        notification_type=notification_type
    )

    # إرسال عبر WebSocket
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'user_{user.id}',
        {
            'type': 'notification_message',
            'notification': {
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'notification_type': notification.notification_type,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat()
            }
        }
    )

    return notification
