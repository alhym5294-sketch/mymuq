# Generated manually — adds SUBJECT_PERFORMANCE pattern type and
# DROPOUT_RISK alert type used by the upgraded analytics services.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sx_reporting', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='patternanalysis',
            name='pattern_type',
            field=models.CharField(choices=[('attendance_pattern', 'نمط الحضور'), ('grade_trend', 'اتجاه الدرجات'), ('subject_performance', 'أداء المواد')], max_length=30, verbose_name='نوع النمط'),
        ),
        migrations.AlterField(
            model_name='smartalert',
            name='alert_type',
            field=models.CharField(choices=[('low_performance', 'أداء منخفض'), ('attendance_issue', 'مشكلة حضور'), ('positive_trend', 'اتجاه إيجابي'), ('dropout_risk', 'خطر انسحاب')], max_length=30, verbose_name='نوع التنبيه'),
        ),
    ]
