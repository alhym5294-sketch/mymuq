import os
from django.db import migrations


def create_superuser(apps, schema_editor):
    """Create default superuser from environment variables if it doesn't exist.

    Required env vars (set these in Railway dashboard as secrets):
        DJANGO_SUPERUSER_USERNAME  – default: admin
        DJANGO_SUPERUSER_EMAIL     – default: admin@example.com
        DJANGO_SUPERUSER_PASSWORD  – default: (empty → skips creation)

    The entrypoint.sh also handles superuser creation/update at deploy time,
    so this migration is a safety-net for fresh databases only.
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()

    username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
    email    = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
    password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')

    if not password:
        # Skip creation when no password is configured — entrypoint.sh will handle it.
        return

    if not User.objects.filter(username=username).exists():
        User.objects.create_superuser(username=username, email=email, password=password)


def reverse_create_superuser(apps, schema_editor):
    """Reverse migration — do nothing to protect production data."""
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('properties', '0054_conversation_chatsettings_chatmessage_and_more'),
    ]

    operations = [
        migrations.RunPython(create_superuser, reverse_create_superuser),
    ]
