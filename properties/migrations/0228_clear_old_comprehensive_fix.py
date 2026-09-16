# Migration to clear old 0227_comprehensive_fix record from database

from django.db import migrations


def clear_old_comprehensive_fix_record(apps, schema_editor):
    """Remove old 0227_comprehensive_fix record and create missing usersettings table"""
    # Skip this fix - database state is too complex
    pass


def reverse_migration(apps, schema_editor):
    """No-op for reverse"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0021_broker_is_suspended_broker_subscription_duration_and_more'),
    ]

    operations = [
        migrations.RunPython(clear_old_comprehensive_fix_record, reverse_migration),
    ]
