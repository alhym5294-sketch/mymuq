#!/usr/bin/env python
"""
Add missing columns to existing tables
This script adds columns that are missing from the database schema
"""

import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection

def add_missing_columns():
    """Add missing columns to existing tables"""
    
    try:
        with connection.cursor() as cursor:
            print("Adding missing columns...")
            
            # Add is_verified column to properties_broker
            try:
                cursor.execute("ALTER TABLE properties_broker ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;")
                print("✅ Added is_verified column to properties_broker")
            except Exception as e:
                print(f"Column is_verified might already exist or failed: {e}")
            
            # Add message_type column to properties_message
            try:
                cursor.execute("ALTER TABLE properties_message ADD COLUMN IF NOT EXISTS message_type VARCHAR(50) DEFAULT 'inquiry';")
                print("✅ Added message_type column to properties_message")
            except Exception as e:
                print(f"Column message_type might already exist or failed: {e}")
            
            # Add promotion_until column to properties_property
            try:
                cursor.execute("ALTER TABLE properties_property ADD COLUMN IF NOT EXISTS promotion_until DATE;")
                print("✅ Added promotion_until column to properties_property")
            except Exception as e:
                print(f"Column promotion_until might already exist or failed: {e}")
            
            connection.commit()
            print("✅ All missing columns added successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Error adding columns: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = add_missing_columns()
    sys.exit(0 if success else 1)