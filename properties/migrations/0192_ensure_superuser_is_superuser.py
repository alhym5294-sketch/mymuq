"""Ensure the configured superuser exists and has full permissions.

Reads credentials from environment variables so no sensitive data is
hard-coded in the migration file or version-controlled source.

Required env vars (set as Railway secret variables):
    DJANGO_SUPERUSER_USERNAME  – default: admin
    DJANGO_SUPERUSER_EMAIL     – default: admin@example.com
    DJANGO_SUPERUSER_PASSWORD  – default: (empty → skips creation)
"""

import os
from django.db import migrations


def ensure_superuser(apps, schema_editor):
    from django.contrib.auth import get_user_model
    User = get_user_model()

    username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
    email    = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
    password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')

    if not password:
        # entrypoint.sh handles superuser setup at runtime; nothing to do here.
        return

    user, created = User.objects.get_or_create(username=username, defaults={'email': email})
    if not user.is_superuser or not user.is_staff or not user.is_active:
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True
        user.save(update_fields=['is_superuser', 'is_staff', 'is_active'])


def reverse_ensure_superuser(apps, schema_editor):
    """Reverse — do nothing for safety."""
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('properties', '0191_merge_migration_conflict'),
    ]

    operations = [
        migrations.RunPython(ensure_superuser, reverse_ensure_superuser),
    ]