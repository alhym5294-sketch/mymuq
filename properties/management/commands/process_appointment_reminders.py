from django.core.management.base import BaseCommand

from properties.appointment_reminders import process_all_appointment_reminders


class Command(BaseCommand):
    help = ('Send due appointment/broker-appointment/service-booking reminders '
            '(idempotent: atomic claim per row, retry on failure)')

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=50,
                            help='Max rows processed per model per run')

    def handle(self, *args, **options):
        counts = process_all_appointment_reminders(limit=options['limit'])
        self.stdout.write(self.style.SUCCESS(
            f"Reminders sent — appointments: {counts['appointments']}, "
            f"broker: {counts['broker_appointments']}, "
            f"service bookings: {counts['service_bookings']}"))
