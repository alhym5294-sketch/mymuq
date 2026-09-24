# Migration to fix Message migration tracking fields drift
#
# ROOT CAUSE:
# The Message model has is_migrated, migrated_at, and migrated_to_chat_message_id fields
# that were added to the database but not properly tracked in migration state.
#
# SOLUTION:
# This migration marks these fields as existing in Django's migration state
# using SeparateDatabaseAndState. This updates the state without trying to modify the database
# (since the fields already exist).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0255_fix_buildingrequest_drift'),
    ]

    operations = [
        # Mark is_migrated as existing in migration state without trying to add it
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='message',
                    name='is_migrated',
                    field=models.BooleanField(default=False, verbose_name='تم الترحيل'),
                ),
            ],
            database_operations=[
                # No database operation - field already exists
            ],
        ),
        # Mark migrated_at as existing in migration state without trying to add it
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='message',
                    name='migrated_at',
                    field=models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الترحيل'),
                ),
            ],
            database_operations=[
                # No database operation - field already exists
            ],
        ),
        # Mark migrated_to_chat_message_id as existing in migration state without trying to add it
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='message',
                    name='migrated_to_chat_message_id',
                    field=models.UUIDField(null=True, blank=True, verbose_name='معرف الرسالة المترحلة'),
                ),
            ],
            database_operations=[
                # No database operation - field already exists
            ],
        ),
    ]
