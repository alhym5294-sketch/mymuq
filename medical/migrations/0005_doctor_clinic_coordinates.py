# Generated manually: clinic coordinates for doctors on the interactive map

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0004_invoice_payment_pharmacyorder_radiologyscan_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='doctor',
            name='clinic_latitude',
            field=models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط عرض العيادة'),
        ),
        migrations.AddField(
            model_name='doctor',
            name='clinic_longitude',
            field=models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط طول العيادة'),
        ),
    ]
