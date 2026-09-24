import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Get password from environment variable
admin_password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
if not admin_password:
    print("ERROR: DJANGO_SUPERUSER_PASSWORD environment variable is required")
    print("Usage: DJANGO_SUPERUSER_PASSWORD='your-secure-password' python create_admin.py")
    exit(1)

# Check if admin user exists
try:
    admin_user = User.objects.get(username='admin')
    print(f"Admin user exists: {admin_user.username}")
    print(f"Email: {admin_user.email}")
    print(f"Is superuser: {admin_user.is_superuser}")
    print(f"Is staff: {admin_user.is_staff}")

    # Update password from environment variable
    admin_user.set_password(admin_password)
    admin_user.save()
    print("Password updated successfully")

except User.DoesNotExist:
    print("Admin user does not exist. Creating...")
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password=admin_password
    )
    print(f"Admin user created: {admin_user.username}")

print("\nYou can now login with:")
print("Username: admin")
print("Password: [from DJANGO_SUPERUSER_PASSWORD environment variable]")
print("URL: http://127.0.0.1:8000/login/")