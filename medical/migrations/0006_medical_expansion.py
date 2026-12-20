# Generated manually — medical system expansion (clinics, departments,
# specialties, staff roles, insurance, audit log, waitlist, doctor links)

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0005_doctor_clinic_coordinates'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Specialty',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True, verbose_name='اسم التخصص')),
                ('name_en', models.CharField(blank=True, max_length=100, verbose_name='الاسم بالإنجليزية')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
            ],
            options={
                'verbose_name': 'تخصص طبي',
                'verbose_name_plural': 'التخصصات الطبية',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Clinic',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='الاسم')),
                ('clinic_type', models.CharField(choices=[('hospital', 'مستشفى'), ('clinic', 'عيادة'), ('center', 'مركز طبي'), ('lab', 'مختبر'), ('pharmacy', 'صيدلية'), ('radiology', 'مركز أشعة')], default='clinic', max_length=20, verbose_name='النوع')),
                ('license_number', models.CharField(blank=True, max_length=50, verbose_name='رقم الترخيص')),
                ('address', models.TextField(blank=True, verbose_name='العنوان')),
                ('phone', models.CharField(blank=True, max_length=20, verbose_name='الهاتف')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='البريد الإلكتروني')),
                ('website', models.URLField(blank=True, verbose_name='الموقع')),
                ('latitude', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط العرض')),
                ('longitude', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True, verbose_name='خط الطول')),
                ('working_hours', models.CharField(blank=True, max_length=200, verbose_name='ساعات العمل')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('logo', models.ImageField(blank=True, null=True, upload_to='clinics/%Y/%m/', verbose_name='الشعار')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('manager', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='managed_clinics', to=settings.AUTH_USER_MODEL, verbose_name='المدير')),
            ],
            options={
                'verbose_name': 'مؤسسة طبية',
                'verbose_name_plural': 'المؤسسات الطبية',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, verbose_name='اسم القسم')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('clinic', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='departments', to='medical.clinic', verbose_name='المؤسسة')),
            ],
            options={
                'verbose_name': 'قسم طبي',
                'verbose_name_plural': 'الأقسام الطبية',
                'ordering': ['name'],
            },
        ),
        migrations.AddField(
            model_name='doctor',
            name='clinic',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='doctors', to='medical.clinic', verbose_name='المؤسسة'),
        ),
        migrations.AddField(
            model_name='doctor',
            name='department',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='doctors', to='medical.department', verbose_name='القسم'),
        ),
        migrations.AddField(
            model_name='doctor',
            name='specialty_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='doctors', to='medical.specialty', verbose_name='التخصص (نظام)'),
        ),
        migrations.CreateModel(
            name='MedicalStaffProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('nurse', 'ممرض/ة'), ('receptionist', 'موظف استقبال'), ('lab_tech', 'فني مختبر'), ('radiology_tech', 'فني أشعة'), ('pharmacist', 'صيدلي'), ('accountant', 'محاسب'), ('admin', 'مدير منشأة'), ('other', 'أخرى')], max_length=30, verbose_name='الدور')),
                ('employee_number', models.CharField(blank=True, max_length=50, verbose_name='الرقم الوظيفي')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('clinic', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='staff', to='medical.clinic', verbose_name='المؤسسة')),
                ('department', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='staff', to='medical.department', verbose_name='القسم')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='medical_staff_profile', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'ملف كادر طبي',
                'verbose_name_plural': 'ملفات الكادر الطبي',
            },
        ),
        migrations.CreateModel(
            name='InsuranceClaim',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('provider', models.CharField(max_length=200, verbose_name='شركة التأمين')),
                ('policy_number', models.CharField(blank=True, max_length=100, verbose_name='رقم البوليصة')),
                ('claim_number', models.CharField(max_length=50, unique=True, verbose_name='رقم المطالبة')),
                ('amount_claimed', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='المبلغ المطالب به')),
                ('amount_approved', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='المبلغ المعتمد')),
                ('status', models.CharField(choices=[('submitted', 'مقدمة'), ('under_review', 'قيد المراجعة'), ('approved', 'مقبولة'), ('rejected', 'مرفوضة'), ('paid', 'مدفوعة')], default='submitted', max_length=20, verbose_name='الحالة')),
                ('diagnosis', models.TextField(blank=True, verbose_name='التشخيص')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التقديم')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('invoice', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='insurance_claims', to='medical.invoice', verbose_name='الفاتورة')),
                ('patient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='insurance_claims', to=settings.AUTH_USER_MODEL, verbose_name='المريض')),
                ('processed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='processed_claims', to=settings.AUTH_USER_MODEL, verbose_name='عولج بواسطة')),
            ],
            options={
                'verbose_name': 'مطالبة تأمين',
                'verbose_name_plural': 'مطالبات التأمين',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='MedicalAuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(choices=[('view', 'اطلاع'), ('create', 'إنشاء'), ('update', 'تعديل'), ('delete', 'حذف'), ('export', 'تصدير'), ('print', 'طباعة')], max_length=20, verbose_name='الإجراء')),
                ('model_name', models.CharField(max_length=100, verbose_name='النموذج')),
                ('object_id', models.CharField(blank=True, max_length=50, verbose_name='معرف السجل')),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True, verbose_name='عنوان IP')),
                ('details', models.TextField(blank=True, verbose_name='تفاصيل')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='التاريخ')),
                ('patient', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='medical_access_logs', to=settings.AUTH_USER_MODEL, verbose_name='المريض المعني')),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='medical_audit_logs', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'سجل تدقيق طبي',
                'verbose_name_plural': 'سجلات التدقيق الطبي',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AppointmentWaitlist',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('preferred_date', models.DateField(verbose_name='التاريخ المفضل')),
                ('preferred_time', models.TimeField(blank=True, null=True, verbose_name='الوقت المفضل')),
                ('reason', models.TextField(blank=True, verbose_name='السبب')),
                ('status', models.CharField(choices=[('waiting', 'في الانتظار'), ('offered', 'تم العرض'), ('booked', 'تم الحجز'), ('cancelled', 'ملغي'), ('expired', 'منتهي')], default='waiting', max_length=20, verbose_name='الحالة')),
                ('notified_at', models.DateTimeField(blank=True, null=True, verbose_name='أُشعر في')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')),
                ('doctor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='waitlist_entries', to='medical.doctor', verbose_name='الطبيب')),
                ('patient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='waitlist_entries', to=settings.AUTH_USER_MODEL, verbose_name='المريض')),
            ],
            options={
                'verbose_name': 'انتظار موعد',
                'verbose_name_plural': 'قوائم انتظار المواعيد',
                'ordering': ['created_at'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='department',
            unique_together={('clinic', 'name')},
        ),
    ]
