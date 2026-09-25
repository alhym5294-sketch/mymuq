#!/usr/bin/env python
"""
Quick script to create Super Admin
Usage: python create_super_admin.py <username>
"""

import os
import django
import sys

# إعداد Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth.models import User
from properties.models import Role, UserRole


def create_super_admin(username, password=None):
    """Create Super Admin user or assign permissions"""
    
    # Check if user exists
    try:
        user = User.objects.get(username=username)
        print(f"User '{username}' already exists")
    except User.DoesNotExist:
        print(f"User '{username}' does not exist")
        
        # If password not provided, ask for it
        if password is None:
            print("Do you want to create a new user? (y/n): ", end="")
            choice = input().lower()
            
            if choice == 'y':
                email = input("Email: ")
                password = input("Password: ")
            else:
                print("User creation cancelled")
                return
        else:
            email = f"{username}@example.com"
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        print(f"User '{username}' created successfully")
    
    # Create or get Super Admin role
    role, created = Role.objects.get_or_create(
        name='super_admin',
        defaults={
            'display_name': 'Super Admin',
            'is_active': True,
            'priority': 100,
            'can_access_admin_panel': True,
            'can_manage_users': True,
            'can_manage_brokers': True,
            'can_manage_properties': True,
            'can_approve_content': True,
            'can_view_statistics': True,
            'can_export_data': True,
            'can_manage_settings': True,
            'can_send_notifications': True,
            'can_moderate_users': True,
            'can_issue_warnings': True,
            'can_suspend_users': True,
            'can_delete_users': True,
        }
    )
    
    if created:
        print("Super Admin role created")
    else:
        print("Super Admin role already exists")
    
    # Assign role to user
    user_role, role_created = UserRole.objects.get_or_create(
        user=user,
        role=role,
        defaults={'assigned_by': user}
    )
    
    if role_created:
        print(f"Super Admin role assigned to user '{username}'")
    else:
        print(f"User '{username}' already has Super Admin role")
    
    # Display information
    print(f"\nUser Information:")
    print(f"   Username: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Is Superuser: {user.is_superuser}")
    print(f"   Is Staff: {user.is_staff}")
    print(f"   Role: {role.display_name}")
    
    print(f"\nAccess Links:")
    print(f"   Super Admin Panel: /super-admin/")
    print(f"   Regular Admin Panel: /admin-panel/")
    print(f"   Django Admin: /admin/")
    
    return user


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python create_super_admin.py <username> [password]")
        print("Example: python create_super_admin.py SuperAdmin 12345")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2] if len(sys.argv) > 2 else None
    create_super_admin(username, password)