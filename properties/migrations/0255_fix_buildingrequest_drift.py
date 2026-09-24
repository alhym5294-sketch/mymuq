# Migration to fix BuildingRequest field state drift
#
# ROOT CAUSE:
# Migration 0035_alter_buildingrequest_options_and_more.py had its operations commented out
# This caused divergence between models.py, database, and migration state
#
# SOLUTION:
# This migration marks governorate and district as existing in Django's migration state
# using SeparateDatabaseAndState. This updates the state without trying to modify the database
# (since the fields already exist in the database).

from django.db import migrations, models


# IRAQ_GOVERNORATES from properties.constants
IRAQ_GOVERNORATES = [
    ('BAG', 'بغداد'),
    ('BAS', 'البصرة'),
    ('NIN', 'نينوى'),
    ('ERB', 'أربيل'),
    ('NAJ', 'النجف'),
    ('KAR', 'كربلاء'),
    ('BAB', 'بابل'),
    ('DHI', 'ذي قار'),
    ('DIA', 'ديالى'),
    ('KIR', 'كركوك'),
    ('ANB', 'الأنبار'),
    ('WAS', 'واسط'),
    ('MUT', 'ميسان'),
    ('MUTH', 'المثنى'),
    ('QAD', 'القادسية (الديوانية)'),
    ('SAL', 'صلاح الدين'),
    ('DUH', 'دهوك'),
    ('SUL', 'السليمانية'),
    ('HAL', 'حلبجة'),
]


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0251_add_chat_message_reaction'),
    ]

    operations = [
        # Mark governorate as existing in migration state without trying to add it
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='buildingrequest',
                    name='governorate',
                    field=models.CharField(blank=True, choices=IRAQ_GOVERNORATES, max_length=100, verbose_name='المحافظة'),
                    preserve_default=False,
                ),
            ],
            database_operations=[
                # No database operation - field already exists
            ],
        ),
        # Mark district as existing in migration state without trying to add it
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='buildingrequest',
                    name='district',
                    field=models.CharField(blank=True, max_length=100, verbose_name='القضاء'),
                    preserve_default=False,
                ),
            ],
            database_operations=[
                # No database operation - field already exists
            ],
        ),
        # Mark governorate index as existing (from migration 0035)
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddIndex(
                    model_name='buildingrequest',
                    index=models.Index(fields=['governorate'], name='properties__governo_7eebd0_idx'),
                ),
            ],
            database_operations=[
                # No database operation - index may already exist
            ],
        ),
    ]
