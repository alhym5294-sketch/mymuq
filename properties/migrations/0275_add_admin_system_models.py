# Generated manually - Add new admin system models

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0274_remove_all_subscriptions'),
    ]

    operations = [
        # Create AdminTask model
        migrations.CreateModel(
            name='AdminTask',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('task_type', models.CharField(choices=[('user_management', 'إدارة المستخدمين'), ('content_moderation', 'مراجعة المحتوى'), ('system_maintenance', 'صيانة النظام'), ('security_check', 'فحص الأمان'), ('data_export', 'تصدير البيانات'), ('report_generation', 'إنشاء التقارير'), ('custom', 'مخصص')], max_length=50, verbose_name='نوع المهمة')),
                ('title', models.CharField(max_length=200, verbose_name='عنوان المهمة')),
                ('description', models.TextField(blank=True, verbose_name='وصف المهمة')),
                ('priority', models.CharField(choices=[('low', 'منخفض'), ('medium', 'متوسط'), ('high', 'عالي'), ('urgent', 'طارئ')], default='medium', max_length=20, verbose_name='الأولوية')),
                ('status', models.CharField(choices=[('pending', 'قيد الانتظار'), ('in_progress', 'قيد التنفيذ'), ('completed', 'مكتمل'), ('failed', 'فشل'), ('cancelled', 'ملغي')], default='pending', max_length=20, verbose_name='الحالة')),
                ('result', models.TextField(blank=True, verbose_name='النتيجة')),
                ('error_message', models.TextField(blank=True, verbose_name='رسالة الخطأ')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')),
                ('due_date', models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الاستحقاق')),
                ('completed_at', models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الإنجاز')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('assigned_to', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='admin_assigned_tasks', to='auth.user', verbose_name='معين إلى')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='admin_created_tasks', to='auth.user', verbose_name='تم الإنشاء بواسطة')),
            ],
            options={
                'verbose_name': 'مهمة سوبر أدمن',
                'verbose_name_plural': 'مهام سوبر أدمن',
                'ordering': ['-created_at'],
            },
        ),
        # Create ContentModeration model
        migrations.CreateModel(
            name='ContentModeration',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('content_type', models.CharField(choices=[('property', 'عقار'), ('comment', 'تعليق'), ('message', 'رسالة'), ('review', 'تقييم'), ('ad', 'إعلان'), ('profile', 'ملف شخصي')], max_length=20, verbose_name='نوع المحتوى')),
                ('content_id', models.IntegerField(verbose_name='معرف المحتوى')),
                ('content_title', models.CharField(blank=True, max_length=500, verbose_name='عنوان المحتوى')),
                ('status', models.CharField(choices=[('pending', 'قيد المراجعة'), ('approved', 'موافق عليه'), ('rejected', 'مرفوض'), ('flagged', 'محجوز'), ('auto_approved', 'موافق تلقائياً')], default='pending', max_length=20, verbose_name='حالة المراجعة')),
                ('moderation_notes', models.TextField(blank=True, verbose_name='ملاحظات المراجعة')),
                ('moderation_score', models.IntegerField(default=50, verbose_name='درجة المراجعة')),
                ('is_flagged', models.BooleanField(default=False, verbose_name='محجوز')),
                ('flag_reason', models.TextField(blank=True, verbose_name='سبب الحجز')),
                ('flag_count', models.IntegerField(default=0, verbose_name='عدد الحجوزات')),
                ('ai_detected', models.BooleanField(default=False, verbose_name='تم اكتشافه بواسطة AI')),
                ('ai_confidence', models.FloatField(blank=True, null=True, verbose_name='ثقة AI')),
                ('ai_categories', models.JSONField(blank=True, default=list, verbose_name='فئات AI')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('moderated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='moderated_content', to='auth.user', verbose_name='تمت المراجعة بواسطة')),
                ('moderated_at', models.DateTimeField(blank=True, null=True, verbose_name='تاريخ المراجعة')),
            ],
            options={
                'verbose_name': 'مراجعة المحتوى',
                'verbose_name_plural': 'مراجعات المحتوى',
                'ordering': ['-created_at'],
            },
        ),
        # Create PerformanceReport model
        migrations.CreateModel(
            name='PerformanceReport',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('report_type', models.CharField(choices=[('daily', 'يومي'), ('weekly', 'أسبوعي'), ('monthly', 'شهري'), ('custom', 'مخصص')], max_length=20, verbose_name='نوع التقرير')),
                ('start_date', models.DateTimeField(verbose_name='تاريخ البداية')),
                ('end_date', models.DateTimeField(verbose_name='تاريخ النهاية')),
                ('metrics', models.JSONField(default=dict, verbose_name='المقاييس')),
                ('status', models.CharField(choices=[('pending', 'قيد الانتظار'), ('completed', 'مكتمل'), ('failed', 'فشل')], default='pending', max_length=20, verbose_name='الحالة')),
                ('generated_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='generated_reports', to='auth.user', verbose_name='تم الإنشاء بواسطة')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
            ],
            options={
                'verbose_name': 'تقرير الأداء',
                'verbose_name_plural': 'تقارير الأداء',
                'ordering': ['-created_at'],
            },
        ),
        # Create SystemAlert model
        migrations.CreateModel(
            name='SystemAlert',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('alert_type', models.CharField(choices=[('error', 'خطأ'), ('warning', 'تحذير'), ('info', 'معلومة'), ('success', 'نجاح')], max_length=20, verbose_name='نوع التنبيه')),
                ('category', models.CharField(choices=[('system', 'نظام'), ('security', 'أمان'), ('performance', 'أداء'), ('database', 'قاعدة بيانات'), ('api', 'API')], max_length=20, verbose_name='الفئة')),
                ('title', models.CharField(max_length=200, verbose_name='العنوان')),
                ('message', models.TextField(verbose_name='الرسالة')),
                ('priority', models.CharField(choices=[('low', 'منخفض'), ('normal', 'عادية'), ('high', 'عالية'), ('urgent', 'عاجلة')], default='normal', max_length=20, verbose_name='الأولوية')),
                ('status', models.CharField(choices=[('active', 'نشط'), ('resolved', 'تم الحل'), ('dismissed', 'تجاهل')], default='active', max_length=20, verbose_name='الحالة')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')),
                ('resolved_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='resolved_alerts', to='auth.user', verbose_name='تم الحل بواسطة')),
                ('resolved_at', models.DateTimeField(blank=True, null=True, verbose_name='تاريخ الحل')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
            ],
            options={
                'verbose_name': 'تنبيه نظام',
                'verbose_name_plural': 'تنبيهات النظام',
                'ordering': ['-created_at'],
            },
        ),
        # Create SystemConfiguration model
        migrations.CreateModel(
            name='SystemConfiguration',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('config_type', models.CharField(choices=[('general', 'عام'), ('notification', 'إشعارات'), ('security', 'أمان'), ('performance', 'أداء'), ('api', 'API')], max_length=20, verbose_name='نوع الإعداد')),
                ('config_key', models.CharField(max_length=100, unique=True, verbose_name='مفتاح الإعداد')),
                ('config_value', models.TextField(verbose_name='قيمة الإعداد')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_configs', to='auth.user', verbose_name='تم التحديث بواسطة')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
            ],
            options={
                'verbose_name': 'إعداد نظام',
                'verbose_name_plural': 'إعدادات النظام',
                'ordering': ['config_type', 'config_key'],
            },
        ),
        # Create SystemMetric model
        migrations.CreateModel(
            name='SystemMetric',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('metric_type', models.CharField(choices=[('cpu', 'CPU'), ('memory', 'الذاكرة'), ('disk', 'القرص'), ('database', 'قاعدة البيانات'), ('api', 'API'), ('user_activity', 'نشاط المستخدمين')], max_length=20, verbose_name='نوع المقياس')),
                ('metric_name', models.CharField(max_length=100, verbose_name='اسم المقياس')),
                ('metric_value', models.FloatField(verbose_name='قيمة المقياس')),
                ('unit', models.CharField(blank=True, max_length=20, verbose_name='الوحدة')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')),
                ('timestamp', models.DateTimeField(auto_now_add=True, verbose_name='الطابع الزمني')),
            ],
            options={
                'verbose_name': 'مقياس نظام',
                'verbose_name_plural': 'مقاييس النظام',
                'ordering': ['-timestamp'],
            },
        ),
        # Create UserActivityLog model
        migrations.CreateModel(
            name='UserActivityLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('activity_type', models.CharField(choices=[('login', 'تسجيل دخول'), ('logout', 'تسجيل خروج'), ('property_view', 'عرض عقار'), ('property_create', 'إنشاء عقار'), ('property_edit', 'تعديل عقار'), ('auction_view', 'عرض مزاد'), ('auction_create', 'إنشاء مزاد'), ('job_view', 'عرض وظيفة'), ('job_create', 'إنشاء وظيفة'), ('search', 'بحث'), ('message', 'رسالة')], max_length=50, verbose_name='نوع النشاط')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True, verbose_name='عنوان IP')),
                ('user_agent', models.TextField(blank=True, verbose_name='User Agent')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='بيانات إضافية')),
                ('timestamp', models.DateTimeField(auto_now_add=True, verbose_name='الطابع الزمني')),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activity_logs', to='auth.user', verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'سجل نشاط مستخدم',
                'verbose_name_plural': 'سجلات نشاط المستخدمين',
                'ordering': ['-timestamp'],
            },
        ),
        # Add indexes for new models
        migrations.AddIndex(
            model_name='admintask',
            index=models.Index(fields=['task_type', '-created_at'], name='properties__task_ty_522eee_idx'),
        ),
        migrations.AddIndex(
            model_name='admintask',
            index=models.Index(fields=['status', '-created_at'], name='properties__status_e84671_idx'),
        ),
        migrations.AddIndex(
            model_name='admintask',
            index=models.Index(fields=['priority', '-created_at'], name='properties__priorit_69feef_idx'),
        ),
        migrations.AddIndex(
            model_name='admintask',
            index=models.Index(fields=['assigned_to', '-created_at'], name='properties__assigne_ba203e_idx'),
        ),
        migrations.AddIndex(
            model_name='contentmoderation',
            index=models.Index(fields=['content_type', 'content_id'], name='properties__content_ab90eb_idx'),
        ),
        migrations.AddIndex(
            model_name='contentmoderation',
            index=models.Index(fields=['status', '-created_at'], name='properties__status_212b4d_idx'),
        ),
        migrations.AddIndex(
            model_name='contentmoderation',
            index=models.Index(fields=['is_flagged', '-created_at'], name='properties__is_flag_00b079_idx'),
        ),
        migrations.AddIndex(
            model_name='performancereport',
            index=models.Index(fields=['report_type', '-created_at'], name='properties__report__d316f0_idx'),
        ),
        migrations.AddIndex(
            model_name='performancereport',
            index=models.Index(fields=['status', '-created_at'], name='properties__status_4ea258_idx'),
        ),
        migrations.AddIndex(
            model_name='performancereport',
            index=models.Index(fields=['start_date', 'end_date'], name='properties__start_d_fa4e3d_idx'),
        ),
        migrations.AddIndex(
            model_name='systemalert',
            index=models.Index(fields=['alert_type', '-created_at'], name='properties__alert_t_cfd2ed_idx'),
        ),
        migrations.AddIndex(
            model_name='systemalert',
            index=models.Index(fields=['category', '-created_at'], name='properties__categor_760789_idx'),
        ),
        migrations.AddIndex(
            model_name='systemalert',
            index=models.Index(fields=['status', '-created_at'], name='properties__status_cd58c3_idx'),
        ),
        migrations.AddIndex(
            model_name='systemalert',
            index=models.Index(fields=['priority', '-created_at'], name='properties__priorit_eb8153_idx'),
        ),
        migrations.AddIndex(
            model_name='systemalert',
            index=models.Index(fields=['-created_at'], name='properties__created_660ddf_idx'),
        ),
        migrations.AddIndex(
            model_name='systemconfiguration',
            index=models.Index(fields=['config_type', 'config_key'], name='properties__config__fb131e_idx'),
        ),
        migrations.AddIndex(
            model_name='systemconfiguration',
            index=models.Index(fields=['config_key'], name='properties__config__f6ff7c_idx'),
        ),
        migrations.AddIndex(
            model_name='systemmetric',
            index=models.Index(fields=['metric_type', '-timestamp'], name='properties__metric__d05904_idx'),
        ),
        migrations.AddIndex(
            model_name='systemmetric',
            index=models.Index(fields=['metric_name', '-timestamp'], name='properties__metric__f2d4d2_idx'),
        ),
        migrations.AddIndex(
            model_name='systemmetric',
            index=models.Index(fields=['-timestamp'], name='properties__timesta_bfa216_idx'),
        ),
        migrations.AddIndex(
            model_name='useractivitylog',
            index=models.Index(fields=['user', '-timestamp'], name='properties__user_id_fe9692_idx'),
        ),
        migrations.AddIndex(
            model_name='useractivitylog',
            index=models.Index(fields=['activity_type', '-timestamp'], name='properties__activit_78e4f5_idx'),
        ),
        migrations.AddIndex(
            model_name='useractivitylog',
            index=models.Index(fields=['-timestamp'], name='properties__timesta_9866d9_idx'),
        ),
        migrations.AddIndex(
            model_name='useractivitylog',
            index=models.Index(fields=['timestamp'], name='properties__timesta_d42464_idx'),
        ),
    ]
