from django.core.management.base import BaseCommand
from django.conf import settings
import os


class Command(BaseCommand):
    help = 'Setup automatic deletion of old publications (for cron)'

    def handle(self, *args, **options):
        # Generate cron job command
        cron_command = '0 0 * * * cd /path/to/project && python manage.py delete_old_publications'
        
        self.stdout.write('Add this to your crontab (crontab -e):')
        self.stdout.write('=' * 70)
        self.stdout.write(cron_command)
        self.stdout.write('=' * 70)
        self.stdout.write('')
        self.stdout.write('This will run daily at midnight and delete all publications')
        self.stdout.write('older than 30 days.')
        self.stdout.write('')
        self.stdout.write('To test the command now, run:')
        self.stdout.write('python manage.py delete_old_publications')
