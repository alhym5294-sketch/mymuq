# Generated migration for school store

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('sx_operations', '0002_alter_bus_plate_number_resource_resourcebooking_and_more'),
        ('sx_students', '0001_initial'),
        ('sx_accounts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='storeproduct',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_storeproduct_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_storeproduct_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_storeproduct', to='sx_schools.school', verbose_name='المدرسة')),
                ('name', models.CharField(max_length=120, verbose_name='اسم المنتج')),
                ('category', models.CharField(choices=[('books', 'الكتب المدرسية'), ('uniform', 'الزي المدرسي'), ('supplies', 'المستلزمات'), ('electronics', 'الإلكترونيات'), ('stationery', 'الأدوات المكتبية')], max_length=16, verbose_name='الفئة')),
                ('cost_price', models.DecimalField(decimal_places=2, max_digits=10, validators=[], verbose_name='سعر التكلفة')),
                ('selling_price', models.DecimalField(decimal_places=2, max_digits=10, validators=[], verbose_name='سعر البيع')),
                ('quantity', models.PositiveIntegerField(default=0, verbose_name='الكمية')),
                ('reorder_point', models.PositiveIntegerField(default=10, verbose_name='حد الطلب')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('image_url', models.URLField(blank=True, verbose_name='رابط الصورة')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط')),
            ],
            options={
                'verbose_name': 'منتج متجر',
                'verbose_name_plural': 'منتجات المتجر',
                'db_table': 'operations_store_product',
                'ordering': ['name'],
                'constraints': [models.UniqueConstraint(fields=['school', 'name'], name='uniq_store_product_name_per_school')],
                'indexes': [models.Index(fields=['school', 'category'], name='idx_store_product_category')],
            },
        ),
        migrations.CreateModel(
            name='storesale',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_storesale_created', to='sx_accounts.user', verbose_name='أنشأه')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='operations_storesale_updated', to='sx_accounts.user', verbose_name='عدّله')),
                ('is_archived', models.BooleanField(default=False, verbose_name='مؤرشف')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_storesale', to='sx_schools.school', verbose_name='المدرسة')),
                ('customer_name', models.CharField(blank=True, max_length=120, verbose_name='اسم العميل')),
                ('total_amount', models.DecimalField(decimal_places=2, max_digits=12, validators=[], verbose_name='المبلغ الإجمالي')),
                ('payment_method', models.CharField(choices=[('cash', 'نقداً'), ('card', 'بطاقة'), ('credit', 'دائن')], default='cash', max_length=12, verbose_name='طريقة الدفع')),
                ('status', models.CharField(choices=[('completed', 'مكتمل'), ('cancelled', 'ملغي')], default='completed', max_length=16, verbose_name='الحالة')),
                ('notes', models.TextField(blank=True, verbose_name='ملاحظات')),
            ],
            options={
                'verbose_name': 'عملية بيع',
                'verbose_name_plural': 'عمليات البيع',
                'db_table': 'operations_store_sale',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['school', 'created_at'], name='idx_store_sale_date')],
            },
        ),
        migrations.CreateModel(
            name='saleitem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')),
                ('school', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='operations_saleitem', to='sx_schools.school', verbose_name='المدرسة')),
                ('sale', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='sx_operations.storesale', verbose_name='عملية البيع')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='sale_items', to='sx_operations.storeproduct', verbose_name='المنتج')),
                ('quantity', models.PositiveIntegerField(validators=[], verbose_name='الكمية')),
                ('unit_price', models.DecimalField(decimal_places=2, max_digits=10, validators=[], verbose_name='سعر الوحدة')),
                ('subtotal', models.DecimalField(decimal_places=2, max_digits=12, validators=[], verbose_name='المجموع الفرعي')),
            ],
            options={
                'verbose_name': 'عنصر بيع',
                'verbose_name_plural': 'عناصر البيع',
                'db_table': 'operations_sale_item',
                'ordering': ['sale', 'product'],
            },
        ),
    ]
