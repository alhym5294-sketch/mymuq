"""
Seed rich demo data for the salons system:
- several approved salons across Iraqi cities (men/women/unisex)
- services with prices/durations/categories
- working hours (including today's hours so "open now" shows)
- generated cover images + logo + gallery images
- reviews and coupons

Safe to re-run: everything is looked up by stable name/code first.
"""

import io
import os
import random
from datetime import time as dtime, timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.text import slugify


def gradient_image(title, c1, c2, w=1200, h=600):
    """Generate a gradient PNG with decorative circles."""
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (w, h))
    px = img.load()
    for y in range(0, h, 2):
        t = y / h
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b)
            px[x, min(y + 1, h - 1)] = (r, g, b)
    draw = ImageDraw.Draw(img)
    for _ in range(7):
        cx = random.randint(60, w - 60)
        cy = random.randint(60, h - 60)
        rad = random.randint(50, 160)
        shade = tuple(max(0, min(255, c + random.randint(-50, 50))) for c in c2)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=shade, width=6)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf.getvalue()


def save_media(rel_path, data):
    """Write bytes directly into MEDIA_ROOT (bypasses storage backend)."""
    dest = os.path.join(settings.MEDIA_ROOT, rel_path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'wb') as f:
        f.write(data)
    return rel_path


SALON_DATA = [
    {
        'name': 'صالون لمسة الأناقة',
        'salon_type': 'UNISEX', 'city': 'بغداد', 'address': 'شارع الرشيد، المنصور',
        'phone': '07707654321', 'whatsapp': '07707654321',
        'description': 'صالون متكامل للرجال والنساء — قصات، صبغات، مكياج وعناية بالبشرة بأيدي خبراء.',
        'colors': ((124, 58, 237), (236, 72, 153)), 'featured': True,
        'services': [
            ('قص شعر رجالي', 'قص', 15000, 30), ('قص شعر نسائي', 'قص', 20000, 45),
            ('صبغة كاملة', 'صبغات', 120000, 150), ('مكياج سهرة', 'مكياج', 35000, 60),
            ('مانيكير جيل', 'أظافر', 15000, 45), ('عناية بالبشرة', 'عناية', 30000, 75),
        ],
        'reviews': [('ممتاز جداً', 5), ('خدمة راقية', 4), ('موظفين محترفين', 5)],
        'coupon': ('WELCOME10', 'PERCENT', 10),
    },
    {
        'name': 'جمالك النسائي',
        'salon_type': 'WOMEN', 'city': 'بغداد', 'address': 'شارع Palestine، الكرادة',
        'phone': '07701112233', 'whatsapp': '07701112233',
        'description': 'أحدث صيحات قصات الشعر النسائية والمكياج الطبيعي لعروس اليوم.',
        'colors': ((219, 39, 119), (147, 51, 234)), 'featured': True,
        'services': [
            ('سشوار وتصفيف', 'تصفيف', 10000, 30), ('استشوار', 'تصفيف', 12000, 40),
            ('مكياج عروس', 'مكياج', 150000, 120), ('حواجب', 'مكياج', 8000, 20),
            ('بروتين شعر', 'عناية', 200000, 240), ('شعر مستعار', 'شعر', 25000, 60),
        ],
        'reviews': [('أفضل صالون جربته', 5), ('مكياج عروس خيالي', 5)],
        'coupon': None,
    },
    {
        'name': 'صالون رجال الأمير',
        'salon_type': 'MEN', 'city': 'بغداد', 'address': 'شارع الكفاح، الدور',
        'phone': '07704445566', 'whatsapp': '',
        'description': 'تخصصنا القصات الرجالية الكلاسيكية والحديثة، لحية، وعناية بالوجه.',
        'colors': ((30, 58, 138), (59, 130, 246)), 'featured': False,
        'services': [
            ('قص رجالي كلاسيكي', 'قص', 12000, 30), ('تهذيب لحية', 'لحية', 8000, 20),
            ('صبغة لحية', 'لحية', 20000, 45), ('عناية بالبشرة للرجال', 'عناية', 25000, 60),
        ],
        'reviews': [('دقة واحترافية', 4)],
        'coupon': ('GENTLEMAN15', 'PERCENT', 15),
    },
    {
        'name': 'رقي العناية',
        'salon_type': 'WOMEN', 'city': 'أربيل', 'address': 'شارع 60 م، عينكاوة',
        'phone': '07707778899', 'whatsapp': '07707778899',
        'description': 'سبا وعناية متكاملة — مساج، ماسكات، وعلاجات facial متقدمة.',
        'colors': ((5, 150, 105), (16, 185, 129)), 'featured': False,
        'services': [
            ('مساج كامل', 'مساج', 40000, 60), ('عناية بالبشرة العميقة', 'عناية', 50000, 90),
            ('شد الوجه', 'عناية', 80000, 60), ('مانيكير سبا', 'أظافر', 25000, 60),
        ],
        'reviews': [('استرخاء حقيقي', 5)],
        'coupon': None,
    },
    {
        'name': 'ستيلا بيوتي',
        'salon_type': 'UNISEX', 'city': 'البصرة', 'address': 'شارع Algarve، بجاية',
        'phone': '07705556677', 'whatsapp': '07705556677',
        'description': 'صالون عائلي يقدم كل خدمات التجميل بأجواء مريحة وعمل احترافي.',
        'colors': ((180, 83, 9), (251, 191, 36)), 'featured': False,
        'services': [
            ('قص شعر', 'قص', 10000, 30), ('صبغة', 'صبغات', 90000, 120),
            ('مكياج', 'مكياج', 20000, 45), ('شعر أطفال', 'أطفال', 8000, 25),
        ],
        'reviews': [],
        'coupon': None,
    },
    {
        'name': 'لمسة العروس',
        'salon_type': 'WOMEN', 'city': 'الموصل', 'address': 'شارع الفاروق، جديدbloc',
        'phone': '07708889900', 'whatsapp': '07708889900',
        'description': 'متخصصون بحفلات الزفاف — تسريحات عرائس، مكياج، وديكور.',
        'colors': ((190, 24, 93), (244, 114, 182)), 'featured': True,
        'services': [
            ('تسريحة عروس', 'عروس', 200000, 180), ('مكياج عروس', 'عروس', 150000, 120),
            ('بكيني شعر', 'عروس', 30000, 60),
        ],
        'reviews': [('جعلت يومي أجمل', 5)],
        'coupon': None,
    },
]

