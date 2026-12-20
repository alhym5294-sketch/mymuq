# Generated migration for school trips

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('sx_operations', '0003_store_product_sale_item'),
        ('sx_students', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='vehicle',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_vehicle_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_vehicle_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_vehicle', to='sx_schools.school', verbose_name='المدرسة')),
                ('plate_number', models.CharField(max_length=20, unique=True, verbose_name='رقم اللوحة')),
                ('vehicle_type', models.CharField(choices=[('bus', 'حافلة'), ('minibus', 'ميني باص'), ('van', 'شاحنة صغيرة'), ('car', 'سيارة')], max_length=16, verbose_name='النوع')),
                ('capacity', models.PositiveIntegerField(validators=[], verbose_name='السعة')),
                ('model', models.CharField(blank=True, max_length=100, verbose_name='الموديل')),
                ('driver_name', models.CharField(blank=True, max_length=120, verbose_name='اسم السائق')),
                ('driver_phone', models.CharField(blank=True, max_length=20, verbose_name='رقم السائق')),
                ('status', models.CharField(choices=[('available', 'متاحة'), ('busy', 'مشغولة'), ('maintenance', 'صيانة'), ('unavailable', 'غير متاحة')], default='available', max_length=16, verbose_name='الحالة')),
            ],
            options={
                'verbose_name': 'مركبة',
                'verbose_name_plural': 'المركبات',
                'db_table': 'operations_vehicle',
                'ordering': ['plate_number'],
                'indexes': [models.Index(fields=['school', 'status'], name='idx_vehicle_status')],
            },
        ),
        migrations.CreateModel(
            name='schooltrip',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_schooltrip_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_schooltrip_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_schooltrip', to='sx_schools.school', verbose_name='المدرسة')),
                ('name', models.CharField(max_length=120, verbose_name='اسم الرحلة')),
                ('category', models.CharField(choices=[('educational', 'تعليمية'), ('recreational', 'ترفيهية'), ('sports', 'رياضية'), ('cultural', 'ثقافية')], max_length=16, verbose_name='الفئة')),
                ('destination', models.CharField(max_length=200, verbose_name='الوجهة')),
                ('date', models.DateField(verbose_name='التاريخ')),
                ('departure_time', models.TimeField(verbose_name='وقت المغادرة')),
                ('return_time', models.TimeField(verbose_name='وقت العودة')),
                ('price', models.DecimalField(decimal_places=2, max_digits=10, validators=[], verbose_name='السعر')),
                ('max_participants', models.PositiveIntegerField(validators=[], verbose_name='الحد الأقصى للمشاركين')),
                ('min_participants', models.PositiveIntegerField(null=True, validators=[], blank=True, verbose_name='الحد الأدنى للمشاركين')),
                ('current_participants', models.PositiveIntegerField(default=0, verbose_name='المسجلين حالياً')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('supervisors', models.TextField(blank=True, help_text='أسماء المشرفين مفصولة بفاصلة', verbose_name='المشرفون')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
                ('status', models.CharField(choices=[('planned', 'مخطط'), ('open', 'مفتوح للتسجيل'), ('closed', 'مغلق'), ('completed', 'مكتمل'), ('cancelled', 'ملغي')], default='planned', max_length=16, verbose_name='الحالة')),
                ('vehicle', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='trips', to='sx_operations.vehicle', verbose_name='المركبة')),
            ],
            options={
                'verbose_name': 'رحلة مدرسية',
                'verbose_name_plural': 'الرحلات المدرسية',
                'db_table': 'operations_school_trip',
                'ordering': ['-date'],
                'indexes': [models.Index(fields=['school', 'status', 'date'], name='idx_trip_status_date'), models.Index(fields=['school', 'category'], name='idx_trip_category')],
            },
        ),
        migrations.CreateModel(
            name='tripenrollment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_triptenrollment', to='sx_schools.school', verbose_name='المدرسة')),
                ('trip', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='enrollments', to='sx_operations.schooltrip', verbose_name='الرحلة')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='trip_enrollments', to='sx_students.student', verbose_name='الطالب')),
                ('payment_status', models.CharField(choices=[('pending', 'معلق'), ('paid', 'مدفوع'), ('cancelled', 'ملغي')], default='pending', max_length=16, verbose_name='حالة الدفع')),
                ('status', models.CharField(choices=[('pending', 'معلق'), ('confirmed', 'مؤكد'), ('cancelled', 'ملغي')], default='pending', max_length=16, verbose_name='الحالة')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
            ],
            options={
                'verbose_name': 'تسجيل رحلة',
                'verbose_name_plural': 'تسجيلات الرحلات',
                'db_table': 'operations_trip_enrollment',
                'ordering': ['-created_at'],
                'constraints': [models.UniqueConstraint(fields=['trip', 'student'], name='uniq_student_trip_enrollment')],
                'indexes': [models.Index(fields=['trip', 'status'], name='idx_enrollment_trip_status'), models.Index(fields=['student', 'status'], name='idx_enrollment_student_status')],
            },
        ),
    ]
