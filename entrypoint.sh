#!/bin/bash
set -euo pipefail

echo "Starting Django on Railway (port ${PORT:-8000})"

if [ "${DEBUG:-False}" = "False" ] || [ "${DEBUG:-false}" = "false" ] || [ -z "${DEBUG:-}" ]; then
    [ -n "${DATABASE_URL:-}" ] || { echo "ERROR: DATABASE_URL is required in production."; exit 1; }
    [ -n "${SECRET_KEY:-}" ] || { echo "ERROR: SECRET_KEY is required in production."; exit 1; }
    [ -n "${ALLOWED_HOSTS:-}" ] || { echo "ERROR: ALLOWED_HOSTS is required in production."; exit 1; }
fi

mkdir -p /data/media /data/backups

if [ "${DATABASE_BACKUP_ON_DEPLOY:-true}" = "true" ]; then
    backup_file="/data/backups/pre-deploy-$(date +%Y%m%d-%H%M%S).dump"
    echo "Creating PostgreSQL backup before migrations..."
    pg_dump --format=custom --no-owner --file="$backup_file" "$DATABASE_URL"
fi

echo "Applying guarded migrations..."
timeout 600 python manage.py safe_migrate

echo "Collecting static files..."
python manage.py collectstatic --noinput

exec gunicorn dalal_project.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${GUNICORN_WORKERS:-2}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-300}" \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    --worker-class gthread
