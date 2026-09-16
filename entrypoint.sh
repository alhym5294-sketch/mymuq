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
# Run normal migrations since database has been reset
echo "Applying normal migrations to fresh database..."
timeout 600 python manage.py migrate --noinput || echo "Migration failed"

if [ $? -ne 0 ]; then
    echo "ERROR: Migrations failed."
    echo "Database may need manual intervention."
    exit 1
fi

# Create admin user if it doesn't exist
echo "Creating admin user if it doesn't exist..."
python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
try:
    admin_user = User.objects.get(username='admin')
    print('Admin user already exists')
except User.DoesNotExist:
    print('Creating admin user...')
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@dalal.iq',
        password='12345'
    )
    print('Admin user created successfully')
"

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