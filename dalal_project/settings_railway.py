"""
Railway-specific settings with Cloudflare R2 storage optimization
"""
from .settings import *

# --- Railway Storage Configuration ---

# Use Cloudflare R2 for media files (recommended)
# Set these environment variables in Railway:
# AWS_ACCESS_KEY_ID
# AWS_SECRET_ACCESS_KEY
# AWS_STORAGE_BUCKET_NAME
# AWS_S3_ENDPOINT_URL

# Force S3 storage if credentials are available
if os.environ.get('RAILWAY_ENVIRONMENT'):
    # Railway environment - use R2 if configured
    if all([AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_STORAGE_BUCKET_NAME]):
        DEFAULT_FILE_STORAGE = 'properties.storage_backends.S3Storage'
        MEDIA_ROOT = ''  # Not needed for S3
    else:
        # Fallback to Railway persistent volume
        MEDIA_ROOT = '/data/media'
        MEDIA_URL = '/media/'
        DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# --- Image Optimization for Storage Efficiency ---

# Reduce image size to save storage space
IMAGE_MAX_WIDTH = 1600  # Reduced from 1920
IMAGE_MAX_HEIGHT = 900   # Reduced from 1080
IMAGE_QUALITY = 80       # Reduced from 85 (saves ~20% space)
IMAGE_ENABLE_WEBP = True  # WebP is ~30% smaller than JPEG

# Thumbnail settings
IMAGE_ENABLE_THUMBNAILS = True
IMAGE_THUMBNAIL_SIZE = (250, 250)  # Smaller thumbnails

# --- Video Processing for Storage Efficiency ---

# Strict video limits
VIDEO_MAX_SIZE_MB = 50   # Reduced from 100
VIDEO_MAX_DURATION_SECONDS = 300  # 5 minutes instead of 10
VIDEO_ENABLE_COMPRESSION = True
VIDEO_COMPRESSION_QUALITY = 'medium'

# --- Automatic Cleanup ---

# Enable automatic cleanup of old media files
AUTO_CLEANUP_MEDIA = True
AUTO_CLEANUP_DAYS = 90  # Delete unused files after 90 days

# --- CDN Configuration ---

# Use Cloudflare CDN if custom domain is set
if AWS_S3_CUSTOM_DOMAIN:
    MEDIA_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/'
    STATIC_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/static/'

# --- Backup Configuration ---

# Automatic backup to S3/R2
BACKUP_STORAGE_BACKEND = 's3'
BACKUP_RETENTION_DAYS = 30
BACKUP_RETENTION_WEEKLY = 4
BACKUP_RETENTION_MONTHLY = 3

# --- Performance Optimization ---

# Cache media URLs for 1 year (immutable)
MEDIA_CACHE_CONTROL = 'public, max-age=31536000, immutable'

# Enable Gzip compression for served files
WHITENOISE_GZIP_ALL = True
