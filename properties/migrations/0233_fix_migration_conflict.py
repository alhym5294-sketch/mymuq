# Migration to fix inconsistent migration history on Railway - DISABLED
# This migration is now disabled to prevent data loss during deployments

from django.db import migrations


def fix_migration_conflict(apps, schema_editor):
    """DISABLED: This migration was causing data loss by altering migration history"""
    # Skip this operation to prevent any database modifications
    pass


def reverse_migration(apps, schema_editor):
    """No-op for reverse"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0232_auto_20260915_0824'),
    ]

    operations = [
        # DISABLED: This operation was causing data loss
        # migrations.RunPython(fix_migration_conflict, reverse_migration),
    ]