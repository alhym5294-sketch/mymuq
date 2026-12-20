"""مهام Celery للإشعارات المجدولة والآلية."""
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from django.contrib.auth import get_user_model
from django.template import Template, Context
from .models import (
    Notification, NotificationTemplate, NotificationRule,
    ScheduledNotification, NotificationDelivery
)
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task
def send_scheduled_notification(notification_id):
    """إرسال إشعار مجدول."""
    try:
        scheduled = ScheduledNotification.objects.select_related('template').get(
            id=notification_id,
            status=ScheduledNotification.Status.PENDING
        )

        # استبدال المتغيرات في القالب
        context = Context(scheduled.variables)
        title = Template(scheduled.template.title_template).render(context)
        body = Template(scheduled.template.body_template).render(context)

        # إنشاء الإشعارات للمستلمين
        for recipient_data in scheduled.recipients:
            try:
                user = User.objects.get(id=recipient_data['user_id'])
                notification = Notification.objects.create(
                    school=scheduled.school,
                    recipient=user,
                    title=title,
                    body=body,
                    category=Notification.Category.GENERAL,
                    created_by=scheduled.created_by
                )

                # إرسال عبر القنوات المحددة
                for channel in scheduled.template.channels:
                    send_notification_via_channel.delay(
                        notification.id,
                        channel,
                        recipient_data.get(channel, {})
                    )

            except User.DoesNotExist:
                logger.warning(f"User {recipient_data.get('user_id')} not found")

        # تحديث الحالة
        scheduled.status = ScheduledNotification.Status.SENT
        scheduled.sent_at = timezone.now()
        scheduled.save(update_fields=['status', 'sent_at'])

    except ScheduledNotification.DoesNotExist:
        logger.error(f"Scheduled notification {notification_id} not found")
    except Exception as e:
        logger.error(f"Error sending scheduled notification {notification_id}: {e}")
        try:
            scheduled = ScheduledNotification.objects.get(id=notification_id)
            scheduled.status = ScheduledNotification.Status.FAILED
            scheduled.error_message = str(e)
            scheduled.retry_count += 1
            scheduled.save(update_fields=['status', 'error_message', 'retry_count'])
        except ScheduledNotification.DoesNotExist:
            pass


@shared_task
def send_notification_via_channel(notification_id, channel, config):
    """إرسال إشعار عبر قناة محددة."""
    try:
        notification = Notification.objects.get(id=notification_id)

        # إنشاء سجل التوصيل
        delivery = NotificationDelivery.objects.create(
            school=notification.school,
            notification=notification,
            channel=channel,
            status=NotificationDelivery.Status.PENDING
        )

        # إرسال حسب القناة
        if channel == NotificationDelivery.Channel.EMAIL:
            success = send_via_email(notification, config)
        elif channel == NotificationDelivery.Channel.SMS:
            success = send_via_sms(notification, config)
        elif channel == NotificationDelivery.Channel.PUSH:
            success = send_via_push(notification, config)
        else:
            success = True  # Web notifications are handled by WebSocket

        # تحديث الحالة
        if success:
            delivery.status = NotificationDelivery.Status.SENT
            delivery.delivered_at = timezone.now()
        else:
            delivery.status = NotificationDelivery.Status.FAILED

        delivery.save(update_fields=['status', 'delivered_at', 'error_message'])

    except Notification.DoesNotExist:
        logger.error(f"Notification {notification_id} not found")
    except Exception as e:
        logger.error(f"Error sending notification via {channel}: {e}")


def send_via_email(notification, config):
    """إرسال إشعار عبر البريد الإلكتروني."""
    try:
        from django.core.mail import send_mail
        from django.conf import settings

        send_mail(
            subject=notification.title,
            message=notification.body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[notification.recipient.email],
            fail_silently=False
        )
        return True
    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False


