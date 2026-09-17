# Generated migration for related_name conflicts

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0240_add_contract_expiration_reminders'),
    ]

    operations = [
        migrations.AlterField(
            model_name='contractrenewal',
            name='approved_by',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='approved_contract_renewals',
                to='auth.user',
                verbose_name='وافق عليه'
            ),
        ),
        migrations.AlterField(
            model_name='subscriptionrenewalrequest',
            name='approved_by',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='approved_subscription_renewals',
                to='auth.user',
                verbose_name='تمت الموافقة بواسطة'
            ),
        ),
    ]
