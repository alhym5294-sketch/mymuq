import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Cinema',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='اسم الصالة')),
                ('city', models.CharField(max_length=100, verbose_name='المحافظة')),
                ('address', models.CharField(blank=True, max_length=500, verbose_name='العنوان')),
                ('phone', models.CharField(blank=True, max_length=20, verbose_name='الهاتف')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'صالة سينما',
                'verbose_name_plural': 'صالات السينما',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Movie',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=300, verbose_name='العنوان')),
                ('description', models.TextField(blank=True, verbose_name='الوصف')),
                ('genre', models.CharField(blank=True, max_length=100, verbose_name='النوع')),
                ('duration_minutes', models.PositiveIntegerField(default=0, verbose_name='المدة (دقيقة)')),
                ('release_date', models.DateField(blank=True, null=True, verbose_name='تاريخ العرض')),
                ('poster', models.ImageField(blank=True, null=True, upload_to='cinema/posters/', verbose_name='البوستر')),
                ('rating', models.DecimalField(decimal_places=1, default=0, max_digits=3, verbose_name='التقييم')),
                ('is_now_showing', models.BooleanField(default=False, verbose_name='يعرض الآن')),
                ('is_coming_soon', models.BooleanField(default=False, verbose_name='قريباً')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'فيلم',
                'verbose_name_plural': 'الأفلام',
                'ordering': ['-is_now_showing', '-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Showtime',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(verbose_name='التاريخ')),
                ('time', models.TimeField(verbose_name='الوقت')),
                ('price', models.DecimalField(decimal_places=0, default=0, max_digits=10, verbose_name='سعر التذكرة (د.ع)')),
                ('seats_total', models.PositiveIntegerField(default=100, verbose_name='عدد المقاعد')),
                ('seats_booked', models.PositiveIntegerField(default=0, verbose_name='المقاعد المحجوزة')),
                ('cinema', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='showtimes', to='cinema.cinema', verbose_name='الصالة')),
                ('movie', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='showtimes', to='cinema.movie', verbose_name='الفيلم')),
            ],
            options={
                'verbose_name': 'جلسة عرض',
                'verbose_name_plural': 'جلسات العرض',
                'ordering': ['date', 'time'],
            },
        ),
        migrations.CreateModel(
            name='Booking',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(verbose_name='عدد التذاكر')),
                ('total_price', models.DecimalField(decimal_places=0, default=0, max_digits=12, verbose_name='الإجمالي')),
                ('seat_numbers', models.CharField(blank=True, max_length=500, verbose_name='أرقام المقاعد')),
                ('status', models.CharField(choices=[('CONFIRMED', 'مؤكد'), ('CANCELLED', 'ملغي')], default='CONFIRMED', max_length=20, verbose_name='الحالة')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('showtime', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bookings', to='cinema.showtime', verbose_name='الجلسة')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cinema_bookings', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم')),
            ],
            options={
                'verbose_name': 'حجز',
                'verbose_name_plural': 'الحجوزات',
                'ordering': ['-created_at'],
            },
        ),
    ]
