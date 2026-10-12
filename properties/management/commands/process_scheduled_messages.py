from django.core.management.base import BaseCommand

from properties.scheduled_messaging import process_due_messaging


class Command(BaseCommand):
    help = 'Process due scheduled messages and reply reminders (idempotent, retry-safe)'

    def handle(self, *args, **options):
        processed = process_due_messaging()
        self.stdout.write(self.style.SUCCESS(f'Processed {processed} scheduled/reminder item(s)'))
