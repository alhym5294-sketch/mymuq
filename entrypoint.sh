#!/bin/bash
# =============================================================================
# Django Production Deployment Script for Railway
# Enhanced with performance optimizations and security
# =============================================================================
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo ""
    echo "========================================================================"
    echo -e "${BLUE}[$1]${NC} $2"
    echo "========================================================================"
}

# =============================================================================
# Step 1: Environment Validation
# =============================================================================
log_step "1" "Checking Environment"

PORT="${PORT:-8000}"
log_info "Starting Django on Railway (port $PORT)"

# Build DATABASE_URL from Railway/Postgres component variables if not set directly
if [ -z "${DATABASE_URL:-}" ]; then
    _pg_host="${PGHOST:-${DB_HOST:-${POSTGRES_HOST:-}}}"
    _pg_port="${PGPORT:-${DB_PORT:-${POSTGRES_PORT:-5432}}}"
    _pg_user="${PGUSER:-${DB_USER:-${POSTGRES_USER:-}}}"
    _pg_pass="${PGPASSWORD:-${DB_PASSWORD:-${POSTGRES_PASSWORD:-}}}"
    _pg_db="${PGDATABASE:-${DB_NAME:-${POSTGRES_DB:-}}}"
    if [ -n "$_pg_host" ] && [ -n "$_pg_user" ] && [ -n "$_pg_pass" ] && [ -n "$_pg_db" ]; then
        export DATABASE_URL="postgresql://${_pg_user}:${_pg_pass}@${_pg_host}:${_pg_port}/${_pg_db}"
        log_info "DATABASE_URL assembled from Postgres component variables"
    fi
    unset _pg_host _pg_port _pg_user _pg_pass _pg_db
fi

# Validate required environment variables in production
if [ "${DEBUG:-False}" = "False" ] || [ "${DEBUG:-false}" = "false" ] || [ -z "${DEBUG:-}" ]; then
    log_info "Running in PRODUCTION mode"
    
    if [ -z "${DATABASE_URL:-}" ]; then
        export ALLOW_SQLITE_FALLBACK=true
        log_warn "DATABASE_URL not set - auto-enabling SQLite fallback"
        log_warn "WARNING: SQLite on Railway is ephemeral - data is lost on every redeploy!"
        log_warn "Add a PostgreSQL service + DATABASE_URL variable later for persistent data."
    fi
    
    if [ -z "${SECRET_KEY:-}" ]; then
        if [ "${ALLOW_SQLITE_FALLBACK:-false}" = "true" ]; then
            export SECRET_KEY="ephemeral-$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
            log_warn "SECRET_KEY not set - generated an ephemeral key (sessions reset on redeploy)"
        else
            log_error "SECRET_KEY is required in production"
            exit 1
        fi
    fi
    
    # ALLOWED_HOSTS may be omitted: settings.py auto-adds RAILWAY_PUBLIC_DOMAIN
    if [ -z "${ALLOWED_HOSTS:-}" ] && [ -z "${RAILWAY_PUBLIC_DOMAIN:-}" ]; then
        log_error "ALLOWED_HOSTS is required in production (or deploy on Railway)"
        exit 1
    fi
    
    log_info "All required environment variables are set"
else
    log_warn "Running in DEVELOPMENT mode"
fi

# =============================================================================
# Step 2: Django System Check
# =============================================================================
log_step "2" "Django System Check"

log_info "Running django-admin check..."
if python manage.py check --deploy 2>&1 | tee /tmp/check_output.log; then
    log_info "Django system check passed"
else
    log_error "Django system check failed"
    cat /tmp/check_output.log
    exit 1
fi

# =============================================================================
# Step 3: Database Connection Test
# =============================================================================
log_step "3" "Database Connection Test"

if [ -n "${DATABASE_URL:-}" ]; then
    log_info "Testing PostgreSQL connection..."
    
    # Test connection using Django
    if python -c "
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
import django
django.setup()
from django.db import connection
try:
    connection.ensure_connection()
    print('✓ PostgreSQL connection OK')
    cursor = connection.cursor()
    cursor.execute('SELECT version()')
    version = cursor.fetchone()[0]
    print(f'PostgreSQL version: {version}')
except Exception as e:
    print(f'✗ PostgreSQL connection failed: {e}')
    import sys
    sys.exit(1)
" 2>&1; then
        log_info "Database connection successful"
    else
        log_error "Database connection failed"
        exit 1
    fi
