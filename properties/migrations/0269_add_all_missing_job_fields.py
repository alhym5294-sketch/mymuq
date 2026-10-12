# No-op: every field listed here (job.application_method, accept_recent_graduates,
# ... company_type, enable_gps) is already added by
# 0205_remove_job_email_address_remove_job_phone_number_and_more, so replaying the
# 32 AddField operations made a fresh `migrate` fail with "duplicate column name".
# Kept as a graph node so databases that already recorded it stay consistent.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0268_add_job_application_deadline'),
    ]

    operations = []
