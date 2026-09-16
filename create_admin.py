import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Check if admin user exists
try:
    admin_user = User.objects.get(username='admin')
    print(f"Admin user exists: {admin_user.username}")
    print(f"Email: {admin_user.email}")
    print(f"Is superuser: {admin_user.is_superuser}")
    print(f"Is staff: {admin_user.is_staff}")
    
    # Update password to 12345
    admin_user.set_password('12345')
    admin_user.save()
    print("Password updated to: 12345")
    
except User.DoesNotExist:
    print("Admin user does not exist. Creating...")
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='12345'
    )
    print(f"Admin user created: {admin_user.username}")
    print("Password: 12345")

print("\nYou can now login with:")
print("Username: admin")
print("Password: 12345")
print("URL: http://127.0.0.1:8000/login/")