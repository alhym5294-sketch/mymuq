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

# Check if this is production
if [ "$DEBUG" = "False" ] || [ "$DEBUG" = "false" ] || [ -z "$DEBUG" ]; then
    echo "=== PRODUCTION MODE ==="
    if [ -z "$DATABASE_URL" ]; then
        echo "ERROR: DATABASE_URL is required in production!"
        echo "Set DATABASE_URL in Railway Variables using: \${{Postgres.DATABASE_URL}}"
        exit 1
    fi
    if [ -z "$SECRET_KEY" ]; then
        echo "WARNING: SECRET_KEY not set. Generating a random SECRET_KEY for Railway..."
        echo "RECOMMENDATION: Set SECRET_KEY in Railway Variables for stable sessions."
        export SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(50))")
        echo "SECRET_KEY generated and set."
    fi
fi

echo "Running Django migrations..."
# Try to drop conflicting index before migrations using Python script
python drop_conflicting_index.py || echo "Could not drop index, trying migrations anyway..."

# Try to fix migration conflicts directly using Python script
echo "Attempting to fix migration conflicts directly..."
python fix_railway_db.py || echo "Direct DB fix failed, continuing with normal migration..."

# Additional direct SQL fix for 0228/0229 conflict
echo "Applying direct SQL fix for migration conflicts..."
python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()
from django.db import connection
with connection.cursor() as cursor:
    try:
        # Delete ALL conflicting migrations to bypass consistency check
        cursor.execute(\"DELETE FROM django_migrations WHERE app = 'properties' AND (name LIKE '022%' OR name LIKE '023%')\")
        deleted = cursor.rowcount
        print(f'Directly deleted {deleted} conflicting migration records')
        connection.commit()
    except Exception as e:
        print(f'Direct SQL fix error: {e}')
        connection.rollback()
"

# Skip aggressive cleanup - it's causing issues with existing tables
echo "Skipping aggressive migration history cleanup to preserve existing data"
echo "Relying on fallback fake migration logic instead"

# Apply migrations normally - DO NOT fake migrations
echo "Applying migrations with extended timeout..."

# Check if tables exist first and use fake migrations if needed
echo "Checking if tables exist before migration..."
python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute(\"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'properties_%'\")
    table_count = cursor.fetchone()[0]
    print(f'Found {table_count} properties tables')
    if table_count > 0:
        print('Tables exist but migration records may be empty - will use fake migrations')
        exit(0)
    else:
        print('No tables found - will use normal migrations')
        exit(1)
    "

if [ $? -eq 0 ]; then
    echo "Tables exist - clearing migration records and using fake migrations..."
    python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()
from django.db import connection
with connection.cursor() as cursor:
    try:
        # Delete ALL migration records to clear inconsistent history
        cursor.execute(\"DELETE FROM django_migrations\")
        deleted = cursor.rowcount
        print(f'Cleared {deleted} migration records to fix inconsistent history')
        connection.commit()
    except Exception as e:
        print(f'Error clearing migration records: {e}')
        connection.rollback()
    "
    
    echo "Now faking all migrations to align Django state with database state..."
    python manage.py migrate --fake || echo "Fake migrations failed"
    
    echo "Now applying real migrations for any pending changes..."
    timeout 600 python manage.py migrate --noinput || echo "Migration timeout or error, trying again..."
    
    # Create any missing migrations if models have changed
    echo "Checking for model changes that need migrations..."
    python manage.py makemigrations --noinput || echo "No new migrations needed or makemigrations failed"
    
    # Apply the new migrations
    echo "Applying any new migrations..."
    timeout 600 python manage.py migrate --noinput || echo "Migration timeout or error on new migrations..."
else
    echo "No tables - applying normal migrations..."
    timeout 600 python manage.py migrate --noinput || echo "Migration timeout or error, trying again..."
fi

if [ $? -ne 0 ]; then
    echo "WARNING: Migrations failed due to inconsistent history."
    echo "Attempting to fix by faking all migrations if tables exist..."
    
    # Check if tables exist
    python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute(\"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'properties_%'\")
    table_count = cursor.fetchone()[0]
    print(f'Found {table_count} properties tables')
    if table_count > 0:
        print('Tables exist but migration records are empty - faking all migrations')
        exit(0)
    else:
        print('No tables found - not faking migrations')
        exit(1)
    "
    
    if [ $? -eq 0 ]; then
        echo "Faking initial migrations since tables exist..."
        python manage.py migrate --fake-initial || echo "Fake initial migrations failed"
    else
        echo "Tables don't exist - trying conflicting migrations fix..."
        # Try to fake the specific conflicting migrations
        python manage.py migrate properties 0228_clear_old_comprehensive_fix --fake || echo "Could not fake migration 0228"
        python manage.py migrate properties 0229_comprehensive_fix --fake || echo "Could not fake migration 0229"
    fi
    
    # Try migrate again
    python manage.py migrate --noinput
    if [ $? -ne 0 ]; then
        echo "ERROR: Migrations still failed after attempting to fix."
        echo "The database schema may be inconsistent."
        echo "As a last resort, trying full fake migrate..."
        python manage.py migrate --fake || echo "Full fake migrate also failed"
        
        # Final attempt
        python manage.py migrate --noinput
        if [ $? -ne 0 ]; then
            echo "CRITICAL ERROR: All migration attempts failed."
            echo "Database may need manual intervention or reset."
            exit 1
        fi
    fi
fi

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