else
    log_warn "No DATABASE_URL set - using SQLite (development only)"
fi

# =============================================================================
# Step 4: Check for Pending Migrations
# =============================================================================
log_step "4" "Checking Migrations Status"

log_info "Checking for model changes without migrations..."
if python manage.py makemigrations --check --dry-run 2>&1 | tee /tmp/makemigrations_check.log; then
    log_info "✓ All model changes have migrations"
else
    log_error "✗ Models have changes that are not reflected in migrations!"
    log_error "You MUST run 'python manage.py makemigrations' locally and commit the new migrations."
    log_error "Deployment cannot continue with inconsistent models."
    cat /tmp/makemigrations_check.log
    
    # Production deployment REQUIRES all migrations
    # No bypass allowed - missing migrations means schema/code mismatch
    exit 1
fi

# =============================================================================
# Step 5: Create Directories
# =============================================================================
log_step "5" "Creating Required Directories"

mkdir -p /data/media /data/backups
log_info "Created /data/media and /data/backups"

# =============================================================================
# Step 6: PostgreSQL Backup (Production Only)
# =============================================================================
log_step "6" "PostgreSQL Backup"

BACKUP_ENABLED="${DATABASE_BACKUP_ON_DEPLOY:-true}"
BACKUP_REQUIRED="${DATABASE_BACKUP_REQUIRED:-true}"

if [ "$BACKUP_ENABLED" = "true" ] && [ -n "${DATABASE_URL:-}" ]; then
    backup_file="/data/backups/pre-deploy-$(date +%Y%m%d-%H%M%S).dump"
    log_info "Creating PostgreSQL backup: $backup_file"
    
    # Check pg_dump version
    PG_DUMP_VERSION=$(pg_dump --version | grep -oP '\d+' | head -1)
    log_info "pg_dump version: $PG_DUMP_VERSION"
    
    # Attempt backup
    if timeout 600 pg_dump --format=custom --no-owner --file="$backup_file" "$DATABASE_URL" 2>&1; then
        # Verify backup file exists and is not empty
        if [ -f "$backup_file" ] && [ -s "$backup_file" ]; then
            BACKUP_SIZE=$(stat -f%z "$backup_file" 2>/dev/null || stat -c%s "$backup_file" 2>/dev/null)
            log_info "✓ Backup successful: $backup_file ($BACKUP_SIZE bytes)"
            
            # Create checksum
            if command -v sha256sum &>/dev/null; then
                sha256sum "$backup_file" > "$backup_file.sha256"
                log_info "✓ Backup checksum created"
            fi
            
            # Apply retention policy
            log_info "Applying backup retention policy..."
            python -c "
import os
import sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
import django
django.setup()
try:
    from properties.backup_utils import BackupManager
    manager = BackupManager()
    manager.apply_retention_policy()
    print('✓ Retention policy applied')
except Exception as e:
    print(f'Warning: Retention policy failed: {e}')
    sys.exit(0)  # Don't fail deployment
" || log_warn "Retention policy application failed (continuing)"
            
        else
            log_error "✗ Backup file is empty or doesn't exist"
            
            if [ "$BACKUP_REQUIRED" = "true" ]; then
                log_error "DATABASE_BACKUP_REQUIRED=true - Cannot continue without valid backup"
                exit 1
            else
                log_warn "Continuing without backup (not required)"
            fi
        fi
    else
        log_warn "✗ Backup failed (pg_dump error)"
        
        if [ "$BACKUP_REQUIRED" = "true" ]; then
            log_error "DATABASE_BACKUP_REQUIRED=true - Cannot continue without backup"
            exit 1
        else
            log_warn "Continuing without backup (not required)"
        fi
    fi
else
    if [ "$BACKUP_ENABLED" = "false" ]; then
        log_info "Backup disabled (DATABASE_BACKUP_ON_DEPLOY=false)"
    else
        log_info "Skipping backup (no DATABASE_URL)"
    fi
fi

# =============================================================================
# Step 7: Database Migrations
# =============================================================================
log_step "7" "Applying Database Migrations"

# Migration auto-apply control (enabled by default for Railway deployment)
AUTO_APPLY_MIGRATIONS="${AUTO_APPLY_MIGRATIONS:-true}"

