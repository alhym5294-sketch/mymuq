# Generated migration 2026-09-30 14:50

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0272_auto_20260930_1449'),
    ]

    operations = [
        migrations.AddField(
            model_name='brokerplansubscription',
            name='auctions_premium_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='auctions_regular_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='hotels_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='jobs_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='properties_premium_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='properties_regular_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='resorts_used',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='brokerplansubscription',
            name='services_used',
            field=models.IntegerField(default=0),
        ),
    ]
