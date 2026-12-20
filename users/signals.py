"""
Django signals for users app
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Subscription, Payment, Attendance, Notification
from .earnings_service import create_commission_for_payment
from .utils import send_notification_email, send_payment_receipt, format_money
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Payment)
def payment_created(sender, instance, created, **kwargs):
    """
    عند إنشاء دفعة جديدة
    """
    if created:
        # إرسال إيصال الدفع
        try:
            send_payment_receipt(instance)
            logger.info(f'Payment receipt sent for payment #{instance.id}')
        except Exception as e:
            logger.error(f'Failed to send payment receipt: {str(e)}')
        
        # إرسال إشعار
        Notification.objects.create(
            trainee=instance.trainee,
            title='تم استلام الدفعة',
            message=f'تم استلام دفعتك بنجاح بمبلغ {format_money(instance.amount)} د.ع',
            notification_type='payment_reminder'
        )

        # توليد عمولة المدرب - لا يجب أن يفشل تسجيل الدفعة بسبب العمولة
        try:
            earning = create_commission_for_payment(instance)
            if earning:
                logger.info(f'Commission {earning.amount} d.c recorded for payment #{instance.id}')
        except Exception as e:
            logger.error(f'Failed to create trainer commission for payment #{instance.id}: {str(e)}')


@receiver(post_save, sender=Attendance)
def attendance_marked(sender, instance, created, **kwargs):
    """
    عند تسجيل حضور
    """
    if created and instance.status == 'present':
        # إنشاء إشعار
        Notification.objects.create(
            trainee=instance.trainee,
            title='تم تسجيل حضورك',
            message=f'تم تسجيل حضورك بنجاح في {instance.date}',
            notification_type='attendance_marked'
        )


@receiver(pre_save, sender=Subscription)
def subscription_status_changed(sender, instance, **kwargs):
    """
    عند تغيير حالة الاشتراك
    """
    if instance.pk:
        try:
            old_instance = Subscription.objects.get(pk=instance.pk)
            
            # إذا تم تعطيل الاشتراك
            if old_instance.is_active and not instance.is_active:
                Notification.objects.create(
                    trainee=instance.trainee,
                    title='اشتراكك منتهي',
                    message=f'اشتراكك ({instance.get_plan_type_display()}) قد انتهى. يرجى التجديد.',
                    notification_type='subscription_expired'
                )
        except Subscription.DoesNotExist:
            pass


@receiver(post_save, sender=Subscription)
def new_subscription_created(sender, instance, created, **kwargs):
    """
    عند إنشاء اشتراك جديد
    """
    if created:
        # إرسال بريد ترحيبي
        try:
            subject = 'مرحباً بك في النادي!'
            message = f"""
            مرحباً {instance.trainee.full_name or instance.trainee.username}،
            
            تم إنشاء اشتراكك بنجاح:
            النوع: {instance.get_plan_type_display()}
            السعر: {format_money(instance.price)} د.ع
            تاريخ البداية: {instance.start_date}
            تاريخ الانتهاء: {instance.end_date}
            
            نتمنى لك تجربة رائعة!
            """
            
            send_notification_email(
                instance.trainee,
                subject,
                message
            )
        except Exception as e:
            logger.error(f'Failed to send welcome email: {str(e)}')
