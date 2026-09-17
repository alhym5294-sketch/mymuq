# Generated migration for ContractExpirationReminder

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0239_add_contract_renewal_and_history'),
    ]

    operations = [
        migrations.CreateModel(
            name='ContractExpirationReminder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reminder_date', models.DateField(verbose_name='تاريخ التنبيه')),
                ('reminder_type', models.CharField(
                    choices=[
                        ('email', 'إيميل'),
                        ('sms', 'رسالة نصية'),
                        ('push', 'إشعار'),
                        ('system', 'تنبيه نظام')
                    ],
                    default='system',
                    max_length=20,
                    verbose_name='نوع التنبيه'
                )),
                ('status', models.CharField(
                    choices=[
                        ('pending', 'قيد الانتظار'),
                        ('sent', 'تم الإرسال'),
                        ('failed', 'فشل'),
                        ('dismissed', 'تم التجاهل')
                    ],
                    default='pending',
                    max_length=20,
                    verbose_name='الحالة'
                )),
                ('message', models.TextField(blank=True, verbose_name='الرسالة')),
                ('sent_at', models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإرسال')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('contract', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='expiration_reminders',
                    to='properties.realestatecontract',
                    verbose_name='العقد'
                )),
            ],
            options={
                'verbose_name': 'تنبيه انتهاء عقد',
                'verbose_name_plural': 'تنبيهات انتهاء العقود',
                'ordering': ['reminder_date'],
                'indexes': [
                    models.Index(fields=['contract'], name='idx_contract_expiration_contract'),
                    models.Index(fields=['reminder_date'], name='idx_contract_expiration_date'),
                    models.Index(fields=['status'], name='idx_contract_expiration_status'),
                ],
            },
        ),
    ]