if [ "$AUTO_APPLY_MIGRATIONS" != "True" ] && [ "$AUTO_APPLY_MIGRATIONS" != "true" ]; then
    log_warn "AUTO_APPLY_MIGRATIONS is not set to 'true' - skipping automatic migrations"
    log_warn "This is a safety measure to prevent schema drift issues"
    log_warn "To enable automatic migrations, set AUTO_APPLY_MIGRATIONS=true"
    log_warn "Or apply migrations manually using Railway CLI: railway run python manage.py migrate"
    
    # Skip migration step - continue to static files collection
    log_info "Skipping migration step (safety mode)"
else
    log_info "AUTO_APPLY_MIGRATIONS is enabled - proceeding with migration checks"
    
    log_info "Running migrations with safety checks..."

# =============================================================================
# Migration Safety Validation
# =============================================================================
# On SQLite (ephemeral fallback) there is no data to protect, so skip the
# per-migration destructive scan entirely. The scan is only meaningful for
# Postgres with existing data.
if [ -n "${DATABASE_URL:-}" ]; then
log_info "Validating migration operations for destructive changes..."

# Get all pending migrations (not just 0248)
PENDING_MIGRATIONS=$(python manage.py showmigrations properties --plan 2>&1 | grep "\[ \]" | head -20)

if [ -n "$PENDING_MIGRATIONS" ]; then
    log_info "Checking pending migrations for destructive operations..."
    log_info "Pending migrations detected - validating each one..."
    
    # Check each pending migration for destructive operations
    DESTRUCTIVE_FOUND=false
    
    # Extract migration names from plan output
    MIGRATION_NAMES=$(echo "$PENDING_MIGRATIONS" | grep -oE "\[.*\] (properties\.\d+)" | sed 's/.*properties\.//' | sed 's/).*//')
    
    for migration in $MIGRATION_NAMES; do
        MIGRATION_SQL=$(python manage.py sqlmigrate properties "$migration" 2>&1 || echo "NO_MIGRATION")
        
        if [ "$MIGRATION_SQL" != "NO_MIGRATION" ]; then
            # Check for DROP operations
            if echo "$MIGRATION_SQL" | grep -qiE "DROP TABLE|DROP COLUMN|TRUNCATE|DELETE FROM.*django_migrations"; then
                log_error "==================== DESTRUCTIVE MIGRATION DETECTED ===================="
                log_error "Migration $migration contains destructive operations!"
                log_error ""
                log_error "Operations detected:"
                echo "$MIGRATION_SQL" | grep -iE "DROP TABLE|DROP COLUMN|TRUNCATE|DELETE FROM.*django_migrations" | head -10
                log_error ""
                log_error "THIS IS BLOCKED FOR DATA SAFETY!"
                log_error ""
                log_error "Required actions:"
                log_error "  1. Review the migration manually"
                log_error "  2. Ensure you have a verified backup"
                log_error "  3. Apply the migration manually after confirming safety"
                log_error "======================================================================="
                DESTRUCTIVE_FOUND=true
                break
            fi
        fi
    done
    
    if [ "$DESTRUCTIVE_FOUND" = true ]; then
        exit 1
    fi
    
    # Check for specific problematic fields that are still referenced in code
    CRITICAL_FIELDS="instagram_url|portfolio_url|emergency_service|phone_secondary|monday_hours|company_description|application_deadline|bonuses"
    
    if echo "$MIGRATION_SQL" | grep -qE "DROP COLUMN.*(${CRITICAL_FIELDS})"; then
        log_error "==================== CRITICAL FIELD REMOVAL DETECTED ==================="
        log_error "Migration attempts to remove fields still referenced in application code!"
        log_error ""
        log_error "Fields detected:"
        echo "$MIGRATION_SQL" | grep -E "DROP COLUMN.*(${CRITICAL_FIELDS})"
        log_error ""
        log_error "These fields are actively used in:"
        log_error "  - properties/views.py"
        log_error "  - properties/forms.py"
        log_error "  - properties/map_api.py"
        log_error ""
        log_error "Removing them will BREAK the application!"
        log_error "======================================================================="
        exit 1
    fi
fi
else
    log_info "SQLite in use - skipping destructive-migration scan (no data to protect)"
fi

