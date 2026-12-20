# Generated migration for behavior management system

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('sx_wellness', '0001_initial'),
        ('sx_students', '0001_initial'),
        ('sx_hr', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Achievement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_achievements_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_achievements_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='wellness_achievements', to='sx_schools.school', verbose_name='المدرسة')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='achievements', to='sx_students.student', verbose_name='الطالب')),
                ('category', models.CharField(choices=[('academic', 'إنجاز أكاديمي'), ('behavioral', 'سلوك ممتاز'), ('leadership', 'قيادة'), ('helping', 'مساعدة الآخرين'), ('creativity', 'إبداع'), ('sports', 'إنجاز رياضي'), ('participation', 'مشاركة فعالة'), ('other', 'أخرى')], max_length=16, verbose_name='التصنيف')),
                ('description', models.CharField(max_length=255, verbose_name='الوصف')),
                ('date', models.DateField(verbose_name='التاريخ')),
                ('points', models.PositiveSmallIntegerField(default=10, validators=[], verbose_name='النقاط')),
                ('reward_type', models.CharField(choices=[('none', 'بدون مكافأة'), ('certificate', 'شهادة تقدير'), ('badge', 'شارة'), ('privilege', 'امتياز خاص'), ('gift', 'هدية')], default='none', max_length=16, verbose_name='نوع المكافأة')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
                ('recorded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='recorded_achievements', to='sx_hr.staffprofile', verbose_name='المسجل')),
            ],
            options={
                'verbose_name': 'إنجاز',
                'verbose_name_plural': 'الإنجازات',
                'db_table': 'wellness_achievement',
                'ordering': ['-date', '-id'],
                'indexes': [models.Index(fields=['school', 'date'], name='idx_achievement_school_date')],
            },
        ),
        migrations.CreateModel(
            name='Reward',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_rewards_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_rewards_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='wellness_rewards', to='sx_schools.school', verbose_name='المدرسة')),
                ('name', models.CharField(max_length=120, verbose_name='اسم المكافأة')),
                ('description', models.CharField(blank=True, max_length=255, verbose_name='الوصف')),
                ('points_required', models.PositiveSmallIntegerField(default=50, validators=[], verbose_name='النقاط المطلوبة')),
                ('reward_type', models.CharField(choices=[('certificate', 'شهادة'), ('badge', 'شارة'), ('privilege', 'امتياز'), ('gift', 'هدية'), ('trip', 'رحلة')], max_length=16, verbose_name='النوع')),
                ('image_url', models.URLField(blank=True, verbose_name='رابط الصورة')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
            ],
            options={
                'verbose_name': 'مكافأة',
                'verbose_name_plural': 'المكافآت',
                'db_table': 'wellness_reward',
                'ordering': ['name'],
                'constraints': [models.UniqueConstraint(fields=['school', 'name'], name='uniq_reward_name_per_school')],
            },
        ),
        migrations.CreateModel(
            name='RewardRedemption',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_reward_redemptions_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='wellness_reward_redemptions_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='wellness_reward_redemptions', to='sx_schools.school', verbose_name='المدرسة')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_redemptions', to='sx_students.student', verbose_name='الطالب')),
                ('reward', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='redemptions', to='sx_wellness.reward', verbose_name='المكافأة')),
                ('points_used', models.PositiveSmallIntegerField(verbose_name='النقاط المستخدمة')),
                ('status', models.CharField(choices=[('pending', 'قيد المراجعة'), ('approved', 'موافق عليه'), ('rejected', 'مرفوض'), ('completed', 'مكتمل')], default='pending', max_length=16, verbose_name='الحالة')),
                ('approved_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='approved_redemptions', to='sx_hr.staffprofile', verbose_name='وافق عليه')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
            ],
            options={
                'verbose_name': 'استبدال مكافأة',
                'verbose_name_plural': 'استبدالات المكافآت',
                'db_table': 'wellness_reward_redemption',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['school', 'status'], name='idx_redemption_school_status')],
            },
        ),
    ]
