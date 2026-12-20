from .models import Notification


def unread_notifications(request):
    """عدّاد الإشعارات غير المقروءة"""
    user = getattr(request, 'user', None)
    if not (user and user.is_authenticated):
        return {}
    return {
        'unread_notifications_count': Notification.objects.filter(
            trainee=user, is_read=False
        ).count()
    }
