#!/usr/bin/env python
"""
Make a user a broker by creating a broker profile
This script converts a regular user to a broker with full permissions
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth.models import User
from properties.models import Broker

def make_user_broker(username):
    """Convert a user to a broker"""
    try:
        user = User.objects.get(username=username)
        print(f"Found user: {user.username}")
        
        # Check if user already has a broker profile
        if hasattr(user, 'broker'):
            print(f"User already has a broker profile")
            broker = user.broker
            print(f"Current role: {broker.get_role_display()}")
        else:
            # Create broker profile
            broker = Broker.objects.create(
                user=user,
                role='main',  # Make them a main broker
                office_name=f'مكتب {user.username}',
                phone=getattr(user, 'phone', ''),
                is_active=True,
                is_verified=True
            )
            print(f"Created broker profile for {user.username}")
            print(f"Role: {broker.get_role_display()}")
        
        # Make user a staff member if needed
        if not user.is_staff:
            user.is_staff = True
            user.save()
            print(f"Made {user.username} a staff member")
        
        # Make user superuser if needed for full access
        if not user.is_superuser:
            user.is_superuser = True
            user.save()
            print(f"Made {user.username} a superuser")
        
        print(f"\nSuccess! {user.username} is now a broker with full permissions")
        print(f"Username: {user.username}")
        print(f"Broker role: {broker.get_role_display()}")
        print(f"Is staff: {user.is_staff}")
        print(f"Is superuser: {user.is_superuser}")
        
        return True
        
    except User.DoesNotExist:
        print(f"User '{username}' not found")
        return False
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    import sys
    
    # Get username from command line or use default
    username = sys.argv[1] if len(sys.argv) > 1 else 'Suleiman'
    
    print(f"=== Making user '{username}' a broker ===\n")
    make_user_broker(username)