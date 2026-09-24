#!/usr/bin/env python
"""
Create admin user for Railway deployment
Username: admin
Password: from DJANGO_SUPERUSER_PASSWORD environment variable
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Get password from environment variable
admin_password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
if not admin_password:
    print('ERROR: DJANGO_SUPERUSER_PASSWORD environment variable is required')
    print('Usage: DJANGO_SUPERUSER_PASSWORD=\'your-secure-password\' python create_admin_railway.py')
    exit(1)

try:
    admin_user = User.objects.get(username='admin')
    print('Admin user already exists, updating password...')
    admin_user.set_password(admin_password)
    admin_user.save()
    print('Admin password updated successfully')
except User.DoesNotExist:
    print('Creating admin user...')
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@dalal.iq',
        password=admin_password
    )
    print('Admin user created successfully')

print('You can now login with:')
print('Username: admin')
print('Password: [from DJANGO_SUPERUSER_PASSWORD environment variable]')
