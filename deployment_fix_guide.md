# Database Sync Fix Guide

## Problem
You encountered a PostgreSQL error: `relation "properties_broker" does not exist`

## Root Cause
The error occurs when the application tries to access a PostgreSQL database (likely Railway deployment) but the database schema/migrations haven't been applied properly.

## Solutions

### Solution 1: Fix Local Development (Current State)
Your local SQLite database is working correctly:
- All migrations are applied ✅
- The `properties_broker` table exists ✅
- SuperAdmin user created successfully ✅

To run your local development server:
```bash
python manage.py runserver
```

Access SuperAdmin at: `http://localhost:8000/super-admin/`
Login with: Username: `SuperAdmin`, Password: `test123`

### Solution 2: Fix Railway/PostgreSQL Deployment
If you're deploying to Railway or using PostgreSQL:

1. **Ensure migrations are applied during deployment**
   - Railway should automatically run `python manage.py migrate` on deploy
   - Check your `Procfile` or deployment scripts

2. **Manual migration on Railway**
   ```bash
   # Connect to Railway
   railway login
   railway connect
   
   # Run migrations
   railway run python manage.py migrate
   ```

3. **Check Railway environment variables**
   - Ensure `DATABASE_URL` is properly set
   - Ensure `RAILWAY_POSTGRES_DATABASE_URL` is set by Railway

4. **Create SuperAdmin on Railway**
   ```bash
   railway run python create_super_admin.py SuperAdmin your_password
   ```

### Solution 3: Create .env for Local Development
To ensure local development always uses SQLite:

```bash
# Copy the example file
cp .env.example .env

# Edit .env and set local development settings
DEBUG=True
SECRET_KEY=django-insecure-local-dev-only-change-me
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False

# Leave DATABASE_URL commented out to use SQLite
# DATABASE_URL=postgres://...
```

### Solution 4: Database Reset (Last Resort)
If you need to reset the PostgreSQL database:

```bash
# WARNING: This deletes all data!
railway run python manage.py migrate --run-syncdb
railway run python create_super_admin.py SuperAdmin your_password
```

## Verification Commands

### Check local database
```bash
python check_db_config.py
python check_broker_table.py
```

### Check migrations
```bash
python manage.py showmigrations
python manage.py migrate --plan
```

### Test SuperAdmin access
```bash
python manage.py runserver
# Visit http://localhost:8000/super-admin/
# Login with SuperAdmin/test123
```

## Summary
- Local development: ✅ Working with SQLite
- Railway deployment: ⚠️ Needs migration fix
- SuperAdmin user: ✅ Created locally
- Next steps: Fix Railway deployment or focus on local development