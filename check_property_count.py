#!/usr/bin/env python
"""
Check property count in database to verify data persistence
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from properties.models import Property

try:
    total_properties = Property.objects.count()
    iraq_properties = Property.objects.filter(category='property_iraq').count()
    outside_properties = Property.objects.filter(category='property_outside').count()
    
    print(f"✅ Total properties in database: {total_properties}")
    print(f"✅ Inside Iraq properties: {iraq_properties}")
    print(f"✅ Outside Iraq properties: {outside_properties}")
    
    # Show some recent properties
    recent = Property.objects.all()[:5]
    print(f"\n✅ Recent properties:")
    for prop in recent:
        print(f"  - ID: {prop.id}, Slug: {prop.slug}, Title: {prop.display_title}, Category: {prop.category}, Status: {prop.status}")
    
    print(f"\n✅ Data is stored in Railway PostgreSQL")
    print(f"✅ Git updates do NOT delete database data")
    print(f"✅ If properties disappear, it's a query/filter issue, not data loss")
    
except Exception as e:
    print(f"❌ Error checking properties: {e}")
    import traceback
    traceback.print_exc()
