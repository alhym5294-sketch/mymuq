from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Automatically freeze properties - DISABLED (subscription system removed)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('⚠️ Subscription system has been removed'))
        self.stdout.write('Properties no longer freeze based on subscriptions')
        self.stdout.write('Posting is now open and unlimited within each office')
        self.stdout.write(self.style.SUCCESS('✅ No action needed'))
