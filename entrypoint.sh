#!/bin/bash

echo "=== Starting Django Application on Railway ==="
echo "Environment Variables:"
echo "PORT=${PORT:-8000}"
echo "RAILWAY_PUBLIC_DOMAIN=$RAILWAY_PUBLIC_DOMAIN"
echo "ALLOWED_HOSTS=$ALLOWED_HOSTS"
echo "DEBUG=$DEBUG"
echo "DATABASE_URL exists: $(if [ -n "$DATABASE_URL" ]; then echo "YES"; else echo "NO"; fi)"
echo "SECRET_KEY exists: $(if [ -n "$SECRET_KEY" ]; then echo "YES"; else echo "NO"; fi)"
echo ""

# Check media volume mount
echo "=== MEDIA STORAGE CHECK ==="
echo "MEDIA_ROOT: /data/media"
echo "MEDIA Symlink: /app/media"
if [ -d "/data/media" ]; then
    echo "✅ /data/media directory exists"
    echo "   Total files: $(find /data/media -type f 2>/dev/null | wc -l)"
    echo "   Total size: $(du -sh /data/media 2>/dev/null | cut -f1)"
else
    echo "❌ /data/media directory DOES NOT exist"
fi

if [ -L "/app/media" ]; then
    echo "✅ /app/media symlink exists"
    echo "   Points to: $(readlink /app/media)"
else
    echo "❌ /app/media symlink DOES NOT exist"
fi

if [ -d "/app/media" ]; then
    echo "✅ /app/media directory accessible"
    echo "   Total files: $(find /app/media -type f 2>/dev/null | wc -l)"
else
    echo "❌ /app/media directory NOT accessible"
fi

# Create symlink if it doesn't exist
if [ ! -L "/app/media" ] && [ -d "/data/media" ]; then
    echo "Creating symlink from /app/media to /data/media..."
    ln -s /data/media /app/media
    echo "✅ Symlink created"
fi
echo ""

# Check if this is production
if [ "$DEBUG" = "False" ] || [ "$DEBUG" = "false" ] || [ -z "$DEBUG" ]; then
    echo "=== PRODUCTION MODE ==="
    if [ -z "$DATABASE_URL" ]; then
        echo "ERROR: DATABASE_URL is required in production!"
        echo "Set DATABASE_URL in Railway Variables using: \${{Postgres.DATABASE_URL}}"
        exit 1
    fi
    # Use a stable SECRET_KEY for Railway to prevent session invalidation
    if [ -z "$SECRET_KEY" ]; then
        echo "WARNING: SECRET_KEY not set. Using a stable fallback SECRET_KEY for Railway..."
        echo "RECOMMENDATION: Set SECRET_KEY in Railway Variables for stable sessions."
        export SECRET_KEY="dalal-platform-stable-secret-key-2024-railway-production"
        echo "Stable SECRET_KEY set."
    fi
fi

echo "Running Django migrations..."
# SKIP add_missing_columns.py - it recreates tables and deletes data!
# We'll use Django migrations only to preserve existing data
echo "Skipping add_missing_columns.py to prevent data loss during deployments..."
# python add_missing_columns.py || echo "Column addition failed, continuing..."

# Fix BrokerChannel empty slugs to prevent duplicate key errors
echo "Fixing BrokerChannel empty slugs..."
python fix_brokerchannel_slugs.py || echo "BrokerChannel slug fix failed, continuing..."

# Check property count to verify data persistence
echo "Checking property count in database..."
python check_property_count.py || echo "Property count check failed, continuing..."

# Skip create_all_missing_tables.py to prevent data loss during deployments
# It may recreate tables and delete existing property data
echo "Skipping table recreation to preserve existing property data..."

# Use safe migrations without --run-syncdb to prevent data loss
echo "Applying safe migrations to preserve existing data..."
timeout 600 python manage.py migrate --noinput
if [ $? -ne 0 ]; then
    echo "⚠️ WARNING: Migration failed - this may cause schema/code mismatch issues"
    echo "Consider running migrations manually and reviewing the changes"
    # Continue despite migration failure to preserve production data
fi

# Don't exit on migration failure - we'll try to continue anyway
# The app may still work even if some migrations fail

# Create admin user if it doesn't exist
echo "Creating admin user if it doesn't exist..."
python create_admin_railway.py

# Make Suleiman a broker with full permissions
echo "Making Suleiman a broker with full permissions..."
python make_user_broker.py Suleiman || echo "User broker setup failed, continuing..."

echo "Collecting static files..."
python manage.py collectstatic --noinput --clear || echo "Collectstatic failed, continuing..."

echo "Starting Django on port ${PORT:-8000}..."

# Try using gunicorn with Railway's preferred configuration
if command -v gunicorn &> /dev/null; then
    echo "Using gunicorn with optimized configuration for Railway..."
    # Use Railway's recommended worker count: 2 workers, 300s timeout
    exec gunicorn dalal_project.wsgi:application \
        --bind 0.0.0.0:${PORT:-8000} \
        --workers ${GUNICORN_WORKERS:-2} \
        --threads ${GUNICORN_THREADS:-4} \
        --timeout ${GUNICORN_TIMEOUT:-300} \
        --access-logfile - \
        --error-logfile - \
        --log-level info \
        --worker-class gthread
else
    echo "Using Django runserver (gunicorn not available)..."
    exec python manage.py runserver 0.0.0.0:${PORT:-8000}
fi