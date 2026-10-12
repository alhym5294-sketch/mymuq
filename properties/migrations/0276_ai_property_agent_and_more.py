import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('properties', '0275_add_admin_system_models'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SmartAlert',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('alert_type', models.CharField(choices=[('new_properties', 'عقارات جديدة'), ('price_changes', 'تغير الأسعار'), ('market_trends', 'اتجاهات السوق'), ('all', 'كل التنبيهات')], default='new_properties', max_length=20, verbose_name='نوع التنبيه')),
                ('priority_threshold', models.CharField(choices=[('low', 'منخفضة'), ('normal', 'عادية'), ('high', 'عالية'), ('urgent', 'عاجلة')], default='high', max_length=10, verbose_name='حد الأولوية')),
                ('categories', models.JSONField(blank=True, default=list, verbose_name='الفئات')),
                ('location_based', models.BooleanField(default=True, verbose_name='قائم على الموقع')),
                ('price_alerts', models.BooleanField(default=True, verbose_name='تنبيهات الأسعار')),
                ('market_trends', models.BooleanField(default=True, verbose_name='اتجاهات السوق')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='smart_alerts', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'تنبيه ذكي',
                'verbose_name_plural': 'التنبيهات الذكية',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AIPriceWatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('target_price', models.DecimalField(decimal_places=2, max_digits=14, verbose_name='السعر المستهدف')),
                ('notify_on_drop', models.BooleanField(default=True, verbose_name='إشعار عند الانخفاض')),
                ('notify_on_rise', models.BooleanField(default=False, verbose_name='إشعار عند الارتفاع')),
                ('threshold_percentage', models.DecimalField(decimal_places=2, default=5, max_digits=5, verbose_name='نسبة التغير (%)')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('last_checked', models.DateTimeField(blank=True, null=True, verbose_name='آخر فحص')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('property', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ai_price_watches', to='properties.property', verbose_name='العقار')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ai_price_watches', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'مراقبة سعر ذكية',
                'verbose_name_plural': 'مراقبة الأسعار الذكية',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AIPropertyAgent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('search_criteria', models.TextField(verbose_name='معايير البحث')),
                ('preferences', models.TextField(blank=True, verbose_name='التفضيلات')),
                ('budget_min', models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True, verbose_name='أقل ميزانية')),
                ('budget_max', models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True, verbose_name='أعلى ميزانية')),
                ('locations', models.JSONField(blank=True, default=list, verbose_name='المواقع')),
                ('property_types', models.JSONField(blank=True, default=list, verbose_name='أنواع العقارات')),
                ('min_area', models.IntegerField(blank=True, null=True, verbose_name='أقل مساحة')),
                ('max_area', models.IntegerField(blank=True, null=True, verbose_name='أعلى مساحة')),
                ('bedrooms', models.IntegerField(blank=True, null=True, verbose_name='عدد غرف النوم')),
                ('notify_frequency', models.CharField(choices=[('instant', 'فوري'), ('daily', 'يومي'), ('weekly', 'أسبوعي')], default='daily', max_length=10, verbose_name='تكرار الإشعارات')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('last_checked', models.DateTimeField(blank=True, null=True, verbose_name='آخر فحص')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ai_property_agents', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'وكيل عقارات ذكي',
                'verbose_name_plural': 'وكلاء العقارات الذكيين',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='aipricewatch',
            index=models.Index(fields=['user', '-created_at'], name='properties__user_id_484337_idx'),
        ),
        migrations.AddIndex(
            model_name='aipricewatch',
            index=models.Index(fields=['property', 'is_active'], name='properties__propert_74311f_idx'),
        ),
    ]
