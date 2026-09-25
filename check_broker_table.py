#!/usr/bin/env python
"""
Check if the broker table exists in the database
"""
import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.db import connection
from django.core.management import call_command

# Check if the table exists
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name='properties_broker'
    """)
    result = cursor.fetchone()
    
    if result:
        print(f"Table 'properties_broker' exists")
    else:
        print(f"Table 'properties_broker' does NOT exist")
        
    # List all tables
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' ORDER BY name
    """)
    tables = cursor.fetchall()
    print(f"\nAll tables in database:")
    for table in tables:
        print(f"   - {table[0]}")
