from django.core.management.base import BaseCommand
from properties.models import Platform, AdminPanel, Office, PlatformUser
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = 'Create a demo platform with office and admin user'

    def handle(self, *args, **options):
        User = get_user_model()

        # Create a demo platform
        platform = Platform.objects.create(
            name='Al Ameen Real Estate',
            slug='al-ameen-demo',
            description='Real estate office specializing in buying and selling properties',
            status='active',
            contact_email='info@alameen.com',
            contact_phone='07700000000',
            owner_name='Ahmed Mohammed',
            owner_phone='07700000000',
            owner_email='ahmed@alameen.com',
            owner_address='Baghdad, Karrada',
            company_name='Al Ameen Real Estate Company'
        )

        # Create admin user
        admin_user = User.objects.create_user(
            username='alameen_demo',
            email='ahmed@alameen.com',
            password='admin123',
            first_name='Ahmed',
            is_staff=True,
            is_active=True
        )

        # Link user to platform
        PlatformUser.objects.create(
            platform=platform,
            user=admin_user,
            role='admin',
            is_active=True
        )

        # Create admin panel
        AdminPanel.objects.create(
            platform=platform,
            name=f'Admin Panel for {platform.name}',
            slug='al-ameen-demo',
            panel_type='main',
            status='active',
            can_manage_users=True,
            can_manage_properties=True,
            can_manage_brokers=True,
            can_view_analytics=True,
            can_manage_settings=True,
            can_approve_content=True,
            can_send_notifications=True
        )

        # Create office
        Office.objects.create(
            name=platform.name,
            owner=admin_user,
            phone='07700000000',
            address='Baghdad, Karrada, 14 Ramadan Street',
            governorate='Baghdad',
            search_number='AMEEN001',
            short_link='al-ameen-demo',
            description=platform.description,
            is_active=True,
            platform=platform
        )

        self.stdout.write(self.style.SUCCESS('Platform created: {}'.format(platform.name)))
        self.stdout.write(self.style.SUCCESS('User created: {}'.format(admin_user.username)))
        self.stdout.write(self.style.SUCCESS('Office created: {}'.format(platform.name)))
        self.stdout.write(self.style.SUCCESS('Platform URL: /platform/{}/'.format(platform.slug)))
        self.stdout.write(self.style.SUCCESS('Login: {} / admin123'.format(admin_user.username)))
