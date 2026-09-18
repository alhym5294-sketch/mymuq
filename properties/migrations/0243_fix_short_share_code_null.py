# Generated manually to fix short_share_code duplicate key issue
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0242_add_subscription_publishing_limits'),
    ]

    operations = [
        migrations.AlterField(
            model_name='property',
            name='short_share_code',
            field=models.CharField(max_length=20, unique=True, null=True, blank=True, verbose_name='رمز المشاركة المختصر'),
        ),
    ]
