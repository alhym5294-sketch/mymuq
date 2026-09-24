# Placeholder migration - PostgreSQL-specific operations skipped for SQLite compatibility
# This migration was designed for PostgreSQL and contains DO $$ blocks
# For SQLite development/testing, we skip these operations

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0248_auctionadvertisement_auctionlivestream_and_more'),
    ]

    operations = [
        # Skip PostgreSQL-specific SQL for SQLite compatibility
        migrations.RunSQL(
            sql="-- PostgreSQL-specific migration skipped for SQLite compatibility",
            reverse_sql="-- No reverse needed"
        ),
    ]