DAYS = ['SATURDAY', 'SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY']


class Command(BaseCommand):
    help = 'Seed demo salons with services, hours, images, reviews and coupons'

    def handle(self, *args, **options):
        from salons.models import Salon, Service, WorkingHours, Review, Coupon

        User = get_user_model()
        owner = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if owner is None:
            owner = User.objects.create_user(username='demo_salon_owner', password='demo1234')

        customers = list(User.objects.filter(is_superuser=False)[:10])
        if not customers:
            customers = [User.objects.create_user(username=f'customer{i}', password='demo1234') for i in range(1, 6)]

        now = timezone.now()
        # weekday index matching WorkingHours day names (Iraq week starts Saturday)
        day_map = {
            'Saturday': 'SATURDAY', 'Sunday': 'SUNDAY', 'Monday': 'MONDAY',
            'Tuesday': 'TUESDAY', 'Wednesday': 'WEDNESDAY', 'Thursday': 'THURSDAY', 'Friday': 'FRIDAY'
        }
        today_key = day_map.get(now.strftime('%A'), 'SATURDAY')

        total = 0
        for idx, data in enumerate(SALON_DATA):
            salon, created = Salon.objects.get_or_create(
                name=data['name'],
                defaults={
                    'owner': owner,
                    'salon_type': data['salon_type'],
                    'description': data['description'],
                    'address': data['address'],
                    'city': data['city'],
                    'phone': data['phone'],
                    'whatsapp': data['whatsapp'],
                    'status': 'APPROVED',
                    'is_featured': data['featured'],
                    'rating': round(random.uniform(3.8, 4.9), 2),
                    'review_count': len(data['reviews']),
                },
            )
            if created:
                total += 1

            # Cover image
            if not salon.cover_image:
                rel = f"salons/covers/{slugify(data['name'])}.png"
                salon.cover_image = save_media(rel, gradient_image(data['name'], *data['colors']))
                salon.save(update_fields=['cover_image'])

            # Logo
            if not salon.logo:
                rel = f"salons/logos/{slugify(data['name'])}.png"
                salon.logo = save_media(rel, gradient_image(data['name'], data['colors'][1], data['colors'][0], 400, 400))
                salon.save(update_fields=['logo'])

            # Services
            for sname, scat, sprice, sdur in data['services']:
                Service.objects.get_or_create(
                    salon=salon, name=sname,
                    defaults={'category': scat, 'price': sprice, 'duration': sdur, 'is_active': True},
                )

            # Working hours: Sat-Thu 10:00-22:00, Friday 14:00-22:00, and today covers now
            if not salon.working_hours.exists():
                for d in DAYS:
                    if d == 'FRIDAY':
                        ot, ct = dtime(14, 0), dtime(22, 0)
                    else:
                        ot, ct = dtime(10, 0), dtime(22, 0)
                    # ensure today is open around current time for demo
                    if d == today_key:
                        ot = dtime(0, 0)
                        ct = dtime(23, 59)
                    WorkingHours.objects.create(salon=salon, day=d, open_time=ot, close_time=ct, is_closed=False)

            # Reviews
            for i, (comment, rating) in enumerate(data['reviews']):
                cust = customers[i % len(customers)]
                Review.objects.get_or_create(
                    salon=salon, customer=cust,
                    defaults={'rating': rating, 'comment': comment},
                )

            # Coupon
            if data['coupon']:
                code, dtype, dval = data['coupon']
                Coupon.objects.get_or_create(
                    code=code,
                    defaults={
                        'salon': salon,
                        'discount_type': dtype,
                        'discount_value': dval,
                        'min_order_amount': 0,
                        'valid_from': now.date(),
                        'valid_until': now.date() + timedelta(days=90),
                        'is_active': True,
                    },
                )

        self.stdout.write(self.style.SUCCESS(f'Salons seeded: {len(SALON_DATA)} salons'))
