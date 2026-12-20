"""تسجيل مشاريع المنصة الحالية في سجل الهوية المركزي.

python manage.py seed_dalal_projects
"""
from django.core.management.base import BaseCommand

from dalal_id.models import Project

PROJECTS = [
    dict(code='properties', name='العقارات', name_en='Properties',
         url_prefix='/', icon='🏠', auth_backend='django'),
    dict(code='gym', name='النادي الرياضي', name_en='IRAQ GYM',
         url_prefix='/gym/', icon='🏋️', auth_backend='django'),
    dict(code='medical', name='النظام الطبي', name_en='Medical',
         url_prefix='/medical/', icon='🏥', auth_backend='django'),
    dict(code='school', name='المدارس', name_en='School',
         url_prefix='/school/', icon='🏫', auth_backend='django'),
    dict(code='schoolx', name='المدارس المتقدمة', name_en='SchoolX',
         url_prefix='/schoolx/', icon='🎓', auth_backend='sx_user_id'),
    dict(code='university_activities', name='الأنشطة الجامعية',
         name_en='University Activities', url_prefix='/university-activities/',
         icon='📚', auth_backend='jwt'),
    dict(code='erp', name='إدارة الموارد', name_en='TOX ERP',
         url_prefix='/erp/', icon='🧾', auth_backend='django'),
    dict(code='fiers', name='منصة المستقبل', name_en='Fiers',
         url_prefix='/fiers/', icon='🌟', auth_backend='django'),
    dict(code='flma', name='الأفلام والمسلسلات', name_en='FLMA',
         url_prefix='/flma/', icon='🎬', auth_backend='jwt'),
    dict(code='cinema', name='السينما', name_en='Cinema',
         url_prefix='/cinema/', icon='🎥', auth_backend='django'),
    dict(code='salons', name='الصالونات', name_en='Salons',
         url_prefix='/salons/', icon='💇', auth_backend='django'),
    dict(code='products', name='المنتجات', name_en='Products',
         url_prefix='/products/', icon='🛍️', auth_backend='django'),
]


class Command(BaseCommand):
    help = 'تسجيل مشاريع المنصة في dalal_id'

    def handle(self, *args, **options):
        created = updated = 0
        for data in PROJECTS:
            obj, was_created = Project.objects.update_or_create(
                code=data['code'], defaults=data)
            created += was_created
            updated += not was_created
        self.stdout.write(self.style.SUCCESS(
            f'projects: {created} created, {updated} updated'))
