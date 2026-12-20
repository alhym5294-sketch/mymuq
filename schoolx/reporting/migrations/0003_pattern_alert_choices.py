# Generated manually — يوحّد الحالة النهائية لاختيارات
# PatternType/AlertType بما يطابق models.py الحالي (بما فيها
# FINANCE_ISSUE). كان يعتمد على 0002 فتعارض مع
# 0003_class_anomaly_behavior_alert — أُعيد ربطه لتسلسل خطي.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sx_reporting', '0002_pattern_subject_alert_dropout'),
    ]

    operations = [
        migrations.AlterField(
            model_name='patternanalysis',
            name='pattern_type',
            field=models.CharField(choices=[('attendance_pattern', 'نمط الحضور'), ('grade_trend', 'اتجاه الدرجات'), ('subject_performance', 'أداء المواد'), ('class_performance', 'أداء الصف'), ('grade_anomaly', 'شذوذ الدرجات')], max_length=30, verbose_name='نوع النمط'),
        ),
        migrations.AlterField(
            model_name='smartalert',
            name='alert_type',
            field=models.CharField(choices=[('low_performance', 'أداء منخفض'), ('attendance_issue', 'مشكلة حضور'), ('positive_trend', 'اتجاه إيجابي'), ('dropout_risk', 'خطر انسحاب'), ('behavior_issue', 'مشكلة سلوكية'), ('finance_issue', 'مشكلة مالية')], max_length=30, verbose_name='نوع التنبيه'),
        ),
    ]
