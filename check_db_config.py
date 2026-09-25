#!/usr/bin/env python
"""
Check database configuration
"""
import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.conf import settings

print("Database Configuration:")
print("=" * 50)
db_config = settings.DATABASES['default']
print(f"Engine: {db_config['ENGINE']}")
print(f"Name: {db_config['NAME']}")

if 'postgresql' in db_config['ENGINE']:
    print(f"Host: {db_config.get('HOST', 'Not set')}")
    print(f"Port: {db_config.get('PORT', 'Not set')}")
    print(f"User: {db_config.get('USER', 'Not set')}")
elif 'sqlite' in db_config['ENGINE']:
    print(f"Database file: {db_config['NAME']}")
    import os
    if os.path.exists(db_config['NAME']):
        print(f"File exists: Yes")
        file_size = os.path.getsize(db_config['NAME'])
        print(f"File size: {file_size / (1024*1024):.2f} MB")
    else:
        print(f"File exists: No")

print("\nEnvironment Variables:")
print("=" * 50)
print(f"DATABASE_URL: {'SET' if os.getenv('DATABASE_URL') else 'NOT SET'}")
print(f"RAILWAY_POSTGRES_DATABASE_URL: {'SET' if os.getenv('RAILWAY_POSTGRES_DATABASE_URL') else 'NOT SET'}")
print(f"DEBUG: {os.getenv('DEBUG', 'Not set')}")
print(f"RAILWAY_ENVIRONMENT: {'SET' if os.getenv('RAILWAY_ENVIRONMENT') else 'NOT SET'}")
