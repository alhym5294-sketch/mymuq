# URGENT: Railway Database Manual Fix Required

## Current Issue
The Railway deployment is still failing with `relation "properties_broker" does not exist` despite our automatic migration fixes. This requires manual intervention.

## Immediate Solution

### Step 1: Install Railway CLI
If you don't have Railway CLI installed:
```bash
npm install -g @railway/cli
```

### Step 2: Connect to Railway
```bash
railway login
railway connect
```

### Step 3: Manually Apply Migrations
```bash
# Run the fix script
railway run python fix_railway_database.py

# Or directly run migrations
railway run python manage.py migrate
```

### Step 4: Verify Migration Success
```bash
# Check if broker table exists
railway run python manage.py shell -c "
from django.db import connection
cursor = connection.cursor()
cursor.execute('''
    SELECT EXISTS (
        SELECT FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name = 'properties_broker'
    )
''')
print('Broker table exists:', cursor.fetchone()[0])
"
```

### Step 5: Create SuperAdmin Manually
```bash
railway run python create_super_admin.py SuperAdmin your-secure-password
```

## Alternative: Direct SQL Fix (Last Resort)

If migrations continue to fail, you can create the broker table manually:

```bash
# Connect to Railway database
railway db

# Then run this SQL
CREATE TABLE IF NOT EXISTS properties_broker (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES auth_user(id) ON DELETE CASCADE,
    phone VARCHAR(20),
    office_name VARCHAR(200),
    office_id VARCHAR(50),
    governorate VARCHAR(50),
    profile_image VARCHAR(500),
    cover_image VARCHAR(500),
    role VARCHAR(50),
    parent_id INTEGER,
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    slug VARCHAR(200),
    page_display_mode VARCHAR(50),
    subscription_plan_id INTEGER,
    subscription_start_date DATE,
    subscription_end_date DATE,
    commission_rate DECIMAL(5,2),
    commission_type VARCHAR(50),
    fixed_commission DECIMAL(10,2),
    total_commissions DECIMAL(10,2),
    paid_commissions DECIMAL(10,2),
    pending_commissions DECIMAL(10,2),
    sales_count INTEGER DEFAULT 0,
    target_sales INTEGER,
    performance_rating DECIMAL(3,2),
    can_add_properties BOOLEAN DEFAULT TRUE,
    can_edit_properties BOOLEAN DEFAULT TRUE,
    can_delete_properties BOOLEAN DEFAULT TRUE,
    allowed_property_types TEXT,
    remaining_regular_posts INTEGER DEFAULT 0,
    remaining_premium_posts INTEGER DEFAULT 0,
    remaining_publication_days INTEGER DEFAULT 0,
    is_suspended BOOLEAN DEFAULT FALSE,
    suspension_reason TEXT,
    id_card_image VARCHAR(500),
    bio TEXT,
    site_name VARCHAR(200),
    logo VARCHAR(500),
    job_title VARCHAR(200),
    mission TEXT,
    vision TEXT,
    years_of_experience INTEGER,
    clients_count INTEGER DEFAULT 0,
    working_governorates TEXT,
    whatsapp VARCHAR(20),
    telegram VARCHAR(50),
    email VARCHAR(200),
    website VARCHAR(500),
    address TEXT,
    working_hours VARCHAR(200),
    google_maps_url VARCHAR(500),
    services_offered TEXT,
    specialties TEXT,
    facebook VARCHAR(200),
    instagram VARCHAR(200),
    tiktok VARCHAR(200),
    snapchat VARCHAR(200),
    twitter VARCHAR(200),
    youtube VARCHAR(200),
    linkedin VARCHAR(200),
    seo_title VARCHAR(200),
    seo_description TEXT,
    seo_keywords TEXT,
    og_image VARCHAR(500),
    page_color VARCHAR(20),
    button_color VARCHAR(20),
    text_color VARCHAR(20),
    background_color VARCHAR(20),
    font_family VARCHAR(100),
    background_image VARCHAR(500),
    banner_image VARCHAR(500),
    show_phone BOOLEAN DEFAULT TRUE,
    show_email BOOLEAN DEFAULT TRUE,
    show_whatsapp BOOLEAN DEFAULT TRUE,
    show_social_media BOOLEAN DEFAULT TRUE,
    show_address BOOLEAN DEFAULT TRUE,
    show_properties BOOLEAN DEFAULT TRUE,
    show_stats BOOLEAN DEFAULT TRUE,
    show_ratings BOOLEAN DEFAULT TRUE,
    show_working_hours BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Verify After Fix

After applying the fix, test the deployment:

1. Visit: `https://muqq.up.railway.app/login/`
2. Try to login with SuperAdmin credentials
3. Check Railway logs for any remaining errors

## Why Automatic Migrations Failed

The entrypoint.sh changes may not have taken effect yet because:
1. Railway might be using a cached version of the entrypoint
2. The environment variable AUTO_APPLY_MIGRATIONS might not be set
3. There could be a deployment queue delay

## Monitoring

After manual migration, monitor the Railway logs:
- Look for successful migration messages
- Check for any remaining KeyError issues
- Verify the application starts successfully

## Next Steps

Once the database is fixed:
1. Add `AUTO_APPLY_MIGRATIONS=true` to Railway environment variables
2. Add `SUPER_ADMIN_USERNAME` and `SUPER_ADMIN_PASSWORD` 
3. Trigger a new deployment to ensure automatic setup works in future

## Emergency Contacts

If you need help with Railway database issues:
- Railway Discord: https://discord.gg/railway
- Railway Docs: https://docs.railway.app