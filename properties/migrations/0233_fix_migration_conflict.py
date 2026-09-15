# Migration to fix inconsistent migration history on Railway

from django.db import migrations


def fix_migration_conflict(apps, schema_editor):
    """Fix inconsistent migration history by removing conflicting records"""
    from django.db import connection
    
    if connection.vendor != 'postgresql':
        return
    
    with connection.cursor() as cursor:
        # Remove both conflicting migration records to allow clean reapplication
        cursor.execute("""
            DELETE FROM django_migrations 
            WHERE app = 'properties' AND name IN ('0228_clear_old_comprehensive_fix', '0229_comprehensive_fix');
        """)
        print("Cleared conflicting migration records (0228 and 0229)")


def reverse_migration(apps, schema_editor):
    """No-op for reverse"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0232_auto_20260915_0824'),
    ]

    operations = [
        migrations.RunPython(fix_migration_conflict, reverse_migration),
    ]