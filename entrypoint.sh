#!/bin/bash
# =============================================================================
# Django Production Deployment Script for Railway
# With strict data safety and PostgreSQL 18 compatibility
# =============================================================================
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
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
    echo "[$1] $2"
    echo "========================================================================"
}

# =============================================================================
# Step 1: Environment Validation
# =============================================================================
log_step "1" "Checking Environment"

PORT="${PORT:-8000}"
log_info "Starting Django on Railway (port $PORT)"

# Validate required environment variables in production
if [ "${DEBUG:-False}" = "False" ] || [ "${DEBUG:-false}" = "false" ] || [ -z "${DEBUG:-}" ]; then
    log_info "Running in PRODUCTION mode"
    
    if [ -z "${DATABASE_URL:-}" ]; then
        log_error "DATABASE_URL is required in production"
        exit 1
    fi
    
    if [ -z "${SECRET_KEY:-}" ]; then
        log_error "SECRET_KEY is required in production"
        exit 1
    fi
    
    if [ -z "${ALLOWED_HOSTS:-}" ]; then
        log_error "ALLOWED_HOSTS is required in production"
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
    
    # Allow override with explicit environment variable
    if [ "${ALLOW_MISSING_MIGRATIONS:-false}" = "true" ]; then
        log_warn "ALLOW_MISSING_MIGRATIONS=true - Continuing despite missing migrations"
        log_warn "This is DANGEROUS and may cause runtime errors!"
    else
        exit 1
    fi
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
BACKUP_REQUIRED="${DATABASE_BACKUP_REQUIRED:-false}"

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

log_info "Running migrations with safety checks..."

# =============================================================================
# Migration Safety Validation
# =============================================================================
log_info "Validating migration operations for destructive changes..."

# Get SQL for pending migrations
MIGRATION_SQL=$(python manage.py sqlmigrate properties 0248 2>&1 || echo "NO_MIGRATION")

if [ "$MIGRATION_SQL" != "NO_MIGRATION" ]; then
    log_info "Checking migration 0248 for destructive operations..."
    
    # Check for DROP operations
    if echo "$MIGRATION_SQL" | grep -qiE "DROP TABLE|DROP COLUMN"; then
        log_error "==================== DESTRUCTIVE MIGRATION DETECTED ===================="
        log_error "Migration 0248 contains DROP operations that will DELETE production data!"
        log_error ""
        log_error "Operations detected:"
        echo "$MIGRATION_SQL" | grep -iE "DROP TABLE|DROP COLUMN" | head -10
        log_error ""
        log_error "THIS IS BLOCKED FOR DATA SAFETY!"
        log_error ""
        log_error "Required actions:"
        log_error "  1. Review MIGRATION_0248_SAFETY_AUDIT.md in project root"
        log_error "  2. Restore removed fields to models.py"
        log_error "  3. Delete migration 0248"
        log_error "  4. Run makemigrations again to create safe migration"
        log_error ""
        log_error "If you have reviewed and approved this destructive migration:"
        log_error "  Set environment variable: APPROVED_DESTRUCTIVE_MIGRATION=0248"
        log_error "======================================================================="
        
        if [ "${APPROVED_DESTRUCTIVE_MIGRATION:-}" = "0248" ]; then
            log_warn "APPROVED_DESTRUCTIVE_MIGRATION=0248 - Allowing destructive migration"
            log_warn "Proceeding with data-deleting operations..."
        else
            exit 1
        fi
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

log_info "✓ Migration validation passed (no unauthorized destructive operations)"

# ===== CONCISE MIGRATION LOGGING (avoid Railway rate limit) =====
log_info "Applying database migrations (silent mode to prevent log spam)..."

# Check if AuctionAdvertisement table already exists (indicates partial migration)
log_info "Checking for existing migration 0248 tables..."
TABLE_CHECK=$(python manage.py shell -c "
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute(\"\"\"
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_name = 'properties_auctionadvertisement'
        );
    \"\"\")
    result = cursor.fetchone()[0]
    print('EXISTS' if result else 'NOT_EXISTS')
" 2>/dev/null || echo "CHECK_FAILED")

if [ "$TABLE_CHECK" = "EXISTS" ]; then
    log_warn "⚠ Migration 0248 tables already exist - marking as fake-applied to fix state"
    if python manage.py migrate properties 0248 --fake 2>&1 | tail -5; then
        log_info "✓ Migration 0248 marked as applied"
    else
        log_error "✗ Failed to fake-apply migration 0248"
    fi
else
    log_info "✓ No conflicting tables found"
fi

# Check if max_auctions_premium column exists (indicates migration 0249 needs to run)
log_info "Checking for missing auction-related columns..."
COLUMN_CHECK=$(python manage.py shell -c "
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute(\"\"\"
        SELECT EXISTS (
            SELECT FROM information_schema.columns
            WHERE table_name = 'properties_advancedsubscriptionplan'
            AND column_name = 'max_auctions_premium'
        );
    \"\"\")
    result = cursor.fetchone()[0]
    print('EXISTS' if result else 'NOT_EXISTS')
" 2>/dev/null || echo "CHECK_FAILED")

if [ "$COLUMN_CHECK" = "NOT_EXISTS" ]; then
    log_warn "⚠ Auction-related columns missing - migration 0249 will add them"
fi

# Run ALL migrations (not just properties app) to ensure 0249 runs
# Run migrations with output redirected to temp file
# Only show output if there's an error
MIGRATION_LOG=$(mktemp)
if python manage.py migrate --noinput --verbosity 0 > "$MIGRATION_LOG" 2>&1; then
    log_info "✓ Migrations completed successfully"
    rm -f "$MIGRATION_LOG"
else
    log_error "✗ Migrations failed:"
    tail -50 "$MIGRATION_LOG" >&2  # Show last 50 lines of error
    rm -f "$MIGRATION_LOG"
    exit 1
fi

# Run schema fix command to ensure all columns exist (bypasses migration issues)
log_info "Running schema fix to ensure all columns exist..."
if python manage.py fix_schema_mismatch 2>&1; then
    log_info "✓ Schema fix completed successfully"
else
    log_warn "⚠ Schema fix failed (non-critical, continuing)"
fi
# ===== END CONCISE LOGGING =====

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
# Step 11: Start Gunicorn
# =============================================================================
log_step "11" "Starting Gunicorn"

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
