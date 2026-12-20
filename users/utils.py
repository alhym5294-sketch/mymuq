import logging
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from .models import Notification

logger = logging.getLogger(__name__)


def linked_trainee_ids(trainer):
    """Primary keys of the trainees currently linked to this trainer."""
    from coaches.models import TraineeLink
    return list(TraineeLink.objects.filter(trainer=trainer, is_active=True)
                .values_list('trainee_id', flat=True))


def format_money(value):
    """Money model fields can still hold the raw POST string until reloaded."""
    try:
        return f"{Decimal(str(value or 0)):,.0f}"
    except InvalidOperation:
        return "0"


def send_notification_email(user, subject, message):
    """إرسال بريد إشعار عام للمتدرب"""
    if not getattr(user, 'email', None):
        return False
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@iraqgym.local'),
        to=[user.email],
    )
    try:
        email.send(fail_silently=False)
        return True
    except Exception as e:
        logger.error(f'Failed to send notification email to {user.username}: {e}')
        return False


def send_payment_receipt(payment):
    """إرسال إيصال دفع بالبريد"""
    subscription = getattr(payment, 'subscription', None)
    subject = 'إيصال دفع - IRAQ GYM'
    message = f"""
    مرحباً {payment.trainee.full_name or payment.trainee.username}،

    تم استلام دفعتك بنجاح:
    المبلغ: {format_money(payment.amount)} د.ع
    تاريخ الدفع: {payment.payment_date.strftime('%Y-%m-%d %H:%M')}
    طريقة الدفع: {payment.get_payment_method_display()}
    """
    if subscription:
        message += f"""
    الاشتراك: {subscription.get_plan_type_display()}
    تاريخ البداية: {subscription.start_date}
    تاريخ الانتهاء: {subscription.end_date}
    """
    message += "\nشكراً لك!\n"
    return send_notification_email(payment.trainee, subject, message)


def create_notification(trainee, title, message, notification_type='system', dedupe_minutes=60):
    """إنشاء إشعار مع منع التكرار خلال نافذة زمنية"""
    if dedupe_minutes:
        window_start = timezone.now() - timezone.timedelta(minutes=dedupe_minutes)
        exists = Notification.objects.filter(
            trainee=trainee,
            title=title,
            notification_type=notification_type,
            created_at__gte=window_start,
        ).exists()
        if exists:
            return None
    notification = Notification.objects.create(
        trainee=trainee,
        title=title,
        message=message,
        notification_type=notification_type,
    )
    try:
        from .notify_channels import dispatch
        dispatch(trainee, title, message, notification_type)
    except Exception as e:
        logger.error(f'External notification dispatch failed (ignored): {e}')
    return notification
