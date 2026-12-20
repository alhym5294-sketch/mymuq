from .models import MedicalNotification


def medical_notifications(request):
    """عدد الإشعارات الطبية غير المقروءة — لشريط التنقل"""
    if not request.user.is_authenticated:
        return {'medical_unread_count': 0}
    try:
        return {'medical_unread_count': MedicalNotification.objects.filter(
            user=request.user, is_read=False).count()}
    except Exception:
        return {'medical_unread_count': 0}
