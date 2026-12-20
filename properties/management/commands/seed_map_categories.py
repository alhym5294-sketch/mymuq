"""
Seed demo data for the unified interactive map categories:
complexes (residential), services, education and entertainment.

Safe to re-run: every record is looked up by a stable name/key first.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify


class Command(BaseCommand):
    help = 'Seed demo places for /api/map/places/ categories (complexes, services, education, entertainment)'

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if user is None:
            user = User.objects.create_user(
                username='demo_provider', password='demo1234',
                email='demo@example.com',
            )
            self.stdout.write('Created demo user: demo_provider')

        self.seed_complexes()
        self.seed_services(user)
        self.seed_education()
        self.seed_entertainment(user)
        self.seed_medical(user)
        self.seed_student()
        self.stdout.write(self.style.SUCCESS('Map demo data seeded'))

    # ------------------------------------------------------------------
    def seed_complexes(self):
        """Residential complexes come from Property.complex_name aggregation."""
        from properties.models import Property

        complexes = [
            ('مجمع الريان السكني', 'villa', 'اليرموك', 'بغداد', 33.3150, 44.3600, 250000000),
            ('مجمع الياسمين', 'apartment', 'الكرادة', 'بغداد', 33.3152, 44.4000, 180000000),
            ('مجمع النخيل', 'residential_complex', 'المنصور', 'بغداد', 33.3250, 44.3800, 320000000),
            ('مجمع الزيتون', 'apartment', 'المنصور', 'بغداد', 33.3400, 44.4200, 150000000),
        ]
        created = 0
        for name, ptype, district, city, lat, lng, price in complexes:
            slug = slugify(f'{name}-{district}')[:200]
            _, was_created = Property.objects.get_or_create(
                slug=slug,
                defaults={
                    'title': f'شقة في {name}',
                    'type': ptype,
                    'status': 'published',
                    'purpose': 'sale',
                    'district': district,
                    'city': city,
                    'governorate': 'بغداد',
                    'location': f'{district}، {city}',
                    'latitude': lat,
                    'longitude': lng,
                    'price': price,
                    'complex_name': name,
                    'total_area': 120,
                    'bedrooms': 3,
                },
            )
            created += int(was_created)
        self.stdout.write(f'  complexes: {created} created')

    def seed_services(self, user):
        """Service provider pages (active)."""
        from properties.models import ServiceProviderPage

        providers = [
            ('شركة الصيانة الحديثة', 'صيانة أجهزة منزلية', 'بغداد', 33.3180, 44.3900),
            ('مكتب النخبة للمحاماة', 'استشارات قانونية', 'بغداد', 33.3100, 44.3700),
            ('مكتب الهندسة المتحدة', 'هندسة إنشائية', 'بغداد', 33.3220, 44.4100),
            ('شركة التوصيل السريع', 'خدمات توصيل', 'أربيل', 36.1900, 44.0200),
        ]
        created = 0
        for i, (name, desc, city, lat, lng) in enumerate(providers):
            gov = 'أربيل' if city == 'أربيل' else 'بغداد'
            slug = slugify(name)[:200] or f'service-provider-{i}'
            if ServiceProviderPage.objects.filter(slug=slug).exists():
                slug = f'{slug}-{i}'
            _, was_created = ServiceProviderPage.objects.get_or_create(
                name=name,
                defaults={
                    'user': user,
                    'slug': slug,
                    'description': f'{desc} - مقدم خدمة معتمد في {city}',
                    'governorate': gov,
                    'city': city,
                    'latitude': lat,
                    'longitude': lng,
                    'status': 'active',
                    'rating': 4.2,
                    'is_verified': True,
                },
            )
            created += int(was_created)
        self.stdout.write(f'  services: {created} created')

    def seed_education(self):
        """Schools and universities as amenities."""
        from properties.models import Amenity

        places = [
            ('جامعة بغداد', 'university', 'BAG', 'بغداد', 33.3152, 44.3661, 'جامعي'),
            ('جامعة المستنصرية', 'university', 'BAG', 'بغداد', 33.3250, 44.3950, 'جامعي'),
            ('مدرسة المنصور الثانوية', 'school', 'BAG', 'بغداد', 33.3300, 44.3850, 'ثانوي'),
            ('مدرسة المنصور الإعدادية', 'school', 'BAG', 'بغداد', 33.3050, 44.3500, 'متوسط'),
            ('جامعة السليمانية', 'university', 'SUL', 'السليمانية', 35.5610, 45.4300, 'جامعي'),
            ('مدرسة أربيل النموذجية', 'school', 'ERB', 'أربيل', 36.1900, 44.0100, 'ثانوي'),
        ]
        created = 0
        for name, atype, gov, city, lat, lng, level in places:
            _, was_created = Amenity.objects.get_or_create(
                name=name,
                defaults={
                    'amenity_type': atype,
                    'governorate': gov,
                    'city': city,
                    'district': '',
                    'latitude': lat,
                    'longitude': lng,
                    'education_level': level,
                    'rating': 4.0,
                },
            )
            created += int(was_created)
        self.stdout.write(f'  education: {created} created')

    def seed_entertainment(self, user):
        """Resorts inside Iraq."""
        from properties.models import ResortInsideIraq

        resorts = [
            ('منتجع مهروبة', 'resort', 'BAS', 'البصرة', 'شط الجونة', 30.5200, 48.0200),
            ('منتجع كويخ', 'resort', 'BAG', 'بغداد', 'الصحراء', 33.4500, 44.5000),
            ('منتجع شاطئ العقرة', 'beach', 'ANB', 'الأنبار', 'العقرة', 34.4500, 41.8000),
        ]
        created = 0
        for name, rtype, gov, gov_name, district, lat, lng in resorts:
            _, was_created = ResortInsideIraq.objects.get_or_create(
                name=name,
                defaults={
                    'user': user,
                    'description': f'منتجع ترفيهي في {gov_name} - {district}',
                    'resort_type': rtype,
                    'governorate': gov,
                    'district': district,
                    'address': f'{district}، {gov_name}',
                    'latitude': lat,
                    'longitude': lng,
                    'phone': '07700000000',
                    'is_active': True,
                    'rating': 4.1,
                },
            )
            created += int(was_created)
        self.stdout.write(f'  entertainment: {created} created')

    def seed_medical(self, user):
        """Medical sector: hospitals, clinics, pharmacies (amenities) + one provider."""
        from properties.models import Amenity, ServiceProviderPage

        places = [
            ('مستشفى REPUBLIC', 'hospital', 'BAG', 'بغداد', 'الكرادة', 33.3152, 44.4000, 300, True),
            ('مستشفى الوليد', 'hospital', 'BAG', 'بغداد', 'المنصور', 33.3250, 44.3800, 150, True),
            ('مستشفى الكرامة', 'hospital', 'BAG', 'بغداد', 'اليرموك', 33.3100, 44.3600, 200, False),
            ('عيادة الدكتور أحمد', 'clinic', 'BAG', 'بغداد', 'الكرخ', 33.3400, 44.3500, None, False),
            ('عيادة الأسنان الحديثة', 'clinic', 'BAG', 'بغداد', 'المنصور', 33.3300, 44.3900, None, False),
            ('صيدلية الشفاء', 'pharmacy', 'BAG', 'بغداد', 'الكرادة', 33.3160, 44.4050, None, False),
            ('صيدلية النور', 'pharmacy', 'ERB', 'أربيل', 'عينكاوة', 36.1900, 44.0200, None, False),
        ]
        created = 0
        for name, atype, gov, city, district, lat, lng, beds, emergency in places:
            _, was_created = Amenity.objects.get_or_create(
                name=name,
                defaults={
                    'amenity_type': atype,
                    'governorate': gov,
                    'city': city,
                    'district': district,
                    'latitude': lat,
                    'longitude': lng,
                    'bed_count': beds,
                    'emergency_services': emergency,
                    'rating': 4.3,
                    'phone': '07700000000',
                },
            )
            created += int(was_created)
        self.stdout.write(f'  medical amenities: {created} created')

        # Medical service provider page (provider marker on the map)
        slug = 'medical-provider-seed'
        _, was_created = ServiceProviderPage.objects.get_or_create(
            slug=slug,
            defaults={
                'user': user,
                'name': 'مركز الرعاية الطبية الأول',
                'description': 'رعاية أولية، تحاليل مخبرية وأشعة — خدمة طبية معتمدة',
                'governorate': 'بغداد',
                'city': 'بغداد',
                'latitude': 33.3180,
                'longitude': 44.3950,
                'status': 'active',
                'rating': 4.5,
                'is_verified': True,
                'reviews_count': 12,
            },
        )
        self.stdout.write(f'  medical provider: {"created" if was_created else "exists"}')

    def seed_student(self):
        """Student activities with map coordinates."""
        from university_activities.models import Activity

        activities = [
            ('نشاط رياضي جماعي', 'رياضة', 'قاعة الألعاب بجامعة بغداد', 33.3152, 44.3661),
            ('ندوةية', 'ثقافي', 'المسرح الوطني', 33.3150, 44.3600),
            ('ورشة برمجة', 'تعليمي', 'معمل الحاسوب - المستنصرية', 33.3250, 44.3950),
        ]
        created = 0
        for name, cat, loc, lat, lng in activities:
            _, was_created = Activity.objects.get_or_create(
                name=name,
                defaults={
                    'description': f'نشاط طلابي — {cat} في {loc}',
                    'category': cat,
                    'available_slots': 60,
                    'location': loc,
                    'latitude': lat,
                    'longitude': lng,
                    'is_active': True,
                },
            )
            created += int(was_created)
        self.stdout.write(f'  student activities: {created} created')
