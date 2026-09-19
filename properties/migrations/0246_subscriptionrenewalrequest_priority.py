# Manually created migration for the priority field on SubscriptionRenewalRequest.
# This is a purely additive change (new column with a default) and is safe for
# both existing and fresh databases on PostgreSQL/Railway and SQLite.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0245_fix_existing_short_share_code_null'),
    ]

    operations = [
        migrations.AddField(
            model_name='subscriptionrenewalrequest',
            name='priority',
            field=models.CharField(
                choices=[('normal', 'عادية'), ('medium', 'متوسطة'), ('high', 'عالية')],
                default='normal',
                help_text='أولوية مراجعة الطلب في لوحة الإدارة',
                max_length=20,
                verbose_name='الأولوية',
            ),
        ),
    ]