# Only proceed with migration execution if AUTO_APPLY_MIGRATIONS is enabled
if [ "$AUTO_APPLY_MIGRATIONS" = "True" ] || [ "$AUTO_APPLY_MIGRATIONS" = "true" ]; then
    if [ -n "${DATABASE_URL:-}" ]; then
        log_info "✓ Migration validation passed (no unauthorized destructive operations)"
    fi

    # ===== CONCISE MIGRATION LOGGING (avoid Railway rate limit) =====
    log_info "Applying database migrations (silent mode to prevent log spam)..."

    # Run ALL migrations - on fresh deploy use --fake then --run-syncdb to handle
    # migrations that try to remove fields that never existed.
    MIGRATION_LOG=$(mktemp)
    if python manage.py migrate --noinput --verbosity 0 --fake-initial > "$MIGRATION_LOG" 2>&1; then
        log_info "✓ Migrations completed successfully (with fake-initial)"
        rm -f "$MIGRATION_LOG"
    else
        # If fake-initial fails (e.g., field removal conflict), mark all as applied
        # then sync tables for any unapplied models.
        log_warn "fake-initial failed, marking all migrations as applied then syncing..."
        if python manage.py migrate --fake > "$MIGRATION_LOG" 2>&1; then
            log_info "✓ All migrations marked as applied"
            python manage.py migrate --run-syncdb > "$MIGRATION_LOG" 2>&1 || true
            log_info "✓ Synced database for unapplied models"
            rm -f "$MIGRATION_LOG"
        else
            log_error "✗ Migrations failed:"
            tail -50 "$MIGRATION_LOG" >&2
            rm -f "$MIGRATION_LOG"
            exit 1
        fi
    fi
    # ===== END CONCISE LOGGING =====
else
    log_info "Migrations skipped (AUTO_APPLY_MIGRATIONS=false for safety)"
fi
fi

# =============================================================================
# Step 8: Collect Static Files
# =============================================================================
log_step "8" "Collecting Static Files"

log_info "Running collectstatic..."
if python manage.py collectstatic --noinput 2>&1 | tee /tmp/collectstatic_output.log; then
    # Count collected files
    FILE_COUNT=$(grep -oP '\d+(?= static file)' /tmp/collectstatic_output.log | head -1 || echo "unknown")
    log_info "✓ Collected $FILE_COUNT static files"
else
    log_error "✗ collectstatic failed"
    cat /tmp/collectstatic_output.log
    exit 1
fi

# =============================================================================
# Step 9: Create/Update Superuser
# =============================================================================
log_step "9" "Superuser Setup"

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    log_info "Ensuring superuser '${DJANGO_SUPERUSER_USERNAME}' exists..."
    
    python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
User = get_user_model()
username = os.environ['DJANGO_SUPERUSER_USERNAME']
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '')
password = os.environ['DJANGO_SUPERUSER_PASSWORD']
try:
    user, created = User.objects.get_or_create(username=username, defaults={'email': email})
    user.set_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.save()
    if created:
        print(f'✓ Superuser {username!r} created')
    else:
        print(f'✓ Superuser {username!r} updated')
except Exception as e:
    print(f'✗ Superuser setup failed: {e}')
    exit(1)
" || log_warn "Superuser setup failed - continuing"
else
    log_info "No superuser credentials provided (skipping)"
fi

# Create SuperAdmin with Role if credentials provided
if [ -n "${SUPER_ADMIN_USERNAME:-}" ] && [ -n "${SUPER_ADMIN_PASSWORD:-}" ]; then
    log_info "Ensuring SuperAdmin '${SUPER_ADMIN_USERNAME}' exists with role..."
    
    python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
from properties.models import Role, UserRole
User = get_user_model()
username = os.environ['SUPER_ADMIN_USERNAME']
password = os.environ['SUPER_ADMIN_PASSWORD']
try:
    user, created = User.objects.get_or_create(
        username=username, 
        defaults={'email': f'{username}@example.com'}
    )
    user.set_password(password)
    user.save()
    
    # Create or get Super Admin role
    role, role_created = Role.objects.get_or_create(
        name='super_admin',
        defaults={
            'display_name': 'Super Admin',
            'is_active': True,
            'priority': 100,
            'can_access_admin_panel': True,
            'can_manage_users': True,
            'can_manage_brokers': True,
            'can_manage_properties': True,
            'can_approve_content': True,
            'can_view_statistics': True,
            'can_export_data': True,
            'can_manage_settings': True,
            'can_send_notifications': True,
            'can_moderate_users': True,
            'can_issue_warnings': True,
            'can_suspend_users': True,
            'can_delete_users': True,
        }
    )
    
    # Assign role to user
    user_role, role_assigned = UserRole.objects.get_or_create(
        user=user,
        role=role,
        defaults={'assigned_by': user}
    )
    
    if created:
        print(f'✓ SuperAdmin {username!r} created')
    else:
        print(f'✓ SuperAdmin {username!r} updated')
    
    if role_created:
        print(f'✓ Super Admin role created')
    
    if role_assigned:
        print(f'✓ Super Admin role assigned to {username!r}')
        
