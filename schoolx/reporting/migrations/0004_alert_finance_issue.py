# Generated manually — يضيف FINANCE_ISSUE المستخدم في generate_finance_alerts.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sx_reporting', '0003_pattern_alert_choices'),
    ]

    operations = [
        migrations.AlterField(
            model_name='smartalert',
            name='alert_type',
            field=models.CharField(choices=[('low_performance', 'أداء منخفض'), ('attendance_issue', 'مشكلة حضور'), ('positive_trend', 'اتجاه إيجابي'), ('dropout_risk', 'خطر انسحاب'), ('behavior_issue', 'مشكلة سلوكية'), ('finance_issue', 'مشكلة مالية')], max_length=30, verbose_name='نوع التنبيه'),
        ),
    ]
