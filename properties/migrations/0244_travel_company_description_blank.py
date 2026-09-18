# Generated manually to fix TravelCompany description field
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0243_fix_short_share_code_null'),
    ]

    operations = [
        migrations.AlterField(
            model_name='travelcompany',
            name='description',
            field=models.TextField(blank=True, verbose_name='وصف الشركة'),
        ),
    ]
