import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from products.models import Store
from accounts.models import User

# Get all valid user IDs
valid_user_ids = set(User.objects.values_list('id', flat=True))
print(f'Valid user IDs: {len(valid_user_ids)}')

# Find stores with invalid owner IDs
invalid_stores = Store.objects.exclude(owner_id__in=valid_user_ids)
print(f'Found {invalid_stores.count()} stores with invalid owner IDs')

if invalid_stores.exists():
    for store in invalid_stores:
        print(f'  - {store.name} (ID: {store.id}, owner_id: {store.owner_id})')

    # Delete them
    deleted_count = invalid_stores.delete()[0]
    print(f'Deleted {deleted_count} invalid stores')
else:
    print('No invalid stores found')

print('\nDone!')
