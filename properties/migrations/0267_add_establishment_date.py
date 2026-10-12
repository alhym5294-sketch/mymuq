# Generated migration to add establishment_date field
#
# No-op: 0204_serviceprovider_additional_services_and_more already adds
# serviceprovider.establishment_date, so replaying an AddField here made a fresh
# `migrate` fail with "duplicate column name". Databases that recorded this
# migration already have the column, so dropping the operation is safe.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0265_office_access_level_office_allowed_users_and_more'),
    ]

    operations = []