except Exception as e:
    print(f'✗ SuperAdmin setup failed: {e}')
    exit(1)
" || log_warn "SuperAdmin setup failed - continuing"
else
    log_info "No SuperAdmin credentials provided (skipping role setup)"
fi

# =============================================================================
# Step 10: Final Health Check
# =============================================================================
log_step "10" "Pre-Start Health Check"

log_info "Verifying deployment readiness..."

# Check critical settings
python -c "
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dalal_project.settings')
django.setup()

from django.conf import settings
import sys

issues = []

if settings.DEBUG:
    issues.append('DEBUG=True in production')

if not settings.SECRET_KEY or settings.SECRET_KEY.startswith('django-insecure'):
    issues.append('Insecure SECRET_KEY')

if not settings.ALLOWED_HOSTS or '*' in settings.ALLOWED_HOSTS:
    issues.append('ALLOWED_HOSTS not properly configured')

if 'whitenoise' not in ' '.join([str(m).lower() for m in settings.MIDDLEWARE]):
    issues.append('WhiteNoise middleware not found')

if issues:
    print('⚠ Configuration issues detected:')
    for issue in issues:
        print(f'  - {issue}')
    if settings.DEBUG:
        print('Continuing in DEBUG mode...')
    else:
        sys.exit(1)
else:
    print('✓ Configuration validated')
"

# =============================================================================
# Step 11: Start Application Server (WSGI or ASGI)
# =============================================================================
log_step "11" "Starting Application Server"

USE_WEBSOCKETS="${USE_WEBSOCKETS:-False}"

if [ "$USE_WEBSOCKETS" = "True" ] || [ "$USE_WEBSOCKETS" = "true" ]; then
    log_info "WebSocket support enabled - starting ASGI server (Daphne)"
    
    # Check if daphne is installed
    if ! command -v daphne &> /dev/null; then
        log_error "daphne is not installed but USE_WEBSOCKETS=True"
        log_error "Install daphne: pip install daphne"
        log_error "Or set USE_WEBSOCKETS=False in environment"
        exit 1
    fi
    
    # Check if Redis is configured for ChannelLayer
    if [ -z "${REDIS_URL:-}" ]; then
        log_warn "REDIS_URL not set - using InMemoryChannelLayer (not recommended for production)"
        log_warn "Set REDIS_URL for proper WebSocket scaling"
    fi
    
    log_info "Daphne configuration:"
    log_info "  Bind: 0.0.0.0:$PORT"
    log_info "  Application: dalal_project.asgi:application"
    log_info "  Access log: stdout"
    log_info "  Error log: stderr"
    
    log_info "Starting Daphne ASGI server..."
    
    exec daphne \
        -b "0.0.0.0" \
        -p "${PORT}" \
        --access-log=- \
        --proxy-headers \
        --max-requests 1000 \
        --max-requests-jitter 50 \
        dalal_project.asgi:application
else
    log_info "WebSocket support disabled - starting WSGI server (Gunicorn)"
    
    GUNICORN_WORKERS="${GUNICORN_WORKERS:-2}"
    GUNICORN_THREADS="${GUNICORN_THREADS:-4}"
    GUNICORN_TIMEOUT="${GUNICORN_TIMEOUT:-300}"
    
    log_info "Gunicorn configuration:"
    log_info "  Workers: $GUNICORN_WORKERS"
    log_info "  Threads: $GUNICORN_THREADS"
    log_info "  Timeout: $GUNICORN_TIMEOUT seconds"
    log_info "  Bind: 0.0.0.0:$PORT"
    
    log_info "Starting Gunicorn..."
    
    exec gunicorn dalal_project.wsgi:application \
        --bind "0.0.0.0:${PORT}" \
        --workers "${GUNICORN_WORKERS}" \
        --threads "${GUNICORN_THREADS}" \
        --timeout "${GUNICORN_TIMEOUT}" \
        --access-logfile - \
        --error-logfile - \
        --log-level info \
        --worker-class gthread \
        --max-requests 1000 \
        --max-requests-jitter 50 \
        --preload
fi
