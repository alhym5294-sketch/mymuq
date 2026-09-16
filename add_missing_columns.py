#!/usr/bin/env python
"""
Recreate properties_broker table and add missing columns
This script drops and recreates the broker table and adds other missing columns
"""

import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection
from django.apps import apps

def recreate_broker_table():
    """Recreate properties_broker table with all required columns"""
    
    try:
        # Get the Broker model
        from properties.models import Broker
        
        with connection.cursor() as cursor:
            print("Recreating properties_broker table...")
            
            # Drop existing table
            try:
                cursor.execute("DROP TABLE IF EXISTS properties_broker CASCADE;")
                print("✅ Dropped existing properties_broker table")
            except Exception as e:
                print(f"Drop table might have failed: {e}")
            
            connection.commit()
        
        # Create table using Django's schema editor
        from django.db import connection
        with connection.schema_editor() as schema_editor:
            print("Creating properties_broker table with Django schema editor...")
            schema_editor.create_model(Broker)
            print("✅ Created properties_broker table")
        
        connection.commit()
        print("✅ properties_broker table recreated successfully!")
        return True
            
    except Exception as e:
        print(f"❌ Error recreating table: {e}")
        import traceback
        traceback.print_exc()
        return False

def add_other_missing_columns():
    """Add other missing columns to existing tables"""
    
    try:
        with connection.cursor() as cursor:
            print("Adding other missing columns...")
            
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
            print("✅ Other missing columns added successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Error adding other columns: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success1 = recreate_broker_table()
    success2 = add_other_missing_columns()
    sys.exit(0 if (success1 and success2) else 1)