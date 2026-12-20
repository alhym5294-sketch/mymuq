#!/usr/bin/env python
import os
import sys
import django

# Set up Django
sys.path.insert(0, r'E:\vv)\moq-main (3)\moq-main')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

try:
    # Try to get existing user
    user = User.objects.get(username='muqe')
    user.set_password('12345')
    user.is_superuser = True
    user.is_staff = True
    user.save()
    print("SUCCESS: User muqe updated")
    print(f"Username: muqe")
    print(f"Password: 12345")
    print(f"Is Superuser: {user.is_superuser}")
    print(f"Is Staff: {user.is_staff}")
except User.DoesNotExist:
    # Create new superuser
    user = User.objects.create_superuser(
        username='muqe',
        email='muqe@dalal.iq',
        password='12345'
    )
    print("SUCCESS: Superuser muqe created")
    print(f"Username: muqe")
    print(f"Password: 12345")
    print(f"Is Superuser: {user.is_superuser}")
    print(f"Is Staff: {user.is_staff}")
except Exception as e:
    print(f"ERROR: {e}")
