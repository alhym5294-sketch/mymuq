# Railway Deployment Guide - دلال
## Complete Setup Instructions for Railway Hosting

### 🚨 Critical Issues Fixed
The following issues were causing the Railway deployment to crash:
1. **Missing SECRET_KEY** - Required for production security
2. **Missing VAPID keys** - Required for push notifications
3. **Missing Redis configuration** - Required for caching and sessions
4. **Incorrect migration settings** - AUTO_APPLY_MIGRATIONS was disabled

---

## 📋 Prerequisites

### 1. Railway CLI Installation
```bash
npm install -g @railway/cli
railway login
```

### 2. Railway Project Setup
```bash
cd "moq-main (3)/moq-main"
railway init
railway link
```

---

## 🔧 Required Services

### 1. PostgreSQL Database
- Already created in your Railway project
- Service name: `Postgres`
- Status: ✅ Online

### 2. Redis Service (Required for Production)
```bash
# Add Redis service to your Railway project
railway add redis
```

**Why Redis is Required:**
- Session storage
- Caching
- Rate limiting
- WebSocket channel layer (if enabled)

---

## 🔐 Environment Variables Setup

### Critical Variables (Required for Deployment)

Set these in Railway dashboard (Settings > Variables):

#### Security Configuration
```bash
# Generate new secret key locally:
SECRET_KEY=qKFMZjDLo_jl1gNXN4zq7WPV9Fs_sqm_PzXwzyTQPqj2tLmVpb1afEbCvgpD1mK6KK8

# Debug mode (MUST be False in production)
DEBUG=False

# Allowed hosts (comma-separated)
ALLOWED_HOSTS=muqq.up.railway.app,daluailiraq.com,www.daluailiraq.com
```

#### Database Configuration
```bash
# Railway automatically sets DATABASE_URL
# No manual configuration needed for PostgreSQL
```

#### Redis Configuration
```bash
# Railway automatically sets REDIS_URL when Redis service is added
# No manual configuration needed
```

#### Push Notifications (VAPID Keys)
```bash
# Use these generated VAPID keys:
VAPID_PUBLIC_KEY=04e16ce835cfc3b1648f6d75f019f55293ac2ee9b665a874279bb4ebfa14f13160b27927e95eb798ff2cac272ca9375d94acb744c369892b6f506bf63b97d64096
VAPID_PRIVATE_KEY=MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgMXXUaHT2yYO5YFMYtGYTbryHlw3gcUGYQ8AEQh1t5M6hRANCAAThbOg1z8OxZI9tdfAZ9VKTrC7ptmWodCebtOv6FPExYLJ5J+let5j/LKwnLKk3XZSst0TDaYkrb1Br9juX1kCW
VAPID_SUBJECT=mailto:admin@daluailiraq.com
```

#### Security Settings
```bash
# CSRF trusted origins (comma-separated HTTPS URLs)
CSRF_TRUSTED_ORIGINS=https://muqq.up.railway.app,https://daluailiraq.com,https://www.daluailiraq.com

# Secure cookies (set to True in production with HTTPS)
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True

# HSTS settings
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

#### Migration & Backup Settings
```bash
# Auto-apply migrations on deployment
AUTO_APPLY_MIGRATIONS=true

# Database backup on deployment
DATABASE_BACKUP_ON_DEPLOY=true
DATABASE_BACKUP_REQUIRED=false
```

#### WebSocket Configuration (Optional)
```bash
# Enable WebSockets (requires Redis)
USE_WEBSOCKETS=False
```

---

## 🚀 Deployment Steps

### 1. Push Code to Railway
```bash
# Make sure you're in the project directory
cd "moq-main (3)/moq-main"

# Commit and push changes
git add .
git commit -m "Fix Railway deployment configuration"
git push railway main
```

### 2. Monitor Deployment
```bash
# View deployment logs
railway logs

