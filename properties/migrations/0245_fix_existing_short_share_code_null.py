# Generated manually to fix existing empty string short_share_code values
from django.db import migrations


def fix_empty_short_share_codes(apps, schema_editor):
    """Set all empty string short_share_code values to NULL"""
    Property = apps.get_model('properties', 'Property')
    # Update all records with empty string to NULL
    Property.objects.filter(short_share_code='').update(short_share_code=None)


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0244_travel_company_description_blank'),
    ]

    operations = [
        migrations.RunPython(fix_empty_short_share_codes, migrations.RunPython.noop),
    ]
