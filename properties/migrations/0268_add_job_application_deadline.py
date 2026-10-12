# No-op: 0205_remove_job_email_address_remove_job_phone_number_and_more already
# adds job.application_deadline, so replaying the AddField here made a fresh
# `migrate` (and therefore `manage.py test`) fail with
# "duplicate column name: application_deadline".
# The migration is kept as a graph node so databases that already recorded it
# stay consistent.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0267_add_establishment_date'),
    ]

    operations = []
