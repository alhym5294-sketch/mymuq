# Empty migration to restore migration state consistency
# TravelCompanyPost and TravelCompanyPostImage were created in migration 0206
# This migration was applied to the database but the file was missing
# This migration does nothing - it only marks the state as applied

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('properties', '0246_subscriptionrenewalrequest_priority'),
    ]

    operations = [
        # No operations - models already exist in database from migration 0206
    ]
