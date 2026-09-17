#!/usr/bin/env python
"""
Fix BrokerChannel records with empty slugs
This script updates all BrokerChannel records that have empty slugs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from properties.models import BrokerChannel
from django.utils.text import slugify
import random
import string

def fix_brokerchannel_slugs():
    """Fix all BrokerChannel records with empty slugs"""
    
    try:
        # Find all channels with empty slugs
        empty_slug_channels = BrokerChannel.objects.filter(slug__isnull=True) | BrokerChannel.objects.filter(slug='')
        
        print(f"Found {empty_slug_channels.count()} channels with empty slugs")
        
        updated_count = 0
        for channel in empty_slug_channels:
            # Generate unique slug
            base_slug = slugify(channel.name)
            if not base_slug:
                base_slug = 'channel'
            
            # Add random suffix to ensure uniqueness
            random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
            unique_slug = f"{base_slug}-{random_suffix}"
            
            # Check if slug already exists
            while BrokerChannel.objects.filter(slug=unique_slug).exists():
                random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
                unique_slug = f"{base_slug}-{random_suffix}"
            
            # Update the channel
            channel.slug = unique_slug
            channel.save(update_fields=['slug'])
            updated_count += 1
            print(f"✅ Updated channel {channel.id}: {channel.name} -> {unique_slug}")
        
        print(f"\n✅ Successfully updated {updated_count} channels")
        return True
        
    except Exception as e:
        print(f"❌ Error fixing broker channel slugs: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = fix_brokerchannel_slugs()
    exit(0 if success else 1)
