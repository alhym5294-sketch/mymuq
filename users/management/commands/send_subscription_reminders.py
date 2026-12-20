"""
Management command لإرسال تذكيرات الاشتراكات
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from users.models import Subscription
from users.utils import create_notification


class Command(BaseCommand):
    help = 'إرسال تذكيرات للاشتراكات القريبة من الانتهاء'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='عدد الأيام قبل انتهاء الاشتراك لإرسال التذكير'
        )

    def handle(self, *args, **options):
        days = options['days']
        today = timezone.now().date()
        target_date = today + timedelta(days=days)

        # البحث عن الاشتراكات القريبة من الانتهاء
        expiring_subscriptions = Subscription.objects.filter(
            end_date=target_date,
            is_active=True
        )

        count = 0
        for subscription in expiring_subscriptions:
            # إنشاء إشعار مع منع التكرار بنفس العنوان خلال 12 ساعة
            notification = create_notification(
                trainee=subscription.trainee,
                title=f'تذكير: اشتراك ({subscription.get_plan_type_display()}) على وشك الانتهاء',
                message=f'اشتراكك ({subscription.get_plan_type_display()}) سينتهي خلال {days} أيام. يرجى التجديد.',
                notification_type='subscription_expiring',
                dedupe_minutes=720
            )
            if notification is None:
                self.stdout.write(
                    self.style.WARNING(
                        f'تذكير مكرر تم تجاهله: {subscription.trainee.username}'
                    )
                )
                continue

            count += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f'تم إرسال تذكير إلى: {subscription.trainee.username}'
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'تم إرسال {count} تذكير بنجاح'
            )
        )
