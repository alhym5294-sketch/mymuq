#!/usr/bin/env python
"""
Create admin user for Railway deployment
Username: admin
Password: 12345
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

try:
    admin_user = User.objects.get(username='admin')
    print('Admin user already exists, updating password...')
    admin_user.set_password('12345')
    admin_user.save()
    print('Admin password updated successfully')
except User.DoesNotExist:
    print('Creating admin user...')
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@dalal.iq',
        password='12345'
    )
    print('Admin user created successfully')

print('You can now login with:')
print('Username: admin')
print('Password: 12345')
