# Generated manually: add map coordinates to Activity for the interactive map

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('university_activities', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='activity',
            name='latitude',
            field=models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط العرض'),
        ),
        migrations.AddField(
            model_name='activity',
            name='longitude',
            field=models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط الطول'),
        ),
    ]
