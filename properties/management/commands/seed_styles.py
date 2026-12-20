"""
Seed demo data for the style gallery (/styles/):
- a demo ServiceProviderPage (beauty provider)
- a demo Salon
- StylePost records with generated images across categories

Safe to re-run: records are looked up by stable slug/name first.
"""

import io
import os
import random

from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify


def make_style_image(title, c1, c2):
    """Generate a simple gradient PNG for a style post."""
    from PIL import Image
    w, h = 800, 600
    img = Image.new('RGB', (w, h))
    px = img.load()
    for y in range(h):
        t = y / h
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b)
    # decorative circles
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img)
    for i in range(5):
        cx = random.randint(80, w - 80)
        cy = random.randint(80, h - 80)
        rad = random.randint(40, 110)
        shade = tuple(max(0, min(255, c + random.randint(-40, 40))) for c in c2)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=shade)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    # Write directly to MEDIA_ROOT to bypass the configured storage backend
    rel = f'styles/{slugify(title)[:60]}.png'
    dest = os.path.join(settings.MEDIA_ROOT, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'wb') as f:
        f.write(buf.getvalue())
    return rel


class Command(BaseCommand):
    help = 'Seed demo style posts for the gallery (provider page + salon)'

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if user is None:
            user = User.objects.create_user(
                username='demo_provider', password='demo1234',
                email='demo@example.com',
            )
            self.stdout.write('Created demo user: demo_provider')

        provider = self.get_or_create_provider(user)
        salon = self.get_or_create_salon(user)

        n1 = self.seed_posts(provider=provider)
        n2 = self.seed_posts(salon=salon)
        self.stdout.write(self.style.SUCCESS(
            f'Style demo data seeded: {n1} provider posts, {n2} salon posts'
        ))

    def get_or_create_provider(self, user):
        from properties.models import ServiceProviderPage
        slug = 'demo-beauty-studio'
        page, created = ServiceProviderPage.objects.get_or_create(
            slug=slug,
            defaults={
                'name': 'استوديو الجمال-demo',
                'page_type': 'company',
                'description': 'كوافير وصالون تجميل — قصات، صبغات، مكياج وعناية',
                'governorate': 'بغداد',
                'city': 'المنصور',
                'phone': '07701234567',
                'whatsapp': '07701234567',
                'status': 'active',
                'user': user,
            },
        )
        if created:
            self.stdout.write('Created demo ServiceProviderPage')
        return page

    def get_or_create_salon(self, user):
        from salons.models import Salon
        salon, created = Salon.objects.get_or_create(
            name='صالون لمسة الأناقة',
            defaults={
                'owner': user,
                'salon_type': 'UNISEX',
                'description': 'صالون نسائي/رجالي — قصات و صبغات ومكياج',
                'address': 'شارع الرشيد، المنصور',
                'city': 'بغداد',
                'phone': '07707654321',
                'whatsapp': '07707654321',
                'status': 'APPROVED',
            },
        )
        if created:
            self.stdout.write('Created demo Salon')
        return salon

    def seed_posts(self, provider=None, salon=None):
        from properties.models import StylePost

        owner = provider or salon
        posts = [
            ('قصّة رجالي كلاسيكية', 'haircut', 'قصّة أنيقة مناسبة لجميع المناسبات', 25000, 45, (124, 58, 237), (236, 72, 153)),
            ('كيرلي ناعم للنساء', 'haircut', 'تمويج طبيعي يدوم طويلاً مع علاجات للشعر', 40000, 90, (219, 39, 119), (147, 51, 234)),
            ('صبغة balayage', 'hair_color', 'صبغة فرنسية بتقنية البالياج — ذهبي دافئ', 150000, 180, (180, 83, 9), (251, 191, 36)),
            ('مانيكير جيل لامع', 'nails', 'طلاء جيل يدوم حتى 3 أسابيع بدون تقشير', 15000, 45, (236, 72, 153), (244, 114, 182)),
            ('مكياج سهرة ذهبي', 'makeup', 'مكياج سهرة كامل مع تثبيت يدوم 12 ساعة', 35000, 60, (202, 138, 4), (251, 191, 36)),
            ('عناية بالبشرة العميقة', 'skincare', 'تنظيف عميق + ماسك مرطب + سيروم فيتامين C', 30000, 75, (16, 185, 129), (110, 231, 183)),
            ('تصفيف لحية فاخرة', 'beard', 'تشذيب وتصفيف لحية مع زيوت وعطور', 10000, 20, (71, 85, 105), (148, 163, 184)),
            ('كوافير أطفال', 'kids', 'قصّات أطفال محببة مع هدية صغيرة', 12000, 30, (59, 130, 246), (147, 197, 253)),
        ]

        created = 0
        for title, cat, desc, price, dur, c1, c2 in posts:
            exists = StylePost.objects.filter(
                title=title, is_active=True,
                **({'provider': provider} if provider else {'salon': salon})
            ).exists()
            if exists:
                continue
            kwargs = {'provider': provider} if provider else {'salon': salon}
            image_path = make_style_image(title, c1, c2)
            StylePost.objects.create(
                title=title,
                category=cat,
                description=desc,
                image=image_path,
                price=price,
                duration_minutes=dur,
                likes_count=random.randint(3, 40),
                bookings_count=random.randint(1, 15),
                **kwargs,
            )
            created += 1
        return created
