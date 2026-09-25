# Railway Environment Variables - Quick Setup
# Copy these values to Railway Dashboard > Settings > Variables

# =============================================================================
# CRITICAL - Must Set These First
# =============================================================================

# Security Keys
SECRET_KEY=qKFMZjDLo_jl1gNXN4zq7WPV9Fs_sqm_PzXwzyTQPqj2tLmVpb1afEbCvgpD1mK6KK8

# Production Mode
DEBUG=False

# Allowed Hosts (replace with your actual domain)
ALLOWED_HOSTS=muqq.up.railway.app,daluailiraq.com,www.daluailiraq.com

# =============================================================================
# VAPID Keys for Push Notifications
# =============================================================================

VAPID_PUBLIC_KEY=04e16ce835cfc3b1648f6d75f019f55293ac2ee9b665a874279bb4ebfa14f13160b27927e95eb798ff2cac272ca9375d94acb744c369892b6f506bf63b97d64096
VAPID_PRIVATE_KEY=MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgMXXUaHT2yYO5YFMYtGYTbryHlw3gcUGYQ8AEQh1t5M6hRANCAAThbOg1z8OxZI9tdfAZ9VKTrC7ptmWodCebtOv6FPExYLJ5J+let5j/LKwnLKk3XZSst0TDaYkrb1Br9juX1kCW
VAPID_SUBJECT=mailto:admin@daluailiraq.com

# =============================================================================
# Security Settings
# =============================================================================

CSRF_TRUSTED_ORIGINS=https://muqq.up.railway.app,https://daluailiraq.com,https://www.daluailiraq.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True

# =============================================================================
# Migration & Backup Settings
# =============================================================================

AUTO_APPLY_MIGRATIONS=true
DATABASE_BACKUP_ON_DEPLOY=true
DATABASE_BACKUP_REQUIRED=false

# =============================================================================
# WebSocket Configuration
# =============================================================================

USE_WEBSOCKETS=False

# =============================================================================
# Custom Domain (Optional)
# =============================================================================

CUSTOM_DOMAIN=daluailiraq.com

# =============================================================================
# AUTOMATICALLY SET BY RAILWAY (Do not set manually)
# =============================================================================

# DATABASE_URL - Set automatically by PostgreSQL service
# REDIS_URL - Set automatically by Redis service (once added)
# RAILWAY_PUBLIC_DOMAIN - Set automatically by Railway
# PORT - Set automatically by Railway

# =============================================================================
# OPTIONAL SERVICES (Only set if you use these services)
# =============================================================================

# Email Configuration (Optional)
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=your-email@gmail.com
# EMAIL_HOST_PASSWORD=your-app-password
# DEFAULT_FROM_EMAIL=noreply@daluailiraq.com

# Social Authentication (Optional)
# SOCIAL_AUTH_GOOGLE_OAUTH2_KEY=your-google-client-id
# SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET=your-google-client-secret
# SOCIAL_AUTH_FACEBOOK_KEY=your-facebook-app-id
# SOCIAL_AUTH_FACEBOOK_SECRET=your-facebook-app-secret

# AI Services (Optional)
# OPENAI_API_KEY=your-openai-api-key
# ANTHROPIC_API_KEY=your-anthropic-api-key

# Object Storage (Optional - for S3/Cloudflare R2)
# AWS_ACCESS_KEY_ID=your-access-key
# AWS_SECRET_ACCESS_KEY=your-secret-key
# AWS_STORAGE_BUCKET_NAME=your-bucket-name
# AWS_S3_ENDPOINT_URL=https://your-endpoint.r2.cloudflarestorage.com

# Maps API (Optional)
# GOOGLE_MAPS_API_KEY=your-google-maps-api-key