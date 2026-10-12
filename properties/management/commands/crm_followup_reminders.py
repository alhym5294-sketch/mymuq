"""
Send follow-up reminders for office CRM leads whose next_followup is due.

Run daily (or hourly) via Railway cron / scheduled job:
    python manage.py crm_followup_reminders

Idempotent per follow-up date: CRMContact.followup_reminded_at is stamped,
and setting a new next_followup resets it.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from properties.models import CRMContact
from properties.notification_system import notify_user


class Command(BaseCommand):
    help = 'يرسل تذكيرات المتابعة لجهات اتصال CRM المستحقة'

    def handle(self, *args, **options):
        now = timezone.now()
        due = (CRMContact.objects
               .filter(next_followup__isnull=False, next_followup__lte=now)
               .exclude(assigned_to__isnull=True)
               .filter(followup_reminded_at__isnull=True))

        count = 0
        for contact in due.select_related('assigned_to'):
            recipient = contact.assigned_to
            created = notify_user(
                recipient, 'system',
                f'حان موعد متابعة: {contact.name}',
                f'موعد المتابعة المحدد: {contact.next_followup:%Y-%m-%d %H:%M}',
                link=f'/dashboard/crm/contact/{contact.pk}/',
                metadata={'crm_contact_id': contact.pk,
                          'event': 'followup_due'},
                dedupe_key=f'crm_followup:{contact.pk}:{contact.next_followup:%Y%m%d%H%M}',
            )
            if created is not None:
                contact.followup_reminded_at = now
                contact.save(update_fields=['followup_reminded_at', 'updated_at'])
                count += 1

        # stdout may be a cp1252 console on Windows: keep this ASCII-safe.
        if options.get('verbosity', 1) > 0:
            self.stdout.write(self.style.SUCCESS(
                f'Sent {count} CRM follow-up reminder(s)'))
