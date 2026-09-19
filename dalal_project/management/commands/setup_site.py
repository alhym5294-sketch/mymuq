"""
setup_site management command.
Initialises the site on first deploy:
  - Creates the admin superuser from environment variables (safe).
  - Creates default SiteSettings if they don't exist yet.

Environment variables (set as Railway secret variables):
    DJANGO_SUPERUSER_USERNAME  – default: admin
    DJANGO_SUPERUSER_EMAIL     – default: admin@example.com
    DJANGO_SUPERUSER_PASSWORD  – REQUIRED; skips user creation if not set
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Initialise site: create admin superuser and default SiteSettings.'

    def handle(self, *args, **options):
        self._create_admin_user()
        self._create_site_settings()

    # ------------------------------------------------------------------
    def _create_admin_user(self):
        User = get_user_model()

        username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
        email    = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
        password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')

        if not password:
            self.stdout.write(self.style.WARNING(
                '[setup_site] DJANGO_SUPERUSER_PASSWORD not set — skipping user creation. '
                'Set this variable in your Railway dashboard.'
            ))
            return

        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': email},
        )

        if created:
            user.set_password(password)
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.save()
            self.stdout.write(self.style.SUCCESS(
                f'[setup_site] Superuser "{username}" created.'
            ))
        else:
            # Always sync flags and password so env-var changes take effect on redeploy.
            user.set_password(password)
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.save(update_fields=['password', 'is_staff', 'is_superuser', 'is_active'])
            self.stdout.write(self.style.SUCCESS(
                f'[setup_site] Superuser "{username}" updated.'
            ))

    # ------------------------------------------------------------------
    def _create_site_settings(self):
        try:
            from properties.models import SiteSettings
            if not SiteSettings.objects.exists():
                SiteSettings.objects.create(
                    site_name='دلال',
                    tagline='منصة العقارات العراقية',
                )
                self.stdout.write(self.style.SUCCESS(
                    '[setup_site] Default SiteSettings created.'
                ))
            else:
                self.stdout.write(self.style.SUCCESS(
                    '[setup_site] SiteSettings already exists — skipping.'
                ))
        except Exception as exc:
            self.stdout.write(self.style.WARNING(
                f'[setup_site] Could not create SiteSettings: {exc}'
            ))
