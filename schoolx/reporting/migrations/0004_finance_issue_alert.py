# Generated manually — adds FINANCE_ISSUE alert type used by
# generate_finance_alerts, and aligns the grade_anomaly label.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sx_reporting', '0004_alert_finance_issue'),
    ]

    operations = [
        migrations.AlterField(
            model_name='patternanalysis',
            name='pattern_type',
            field=models.CharField(choices=[('attendance_pattern', 'نمط الحضور'), ('grade_trend', 'اتجاه الدرجات'), ('subject_performance', 'أداء المواد'), ('class_performance', 'أداء الصف'), ('grade_anomaly', 'درجة شاذة')], max_length=30, verbose_name='نوع النمط'),
        ),
        migrations.AlterField(
            model_name='smartalert',
            name='alert_type',
            field=models.CharField(choices=[('low_performance', 'أداء منخفض'), ('attendance_issue', 'مشكلة حضور'), ('positive_trend', 'اتجاه إيجابي'), ('dropout_risk', 'خطر انسحاب'), ('behavior_issue', 'مشكلة سلوكية'), ('finance_issue', 'مشكلة مالية')], max_length=30, verbose_name='نوع التنبيه'),
        ),
    ]
