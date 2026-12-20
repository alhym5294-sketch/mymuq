"""تفعيل/إيقاف وضع الصيانة من سطر الأوامر.

الاستخدام:
    python manage.py maintenance_mode status
    python manage.py maintenance_mode on [--message "نص الرسالة"]
    python manage.py maintenance_mode off
"""
from django.core.cache import cache
from django.core.management.base import BaseCommand

from properties.models import SiteSettings


class Command(BaseCommand):
    help = 'عرض أو تغيير وضع الصيانة (SiteSettings.maintenance_mode)'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['status', 'on', 'off'])
        parser.add_argument('--message', default='',
                            help='رسالة الصيانة عند التفعيل')

    def handle(self, *args, **options):
        action = options['action']
        settings_obj = SiteSettings.get_solo()

        if action == 'status':
            state = 'مفعّل' if settings_obj.maintenance_mode else 'معطّل'
            self.stdout.write(
                f'وضع الصيانة: {state} | '
                f'السماح للمشرفين: {settings_obj.allow_admins_during_maintenance} | '
                f'الرسالة: {settings_obj.maintenance_message or "(افتراضية)"}')
            return

        if action == 'on':
            settings_obj.maintenance_mode = True
            if options['message']:
                settings_obj.maintenance_message = options['message']
            settings_obj.save(update_fields=[
                'maintenance_mode', 'maintenance_message'])
            self.stdout.write(self.style.SUCCESS('تم تفعيل وضع الصيانة'))
        else:
            settings_obj.maintenance_mode = False
            settings_obj.save(update_fields=['maintenance_mode'])
            self.stdout.write(self.style.SUCCESS('تم إيقاف وضع الصيانة'))

        # أبطل كاش الـ middleware حتى يسري التغيير فوراً
        cache.delete('site_maintenance_state')
