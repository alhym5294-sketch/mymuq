# Manually created: align DB column with model after 0297 was applied
# before user_email was made nullable.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0297_globalgymcountry_gymcategory_globalgymcity_globalgym_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='gymreview',
            name='user_email',
            field=models.EmailField(blank=True, max_length=254, null=True, verbose_name='البريد الإلكتروني'),
        ),
    ]