def send_via_sms(notification, config):
    """إرسال إشعار عبر SMS باستخدام Twilio."""
    try:
        from twilio.rest import Client
        from django.conf import settings

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=f"{notification.title}\n{notification.body}",
            from_=settings.TWILIO_PHONE_NUMBER,
            to=config.get('phone_number', notification.recipient.phone)
        )
        return True
    except Exception as e:
        logger.error(f"SMS send failed: {e}")
        return False


def send_via_push(notification, config):
    """إرسال إشعار عبر Push Notification."""
    # TODO: تنفيذ تكامل مع Firebase Cloud Messaging أو خدمة مشابهة
    logger.info(f"Push notification for {notification.recipient}: {notification.title}")
    return True


@shared_task
def check_and_trigger_rules():
    """فحص وتفعيل قواعد الإشعارات الآلية."""
    rules = NotificationRule.objects.filter(is_active=True)

    for rule in rules:
        try:
            if rule.trigger_type == NotificationRule.TriggerType.ATTENDANCE_ABSENT:
                trigger_absent_attendance(rule)
            elif rule.trigger_type == NotificationRule.TriggerType.GRADE_LOW:
                trigger_low_grades(rule)
            elif rule.trigger_type == NotificationRule.TriggerType.PAYMENT_DUE:
                trigger_payment_due(rule)
            # ... المزيد من المشغلات
        except Exception as e:
            logger.error(f"Error triggering rule {rule.id}: {e}")


def trigger_absent_attendance(rule):
    """تفعيل قاعدة الغياب."""
    from schoolx.attendance.models import Attendance
    from datetime import timedelta

    # فحص الغياب في آخر 3 أيام
    threshold = timezone.now() - timedelta(days=3)
    absent_students = Attendance.objects.filter(
        date__gte=threshold,
        status='absent'
    ).select_related('student').distinct('student')

    for attendance in absent_students:
        # التحقق من الشروط
        if meets_conditions(rule, attendance):
            create_notification_from_rule(rule, attendance.student)


def trigger_low_grades(rule):
    """تفعيل قاعدة الدرجات المنخفضة."""
    from schoolx.assessments.models import Grade

    # فحص الدرجات أقل من الحد المحدد
    threshold = rule.conditions.get('grade_threshold', 60)
    low_grades = Grade.objects.filter(
        score__lt=threshold
    ).select_related('student')

    for grade in low_grades:
        if meets_conditions(rule, grade):
            create_notification_from_rule(rule, grade.student)


def trigger_payment_due(rule):
    """تفعيل قاعدة موعد الدفع."""
    from schoolx.finance.models import Payment
    from datetime import timedelta

    # فحص المدفوعات المستحقة في آخر 7 أيام
    threshold = timezone.now() + timedelta(days=7)
    due_payments = Payment.objects.filter(
        due_date__lte=threshold,
        status='pending'
    ).select_related('student')

    for payment in due_payments:
        if meets_conditions(rule, payment):
            create_notification_from_rule(rule, payment.student)


def meets_conditions(rule, obj):
    """التحقق من شروط القاعدة."""
    conditions = rule.conditions
    # منطق التحقق المخصص
    return True


def create_notification_from_rule(rule, student):
    """إنشاء إشعار من قاعدة."""
    context = {
        'student_name': student.full_name,
        'school_name': rule.school.name,
    }

    notification = Notification.objects.create(
        school=rule.school,
        recipient=student.user if hasattr(student, 'user') else student.guardian,
        title=rule.template.title_template.format(**context),
        body=rule.template.body_template.format(**context),
        category=Notification.Category.GENERAL,
        created_by=rule.created_by
    )

    # إرسال عبر القنوات
    for channel in rule.template.channels:
        send_notification_via_channel.delay(notification.id, channel, {})


@shared_task
def cleanup_old_notifications():
    """تنظيف الإشعارات القديمة المقروءة."""
    from datetime import timedelta

    cutoff = timezone.now() - timedelta(days=90)
    Notification.objects.filter(
        read_at__isnull=False,
        read_at__lt=cutoff
    ).delete()
