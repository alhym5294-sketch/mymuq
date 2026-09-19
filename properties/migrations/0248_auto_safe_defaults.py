# Generated manually for safe migration with defaults
# Generated on 2026-09-19

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0247_travelcompanypost_travelcompanypostimage'),
    ]

    operations = [
        # Add default='' to fields that changed from nullable to non-nullable
        migrations.AlterField(
            model_name='property',
            name='description',
            field=models.TextField(default='', verbose_name='وصف العقار', blank=True),
        ),
        migrations.AlterField(
            model_name='property',
            name='title',
            field=models.CharField(max_length=200, default='عقار', verbose_name='العنوان'),
        ),
        migrations.AlterField(
            model_name='property',
            name='price',
            field=models.BigIntegerField(default=0, verbose_name='السعر'),
        ),
        migrations.AlterField(
            model_name='serviceadvertisement',
            name='description',
            field=models.TextField(default='', verbose_name='وصف الإعلان', blank=True),
        ),
        migrations.AlterField(
            model_name='serviceadvertisement',
            name='title',
            field=models.CharField(max_length=200, default='إعلان', verbose_name='عنوان الإعلان'),
        ),
        migrations.AlterField(
            model_name='job',
            name='description',
            field=models.TextField(default='', verbose_name='وصف الوظيفة', blank=True),
        ),
    ]
