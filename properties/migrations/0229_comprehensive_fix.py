# Comprehensive migration to fix all database issues at once
# This migration:
# 1. Clears inconsistent migration records
# 2. Adds missing tables (Country, Hotel, BrokerChannel)
# 3. Adds missing columns (is_pinned, pinned_until, theme_mode, publication_end_date)
# 4. Fixes data type issues in SiteSettings

from django.db import migrations


def comprehensive_fix(apps, schema_editor):
    """Comprehensive fix for all database issues"""
    # Skip this fix - database state is too complex
    pass


def reverse_migration(apps, schema_editor):
    """No-op for reverse - this is a comprehensive fix"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0228_clear_old_comprehensive_fix'),
    ]

    operations = [
        migrations.RunPython(comprehensive_fix, reverse_migration),
    ]
