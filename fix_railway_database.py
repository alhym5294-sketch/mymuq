#!/usr/bin/env python
"""
Script to manually fix Railway database by applying migrations
This should be run via Railway CLI: railway run python fix_railway_database.py
"""
import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

print("=" * 60)
print("RAILWAY DATABASE FIX SCRIPT")
print("=" * 60)

# Check current database
print("\n1. Checking database configuration...")
from django.conf import settings
db_config = settings.DATABASES['default']
print(f"   Engine: {db_config['ENGINE']}")
print(f"   Name: {db_config['NAME']}")

# Check if broker table exists
print("\n2. Checking if properties_broker table exists...")
with connection.cursor() as cursor:
    if 'postgresql' in db_config['ENGINE']:
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'properties_broker'
            )
        """)
        table_exists = cursor.fetchone()[0]
    else:
        # SQLite check
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='properties_broker'
        """)
        table_exists = cursor.fetchone() is not None
    
    if table_exists:
        print("   ✓ properties_broker table exists")
    else:
        print("   ✗ properties_broker table does NOT exist")
        print("   This is the cause of the KeyError!")

# Check migration status
print("\n3. Checking migration status...")
try:
    call_command('showmigrations', '--plan', verbosity=0)
    print("   Migration plan displayed above")
except Exception as e:
    print(f"   Error checking migrations: {e}")

# Apply migrations
print("\n4. Applying all pending migrations...")
try:
    call_command('migrate', '--noinput', verbosity=2)
    print("   ✓ Migrations applied successfully")
except Exception as e:
    print(f"   ✗ Migration failed: {e}")
    print("   This might be due to schema conflicts or missing dependencies")

# Verify broker table after migration
print("\n5. Verifying broker table after migration...")
with connection.cursor() as cursor:
    if 'postgresql' in db_config['ENGINE']:
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'properties_broker'
            )
        """)
        table_exists = cursor.fetchone()[0]
    else:
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='properties_broker'
        """)
        table_exists = cursor.fetchone() is not None
    
    if table_exists:
        print("   ✓ properties_broker table now exists!")
    else:
        print("   ✗ properties_broker table still does NOT exist")
        print("   MANUAL INTERVENTION REQUIRED")

print("\n" + "=" * 60)
print("FIX SCRIPT COMPLETED")
print("=" * 60)
print("\nIf the broker table still doesn't exist, you may need to:")
print("1. Check for migration conflicts")
print("2. Manually inspect the database schema")
print("3. Consider resetting the database (WARNING: data loss)")
