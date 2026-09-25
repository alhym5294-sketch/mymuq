# Railway SuperAdmin Setup Guide

## Problem Fixed
The Railway deployment was failing with `KeyError: 'broker_profile'` because database migrations were not being applied automatically. This has been fixed by enabling `AUTO_APPLY_MIGRATIONS=true` by default.

## Changes Made
1. **entrypoint.sh**: Enabled automatic migrations for Railway deployment
2. **entrypoint.sh**: Added automatic SuperAdmin creation with Role assignment
3. **.env.example**: Added SuperAdmin environment variable configuration

## Railway Environment Variables Setup

To enable automatic SuperAdmin creation on Railway deployment, add these environment variables in your Railway project settings:

### Required Environment Variables

```bash
# Enable automatic migrations (now enabled by default)
AUTO_APPLY_MIGRATIONS=true

# SuperAdmin credentials (optional but recommended)
SUPER_ADMIN_USERNAME=SuperAdmin
SUPER_ADMIN_PASSWORD=your-secure-password-here
```

### Setting Environment Variables in Railway

1. Go to your Railway project
2. Navigate to the Variables tab
3. Add the following variables:

```
AUTO_APPLY_MIGRATIONS = true
SUPER_ADMIN_USERNAME = SuperAdmin
SUPER_ADMIN_PASSWORD = [your-secure-password]
```

4. Click "Deploy" to trigger a new deployment

## What Happens During Deployment

1. **Automatic Migrations**: All database migrations will be applied automatically
2. **SuperAdmin Creation**: If `SUPER_ADMIN_USERNAME` and `SUPER_ADMIN_PASSWORD` are set:
   - A Django superuser will be created/updated
   - A SuperAdmin role will be created with full permissions
   - The role will be assigned to the user
3. **Database Backup**: A PostgreSQL backup will be created before migrations

## Accessing SuperAdmin After Deployment

Once deployment is complete, you can access:

- **SuperAdmin Panel**: `https://your-domain.railway.app/super-admin/`
- **Regular Admin Panel**: `https://your-domain.railway.app/admin-panel/`
- **Django Admin**: `https://your-domain.railway.app/admin/`

Login with:
- Username: `SuperAdmin` (or whatever you set in `SUPER_ADMIN_USERNAME`)
- Password: (the password you set in `SUPER_ADMIN_PASSWORD`)

## Manual SuperAdmin Creation (Alternative)

If you prefer not to use environment variables, you can create SuperAdmin manually:

```bash
# Connect to Railway
railway login
railway connect

# Create SuperAdmin
railway run python create_super_admin.py SuperAdmin your-password
```

## Troubleshooting

### Migration Still Not Running
If migrations are still not applying, check:
1. `AUTO_APPLY_MIGRATIONS` is set to `true` in Railway variables
2. The entrypoint.sh script is being used (check your Procfile)
3. Check Railway logs for migration errors

### SuperAdmin Not Created
If SuperAdmin is not created automatically:
1. Verify `SUPER_ADMIN_USERNAME` and `SUPER_ADMIN_PASSWORD` are set
2. Check Railway logs for SuperAdmin setup errors
3. Try manual creation using the script above

### Still Getting KeyError
If you still see `KeyError: 'broker_profile'`:
1. Ensure migrations have run: `railway run python manage.py showmigrations`
2. Manually apply migrations: `railway run python manage.py migrate`
3. Check if the broker table exists: `railway run python manage.py dbshell`

## Verification

After deployment, verify the setup:

```bash
# Check migration status
railway run python manage.py showmigrations

# Check if SuperAdmin exists
railway run python manage.py shell -c "
from django.contrib.auth import get_user_model
from properties.models import Role, UserRole
User = get_user_model()
try:
    user = User.objects.get(username='SuperAdmin')
    print(f'SuperAdmin exists: {user.username}')
    role = UserRole.objects.filter(user=user).first()
    if role:
        print(f'Role: {role.role.display_name}')
except User.DoesNotExist:
    print('SuperAdmin does not exist')
"
```

## Security Notes

- Use a strong password for `SUPER_ADMIN_PASSWORD`
- Consider using Railway's secret management for sensitive values
- Change the default password after first login
- Limit SuperAdmin access to trusted personnel only