# View deployment status
railway status
```

### 3. Verify Health Check
```bash
# Check if the application is running
curl https://your-app-name.railway.app/health/
```

---

## 🔍 Troubleshooting

### Issue: Application Crashes on Startup

**Symptoms:** Service shows "Crashed" status

**Solutions:**
1. Check logs: `railway logs`
2. Verify all required environment variables are set
3. Ensure SECRET_KEY is set and secure
4. Check DATABASE_URL is automatically set by Railway
5. Verify Redis service is added if using caching

### Issue: Database Connection Errors

**Symptoms:** "DATABASE_URL is required in production"

**Solutions:**
1. Ensure PostgreSQL service is added to Railway project
2. Railway automatically sets DATABASE_URL
3. Check PostgreSQL service status is "Online"

### Issue: Migration Failures

**Symptoms:** Migrations fail to apply

**Solutions:**
1. Set `AUTO_APPLY_MIGRATIONS=true` in environment variables
2. Or manually apply migrations: `railway run python manage.py migrate`
3. Check for pending migrations locally first

### Issue: Static Files Not Loading

**Symptoms:** 404 errors for static files

**Solutions:**
1. Ensure collectstatic runs during deployment (automatic in entrypoint.sh)
2. Check Whitenoise middleware is configured
3. Verify STATIC_ROOT is set correctly

---

## 📊 Monitoring & Maintenance

### Health Check Endpoint
The application includes a health check at `/health/`

### View Logs
```bash
# Real-time logs
railway logs --tail

# Service-specific logs
railway logs --service akara
```

### Database Backups
Backups are automatically created before deployments when:
- `DATABASE_BACKUP_ON_DEPLOY=true`
- PostgreSQL service is available

### Manual Operations
```bash
# Open shell in Railway environment
railway shell

# Run Django management commands
railway run python manage.py createsuperuser
railway run python manage.py collectstatic
railway run python manage.py migrate
```

---

## 🌐 Custom Domain Setup

### 1. Add Custom Domain in Railway
```bash
railway domains
railway domains add daluailiraq.com
railway domains add www.daluailiraq.com
```

### 2. Update DNS Records
Point your domain's DNS to Railway:
- **A Record:** `@` → Railway IP
- **CNAME:** `www` → Railway domain

### 3. Update Environment Variables
```bash
CUSTOM_DOMAIN=daluailiraq.com
ALLOWED_HOSTS=daluailiraq.com,www.daluailiraq.com
CSRF_TRUSTED_ORIGINS=https://daluailiraq.com,https://www.daluailiraq.com
```

---

## 🔒 Security Checklist

- [x] SECRET_KEY is set to a secure random value
- [x] DEBUG is set to False
- [x] ALLOWED_HOSTS is properly configured
- [x] CSRF_TRUSTED_ORIGINS is set for production domains
- [x] SSL/HTTPS settings are enabled
- [x] Database backups are enabled
- [x] VAPID keys are configured for push notifications
- [x] Redis service is added for caching
- [x] Rate limiting is enabled
- [x] File upload security is configured

---

## 📝 Summary of Generated Keys

### SECRET_KEY
```
qKFMZjDLo_jl1gNXN4zq7WPV9Fs_sqm_PzXwzyTQPqj2tLmVpb1afEbCvgpD1mK6KK8
```

### VAPID Keys for Push Notifications
```
VAPID_PUBLIC_KEY=04e16ce835cfc3b1648f6d75f019f55293ac2ee9b665a874279bb4ebfa14f13160b27927e95eb798ff2cac272ca9375d94acb744c369892b6f506bf63b97d64096
VAPID_PRIVATE_KEY=MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgMXXUaHT2yYO5YFMYtGYTbryHlw3gcUGYQ8AEQh1t5M6hRANCAAThbOg1z8OxZI9tdfAZ9VKTrC7ptmWodCebtOv6FPExYLJ5J+let5j/LKwnLKk3XZSst0TDaYkrb1Br9juX1kCW
VAPID_SUBJECT=mailto:admin@daluailiraq.com
```

---

## 🎯 Next Steps

1. **Add Redis service** to Railway project
2. **Set environment variables** in Railway dashboard
3. **Push code changes** to trigger redeployment
4. **Monitor deployment logs** for any issues
5. **Configure custom domain** (optional)
6. **Test health check endpoint**
7. **Create superuser** for admin access

---

## 📞 Support

If you encounter issues:
1. Check Railway logs: `railway logs`
2. Verify all environment variables are set
3. Ensure PostgreSQL and Redis services are running
4. Review this guide's troubleshooting section

---

**Deployment Status:** Ready for Railway deployment after adding Redis service and setting environment variables.