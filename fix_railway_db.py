#!/usr/bin/env python
"""
Direct database fix script for Railway migration conflicts
This script directly manipulates the database to fix inconsistent migration history
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection

def fix_migration_conflict():
    """Fix inconsistent migration history by directly manipulating database"""
    
    if connection.vendor != 'postgresql':
        print("This script only works with PostgreSQL")
        return False
    
    with connection.cursor() as cursor:
        try:
            # Check current migration state
            cursor.execute("""
                SELECT name FROM django_migrations 
                WHERE app = 'properties' 
                ORDER BY name;
            """)
            current_migrations = [row[0] for row in cursor.fetchall()]
            print(f"Current migrations: {current_migrations}")
            
            # Remove ALL conflicting migration records (22xx and 23xx series)
            cursor.execute("""
                DELETE FROM django_migrations 
                WHERE app = 'properties' 
                AND (name LIKE '022%' OR name LIKE '023%');
            """)
            deleted_count = cursor.rowcount
            print(f"Deleted {deleted_count} conflicting migration records (22xx and 23xx series)")
            
            # Verify the fix
            cursor.execute("""
                SELECT name FROM django_migrations 
                WHERE app = 'properties' 
                ORDER BY name;
            """)
            new_migrations = [row[0] for row in cursor.fetchall()]
            print(f"Updated migrations: {new_migrations}")
            
            connection.commit()
            print("✅ Migration conflict fixed successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Error fixing migration conflict: {e}")
            connection.rollback()
            return False

if __name__ == "__main__":
    success = fix_migration_conflict()
    exit(0 if success else 1)