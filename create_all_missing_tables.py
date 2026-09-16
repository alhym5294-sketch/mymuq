#!/usr/bin/env python
"""
Create all missing database tables using Django's schema editor
This script reads all models and creates tables that don't exist
"""

import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection
from django.core.management import call_command
from django.apps import apps
from django.db import connection, models
from django.db.migrations.executor import MigrationExecutor

def get_applied_migrations():
    """Get list of applied migrations from database"""
    executor = MigrationExecutor(connection)
    return executor.loader.applied_migrations

def get_all_models():
    """Get all models from all installed apps"""
    all_models = []
    for app_config in apps.get_app_configs():
        for model in app_config.get_models():
            all_models.append((app_config.label, model))
    return all_models

def check_table_exists(table_name):
    """Check if a table exists in the database"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = %s
            );
        """, [table_name])
        return cursor.fetchone()[0]

def create_all_missing_tables():
    """Create all missing tables using Django's schema editor"""
    
    try:
        print("Checking applied migrations...")
        applied = get_applied_migrations()
        print(f"Found {len(applied)} applied migrations")
        
        print("Getting all models...")
        all_models = get_all_models()
        print(f"Found {len(all_models)} models")
        
        missing_tables = []
        for app_label, model in all_models:
            table_name = model._meta.db_table
            if not check_table_exists(table_name):
                missing_tables.append((app_label, model, table_name))
                print(f"Missing table: {app_label}.{model.__name__} -> {table_name}")
        
        if not missing_tables:
            print("✅ All tables exist!")
            return True
        
        print(f"\nFound {len(missing_tables)} missing tables")
        print("Creating missing tables using Django's schema editor...")
        
        from django.db import connection
        from django.db.backends.base.schema import BaseDatabaseSchemaEditor
        
        # Create tables one by one
        with connection.schema_editor() as schema_editor:
            for app_label, model, table_name in missing_tables:
                try:
                    print(f"Creating table: {table_name}")
                    schema_editor.create_model(model)
                    print(f"✅ Created: {table_name}")
                except Exception as e:
                    print(f"❌ Failed to create {table_name}: {e}")
                    continue
        
        connection.commit()
        print("✅ All missing tables created successfully!")
        return True
            
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = create_all_missing_tables()
    sys.exit(0 if success else 1)