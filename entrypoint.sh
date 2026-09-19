#!/bin/bash
set -euo pipefail

echo "Starting Django on Railway (port ${PORT:-8000})"

# --- Validate required environment variables in production ---
if [ "${DEBUG:-False}" = "False" ] || [ "${DEBUG:-false}" = "false" ] || [ -z "${DEBUG:-}" ]; then
    [ -n "${DATABASE_URL:-}" ] || { echo "ERROR: DATABASE_URL is required in production."; exit 1; }
    [ -n "${SECRET_KEY:-}" ] || { echo "ERROR: SECRET_KEY is required in production."; exit 1; }
    [ -n "${ALLOWED_HOSTS:-}" ] || { echo "ERROR: ALLOWED_HOSTS is required in production."; exit 1; }
fi

mkdir -p /data/media /data/backups

# --- Optional: PostgreSQL backup before migrations ---
# Failures here are non-fatal; we warn and continue to avoid blocking deploys.
if [ "${DATABASE_BACKUP_ON_DEPLOY:-true}" = "true" ] \
   && [ -n "${DATABASE_URL:-}" ] \
   && command -v pg_dump &>/dev/null; then
    backup_file="/data/backups/pre-deploy-$(date +%Y%m%d-%H%M%S).dump"
    echo "Creating PostgreSQL backup before migrations..."
    pg_dump --format=custom --no-owner --file="$backup_file" "$DATABASE_URL" \
        && echo "Backup saved to $backup_file" \
        || echo "WARNING: Backup failed — continuing deploy without backup."
else
    echo "Skipping pre-deploy backup (disabled or pg_dump not available)."
fi

# --- Apply migrations ---
echo "Applying guarded migrations..."
timeout 600 python manage.py safe_migrate

# --- Collect static files ---
echo "Collecting static files..."
python manage.py collectstatic --noinput

# --- Create/update superuser from environment variables ---
# Set DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL, DJANGO_SUPERUSER_PASSWORD
# to control the default admin account at deploy time.
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    echo "Ensuring superuser '${DJANGO_SUPERUSER_USERNAME}' exists..."
    python manage.py shell -c "
import os, django
from django.contrib.auth import get_user_model
User = get_user_model()
username = os.environ['DJANGO_SUPERUSER_USERNAME']
email    = os.environ.get('DJANGO_SUPERUSER_EMAIL', '')
password = os.environ['DJANGO_SUPERUSER_PASSWORD']
user, created = User.objects.get_or_create(username=username, defaults={'email': email})
if created:
    user.set_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.save()
    print(f'Superuser {username!r} created.')
else:
    # Always update password & flags on each deploy so env var changes take effect
    user.set_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.save()
    print(f'Superuser {username!r} updated.')
" || echo "WARNING: Superuser setup failed — continuing."
fi

# --- Start Gunicorn ---
exec gunicorn dalal_project.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${GUNICORN_WORKERS:-2}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-300}" \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    --worker-class gthread
