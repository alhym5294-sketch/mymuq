"""
Django settings for dalal_project — production-ready configuration.
Supports SQLite (dev) and PostgreSQL (production) via environment variables.
Updated: 2026-09-05-02-15 - Replace with settings_production.py content
"""

import os
from pathlib import Path
import logging

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Configure logger
logger = logging.getLogger(__name__)


def _parse_csv_env(name, default=''):
    """Parse comma-separated env values; ignore placeholder entries."""
    raw = os.getenv(name, default)
    if not raw:
        return []
    invalid_items = {'.', '*'}
    return [
        item.strip()
        for item in raw.split(',')
        if item.strip() and item.strip() not in invalid_items
    ]


def _unique(items):
    seen = set()
    result = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


is_cloud_prod = bool(os.getenv('RAILWAY_ENVIRONMENT') or os.getenv('RAILWAY_PROJECT_ID') or (os.getenv('ENVIRONMENT', '').lower() == 'production'))
DEBUG = os.getenv('DEBUG', 'False' if is_cloud_prod else 'True').lower() == 'true'

SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-local-dev-only-change-me'
    else:
        raise ImproperlyConfigured('SECRET_KEY must be set in production.')

# Custom domain
custom_domain = os.getenv('CUSTOM_DOMAIN', '').strip()

# Configure ALLOWED_HOSTS.  Wildcards deliberately are not accepted in production.
ALLOWED_HOSTS = _parse_csv_env('ALLOWED_HOSTS')

# Explicitly add Railway domains
ALLOWED_HOSTS = _unique(ALLOWED_HOSTS + [
    'localhost',
    '127.0.0.1',
])

if custom_domain:
    ALLOWED_HOSTS = _unique(ALLOWED_HOSTS + [custom_domain, f'www.{custom_domain}'])

railway_public_domain = os.getenv('RAILWAY_PUBLIC_DOMAIN')
if railway_public_domain:
    ALLOWED_HOSTS = _unique(ALLOWED_HOSTS + [railway_public_domain])

if DEBUG:
    ALLOWED_HOSTS = _unique(ALLOWED_HOSTS + ['localhost', '127.0.0.1', '[::1]'])
elif not ALLOWED_HOSTS:
    raise ImproperlyConfigured('ALLOWED_HOSTS must be set in production.')

# Log ALLOWED_HOSTS for debugging (only in development)
if DEBUG:
    logger.info(f"DEBUG={DEBUG}, ALLOWED_HOSTS={ALLOWED_HOSTS}")
    logger.info(f"RAILWAY_PUBLIC_DOMAIN={railway_public_domain}")
    logger.info(f"CUSTOM_DOMAIN={custom_domain}")

# CSRF_TRUSTED_ORIGINS
if DEBUG:
    railway_domain = os.getenv('RAILWAY_PUBLIC_DOMAIN', '')
    # Get development ports from environment
    dev_ports = os.getenv('DEV_PORTS', '8000,3000').split(',')

    CSRF_TRUSTED_ORIGINS = [
        'http://localhost:8000',
        'http://127.0.0.1:8000',
        'http://localhost:8080',
        'http://127.0.0.1:8080',
    ]

    # Add dynamic development ports
    for port in dev_ports:
        if port and port != '8000':
            CSRF_TRUSTED_ORIGINS.extend([
                f'http://localhost:{port}',
                f'http://127.0.0.1:{port}',
            ])

    # Add all common browser preview ports
    for port in range(50000, 65000):
        CSRF_TRUSTED_ORIGINS.extend([
            f'http://localhost:{port}',
            f'http://127.0.0.1:{port}',
        ])
    
    # Add current preview port explicitly
    CSRF_TRUSTED_ORIGINS.extend([
        'http://127.0.0.1:49319',
        'http://localhost:49319',
        'http://127.0.0.1:56059',
        'http://localhost:56059',
        'http://127.0.0.1:56291',
        'http://localhost:56291',
        'http://127.0.0.1:49183',
        'http://localhost:49183',
        'http://127.0.0.1:55015',
        'http://localhost:55015',
        'http://127.0.0.1:58724',
        'http://localhost:58724',
        'http://127.0.0.1:54045',
        'http://localhost:54045',
        'http://127.0.0.1:51316',
        'http://localhost:51316',
    ])

    # Add Railway domain if available
    if railway_domain:
        CSRF_TRUSTED_ORIGINS.append(f'https://{railway_domain}')

    # Filter out None values
    CSRF_TRUSTED_ORIGINS = [origin for origin in CSRF_TRUSTED_ORIGINS if origin]
    CSRF_COOKIE_SECURE = False
    SESSION_COOKIE_SECURE = False
else:
    CSRF_TRUSTED_ORIGINS = _unique([
    ] + _parse_csv_env('CSRF_TRUSTED_ORIGINS'))

if railway_public_domain:
    CSRF_TRUSTED_ORIGINS = _unique(CSRF_TRUSTED_ORIGINS + [f'https://{railway_public_domain}'])

if custom_domain:
    CSRF_TRUSTED_ORIGINS = _unique(CSRF_TRUSTED_ORIGINS + [
        f'https://{custom_domain}',
        f'https://www.{custom_domain}',
    ])

SILENCED_SYSTEM_CHECKS = ['security.W004', '4_0.E001']

# --- Push Notifications Configuration ---
# VAPID keys for Web Push API
# Generate real keys at: https://web-push-codelab.glitch.me/
VAPID_PUBLIC_KEY = os.getenv('VAPID_PUBLIC_KEY')
VAPID_PRIVATE_KEY = os.getenv('VAPID_PRIVATE_KEY')
VAPID_SUBJECT = os.getenv('VAPID_SUBJECT', f'mailto:admin@{os.getenv("RAILWAY_PUBLIC_DOMAIN", "localhost")}')

# VAPID keys are optional - push notifications will be disabled if not set
PUSH_NOTIFICATIONS_ENABLED = bool(VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY)

# Log warning if VAPID keys are missing in production
if not DEBUG and not PUSH_NOTIFICATIONS_ENABLED:
    logger.warning(
        'VAPID keys not set - push notifications will be disabled. '
        'Set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY in environment variables to enable.'
    )

# --- Advanced Messaging Configuration ---
# Undo-send (recall) window in seconds; configurable via env for Railway.
MESSAGE_UNDO_WINDOW_SECONDS = int(os.getenv('MESSAGE_UNDO_WINDOW_SECONDS', '60'))
# تذكير حجز الخدمة: عدد الدقائق قبل الموعد
SERVICE_BOOKING_REMINDER_MINUTES = int(os.getenv('SERVICE_BOOKING_REMINDER_MINUTES', '60'))
# الحد الأقصى لحجم ملف مرفق بالمحادثة ( ميغابايت )
DOCUMENT_MAX_UPLOAD_MB = int(os.getenv('DOCUMENT_MAX_UPLOAD_MB', '20'))

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'django.contrib.humanize',
    'corsheaders',
    'django_filters',
    'rest_framework',
    'drf_yasg',
    'dalal_project',
    'properties',
    'salons',
    'products',
    # IRAQ GYM Apps
    'accounts',
    'users',
    'coaches',
    'admin_panel',
    'inventory',
    # University Activities
    'university_activities',
    # School System
    'school',
    # Medical System
    'medical',
    # SchoolX System (Advanced School Management)
    'schoolx.accounts',
    'schoolx.academics',
    'schoolx.assessments',
    'schoolx.attendance',
    'schoolx.common',
    'schoolx.comms',
    'schoolx.finance',
    'schoolx.hr',
    'schoolx.operations',
    'schoolx.reporting',
    'schoolx.schools',
    'schoolx.students',
    'schoolx.wellness',
    'schoolx.extras',
    # TOX ERP System
    'erp',
    # Cinema System
    'cinema',
    # FLMA — منصة الأفلام والمسلسلات
    'rest_framework_simplejwt',
    'flma_movies',
    'flma_api',
    # Dalal Central Identity
    'dalal_id',
    # 'social_django',  # Disabled due to Django 4.2 compatibility issue
]

# Log INSTALLED_APPS for debugging (only in development)
if DEBUG:
    logger.info(f"INSTALLED_APPS: {INSTALLED_APPS}")
    logger.info(f"Properties in INSTALLED_APPS: {'properties' in INSTALLED_APPS}")

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'properties.middleware.GymUserCompatMiddleware',
    'schoolx.common.middleware.SchoolxUserMiddleware',
    'dalal_id.middleware.DalalSSOBridgeMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    # 'social_django.middleware.SocialAuthExceptionMiddleware',  # Disabled due to Django 4.2 compatibility
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'properties.middleware.BaseURLMiddleware',
    'properties.middleware.MaintenanceModeMiddleware',
    'properties.middleware.ImageOptimizationMiddleware',
    'properties.middleware.CDNMiddleware',
    'properties.rate_limiting.RateLimitMiddleware',
    'properties.rate_limiting.APIRateLimitMiddleware',
    # Super Admin Security Middleware (must be after auth middleware)
    # 'properties.super_admin_middleware.SuperAdminSecurityMiddleware',  # Disabled - file not found
    # 'properties.super_admin_middleware.SuperAdminAuditMiddleware',  # Disabled - file not found
    # 'properties.super_admin_middleware.SuperAdminCSRFProtection',  # Disabled - file not found
    # 'properties.super_admin_middleware.SuperAdminSessionSecurity',  # Disabled - file not found
]

# Rate limiting configuration
RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'True').lower() == 'true'  # Set RATE_LIMIT_ENABLED=False for local development
RATE_LIMITS = {
    'default': 60,      # 60 requests per minute
    'api': 100,         # 100 requests per minute for API
    'auth': 10,         # 10 requests per minute for auth endpoints
    'upload': 20,       # 20 requests per minute for uploads
}
RATE_LIMIT_BURST = 10

# Super Admin Security Settings
SUPER_ADMIN_RATE_LIMIT = 100  # requests per minute for Super Admin
SUPER_ADMIN_RATE_LIMIT_WINDOW = 60  # seconds
SUPER_ADMIN_SESSION_TIMEOUT = 3600  # 1 hour for view-only sessions
SUPER_ADMIN_MAX_SESSION_AGE = 86400  # 24 hours for Super Admin sessions
SUPER_ADMIN_MAX_CONCURRENT_SESSIONS = 5  # max concurrent view-only sessions

# Performance optimization settings
QUERY_OPTIMIZATION_ENABLED = True
CACHE_ENABLED = True
CACHE_TIMEOUT = 300  # 5 minutes

# Whitenoise static files serving — full config block is below near STATIC_URL

# Whitenoise static files serving — full config block is below near STATIC_URL

ROOT_URLCONF = 'dalal_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.csrf',
                'properties.context_processors.site_context',
                'properties.context_processors.oauth_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'dalal_project.wsgi.application'

# --- Database Configuration ---
import dj_database_url

database_url = os.getenv('DATABASE_URL')

# Try Railway's automatic DATABASE_URL first
if not database_url:
    database_url = os.getenv('RAILWAY_POSTGRES_DATABASE_URL')

if not database_url:
    db_name = os.getenv('DB_NAME') or os.getenv('POSTGRES_DB')
    db_user = os.getenv('DB_USER') or os.getenv('POSTGRES_USER')
    db_password = os.getenv('DB_PASSWORD') or os.getenv('POSTGRES_PASSWORD')
    db_host = os.getenv('DB_HOST') or os.getenv('POSTGRES_HOST')
    db_port = os.getenv('DB_PORT') or os.getenv('POSTGRES_PORT', '5432')

    if db_name and db_user and db_password and db_host:
        database_url = f'postgres://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'

# Do not log database URLs: they contain credentials.
if database_url:
    # Validate database URL - reject placeholder values
    invalid_patterns = ['@host:', 'user:password@']
    if any(pattern in database_url for pattern in invalid_patterns):
        database_url = None

if database_url:
    DATABASES = {
        'default': dj_database_url.config(
            default=database_url,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
elif DEBUG:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
elif os.getenv('ALLOW_SQLITE_FALLBACK', 'False').lower() == 'true':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    raise ImproperlyConfigured('DATABASE_URL is required in production; SQLite fallback is disabled.')

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ar'
TIME_ZONE = 'Asia/Baghdad'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Static files storage — single authoritative block (removed duplicate above)
if DEBUG:
    STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'
else:
    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
    WHITENOISE_USE_FINDERS = True
    WHITENOISE_MANIFEST_STRICT = False  # Prevent 500 errors for missing hashed assets

# Use persistent volume for media files on Railway
import os
if os.environ.get('RAILWAY_ENVIRONMENT'):
    MEDIA_ROOT = '/data/media'
else:
    MEDIA_ROOT = BASE_DIR / 'media'

MEDIA_URL = '/media/'

# Configure whitenoise to serve media files in production
if not DEBUG:
    # Add whitenoise media file serving
    try:
        from whitenoise import WhiteNoise
        from whitenoise.middleware import WhiteNoiseMiddleware
        from whitenoise.storage import CompressedManifestStaticFilesStorage
        
        # Create a custom WhiteNoise instance for media files
        MEDIA_STORAGE = 'django.core.files.storage.FileSystemStorage'
        
        # Add media serving to the existing whitenoise configuration
        # This will be handled in the urls.py or wsgi.py
        pass
    except ImportError:
        pass

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = '/'

# --- Security ---
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', str(not DEBUG)).lower() == 'true'
CSRF_COOKIE_SECURE = os.getenv('CSRF_COOKIE_SECURE', str(not DEBUG)).lower() == 'true'
SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', str(not DEBUG)).lower() == 'true'
SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '63072000' if not DEBUG else '0'))  # 2 years
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv('SECURE_HSTS_INCLUDE_SUBDOMAINS', str(not DEBUG)).lower() == 'true'
SECURE_HSTS_PRELOAD = os.getenv('SECURE_HSTS_PRELOAD', str(not DEBUG)).lower() == 'true'

# Blocks application-level hard deletes in production.  It can only be bypassed
# deliberately by setting DATA_DELETION_PROTECTION=False for a maintenance run.
DATA_DELETION_PROTECTION = os.getenv('DATA_DELETION_PROTECTION', str(not DEBUG)).lower() == 'true'

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True  # Enhanced security
SESSION_COOKIE_SAMESITE = 'Strict'  # Enhanced security
CSRF_COOKIE_SAMESITE = 'Strict'  # Enhanced security

CSRF_USE_SESSIONS = False
CSRF_COOKIE_AGE = 3600 * 24 * 7  # 7 days
SESSION_COOKIE_AGE = 3600 * 24 * 7

# --- File Upload Security ---
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10MB (increased for better UX)
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10MB (increased for better UX)
DATA_UPLOAD_MAX_NUMBER_FIELDS = 1000

# --- File Validation Configuration ---
MAX_UPLOAD_SIZE_MB = int(os.getenv('MAX_UPLOAD_SIZE_MB', '10'))
MAX_IMAGE_SIZE_MB = int(os.getenv('MAX_IMAGE_SIZE_MB', '10'))
MAX_VIDEO_SIZE_MB = int(os.getenv('MAX_VIDEO_SIZE_MB', '100'))
MAX_DOCUMENT_SIZE_MB = int(os.getenv('MAX_DOCUMENT_SIZE_MB', '20'))

ALLOWED_IMAGE_EXTENSIONS = os.getenv('ALLOWED_IMAGE_EXTENSIONS', 'jpg,jpeg,png,gif,webp,bmp').split(',')
ALLOWED_VIDEO_EXTENSIONS = os.getenv('ALLOWED_VIDEO_EXTENSIONS', 'mp4,webm,mov,avi,mkv').split(',')
ALLOWED_DOCUMENT_EXTENSIONS = os.getenv('ALLOWED_DOCUMENT_EXTENSIONS', 'pdf,doc,docx,txt,xls,xlsx').split(',')

# --- Cache Configuration ---
# Use REDIS_URL for production, fallback to LocMemCache for development
REDIS_URL = os.getenv('REDIS_URL', '')

if REDIS_URL:
    try:
        import django_redis  # noqa: F401
        CACHES = {
            'default': {
                'BACKEND': 'django_redis.cache.RedisCache',
                'LOCATION': REDIS_URL,
                'OPTIONS': {
                    'CLIENT_CLASS': 'django_redis.client.DefaultClient',
                    'CONNECTION_POOL_KWARGS': {'max_connections': 100},
                    'SOCKET_CONNECT_TIMEOUT': 5,
                    'SOCKET_TIMEOUT': 5,
                },
                'KEY_PREFIX': 'dalal',
                'TIMEOUT': 300,  # 5 minutes default
            }
        }
        SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
        SESSION_CACHE_ALIAS = 'default'
    except ImportError:
        # Fallback to LocMemCache if django-redis is not installed
        CACHES = {
            'default': {
                'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
                'LOCATION': 'dalal-cache',
            }
        }
        logger.warning("django-redis not installed - using LocMemCache (not recommended for production)")
else:
    # Local development fallback
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'dalal-cache',
        }
    }
    if not DEBUG:
        logger.warning("REDIS_URL not set - using LocMemCache (not recommended for production)")

# --- Celery (background tasks: schoolx notifications, scheduled jobs) ---
# Broker/backend default to REDIS_URL; set CELERY_BROKER_URL/CELERY_RESULT_BACKEND to override.
# CELERY_TASK_ALWAYS_EAGER=True runs tasks inline (useful for tests/local dev without a worker).
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL or 'memory://')
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL or 'cache+memory://')
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', str(DEBUG)).lower() == 'true'
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE

# --- Logging ---
LOG_DIR = BASE_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Minimal logging in production to avoid Railway rate limits
if DEBUG:
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'verbose': {
                'format': '{levelname} {asctime} {module} {message}',
                'style': '{',
            },
        },
        'handlers': {
            'file': {
                'level': 'INFO',
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': LOG_DIR / 'dalal.log',
                'maxBytes': 5 * 1024 * 1024,
                'backupCount': 5,
                'formatter': 'verbose',
                'encoding': 'utf-8',
            },
            'console': {
                'class': 'logging.StreamHandler',
                'formatter': 'verbose',
            },
        },
        'root': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
        },
        'loggers': {
            'django': {'handlers': ['console', 'file'], 'level': 'WARNING', 'propagate': False},
            'properties': {'handlers': ['console', 'file'], 'level': 'INFO', 'propagate': False},
        },
    }
else:
    # Production logging - ERROR and CRITICAL to console/file
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,  # Keep loggers for debugging
        'formatters': {
            'production': {
                'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            },
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'formatter': 'production',
            },
        },
        'root': {
            'handlers': ['console'],
            'level': 'ERROR',  # Log errors and critical issues in production
        },
        'loggers': {
            'django': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
            'properties': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
        },
    }

# --- Messages ---
from django.contrib.messages import constants as message_constants

MESSAGE_TAGS = {
    message_constants.DEBUG: 'info',
    message_constants.INFO: 'info',
    message_constants.SUCCESS: 'success',
    message_constants.WARNING: 'warning',
    message_constants.ERROR: 'error',
}

SITE_NAME = os.getenv('SITE_NAME', 'MUQANO')

# --- Social Authentication ---
# Disabled due to Django 4.2 compatibility issue with python-social-auth
AUTHENTICATION_BACKENDS = [
    'schoolx.accounts.backends.SchoolxBackend',
    'django.contrib.auth.backends.ModelBackend',
    # 'social_core.backends.google.GoogleOAuth2',
    # 'social_core.backends.facebook.FacebookOAuth2',
]

# SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = os.getenv('SOCIAL_AUTH_GOOGLE_OAUTH2_KEY', '').strip()
# SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = os.getenv('SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET', '').strip()
# SOCIAL_AUTH_FACEBOOK_KEY = os.getenv('SOCIAL_AUTH_FACEBOOK_KEY', '').strip()
# SOCIAL_AUTH_FACEBOOK_SECRET = os.getenv('SOCIAL_AUTH_FACEBOOK_SECRET', '').strip()

# تحديد ما إذا كانت مصادقة Google متاحة
# GOOGLE_AUTH_AVAILABLE = bool(SOCIAL_AUTH_GOOGLE_OAUTH2_KEY and SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET)
# FACEBOOK_AUTH_AVAILABLE = bool(SOCIAL_AUTH_FACEBOOK_KEY and SOCIAL_AUTH_FACEBOOK_SECRET)
GOOGLE_AUTH_AVAILABLE = False
FACEBOOK_AUTH_AVAILABLE = False

RAILWAY_PUBLIC_DOMAIN = os.getenv('RAILWAY_PUBLIC_DOMAIN', '')
if RAILWAY_PUBLIC_DOMAIN:
    BASE_URL = f'https://{RAILWAY_PUBLIC_DOMAIN}'
elif custom_domain:
    BASE_URL = f'https://{custom_domain}'
else:
    BASE_URL = 'http://127.0.0.1:8000'

SOCIAL_AUTH_GOOGLE_OAUTH2_SCOPE = [
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile',
]
SOCIAL_AUTH_GOOGLE_OAUTH2_EXTRA_DATA = ['first_name', 'last_name', 'picture']
SOCIAL_AUTH_GOOGLE_OAUTH2_REDIRECT_URI = f'{BASE_URL}/social/complete/google-oauth2/'

SOCIAL_AUTH_FACEBOOK_OAUTH2_SCOPE = ['email', 'public_profile']
SOCIAL_AUTH_FACEBOOK_OAUTH2_EXTRA_DATA = ['first_name', 'last_name', 'picture']
SOCIAL_AUTH_FACEBOOK_OAUTH2_REDIRECT_URI = f'{BASE_URL}/social/complete/facebook/'

SOCIAL_AUTH_CSRF_IGNORE = False  # Enhanced security - only use True if absolutely necessary
SOCIAL_AUTH_ALLOW_REDIRECT_URI_CHANGE = False  # Enhanced security - prevent redirect attacks
SOCIAL_AUTH_REDIRECT_IS_HTTPS = not DEBUG

SOCIAL_AUTH_PIPELINE = (
    'social_core.pipeline.social_auth.social_details',
    'social_core.pipeline.social_auth.social_uid',
    'social_core.pipeline.social_auth.auth_allowed',
    'social_core.pipeline.social_auth.social_user',
    'social_core.pipeline.user.get_username',
    'social_core.pipeline.user.create_user',
    'social_core.pipeline.social_auth.associate_user',
    'social_core.pipeline.social_auth.load_extra_data',
    'social_core.pipeline.user.user_details',
    'properties.social_auth.save_profile_picture',
    'properties.social_auth.save_social_data',
    'properties.social_auth.social_auth_error',
)

SOCIAL_AUTH_LOGIN_REDIRECT_URL = '/dashboard/'
SOCIAL_AUTH_LOGIN_ERROR_URL = '/login/'
SOCIAL_AUTH_NEW_ASSOCIATION_REDIRECT_URL = '/dashboard/'
SOCIAL_AUTH_DISCONNECT_REDIRECT_URL = '/settings/social/'

SOCIAL_AUTH_USER_MODEL = 'auth.User'
SOCIAL_AUTH_FORCE_RANDOM_USERNAME = False
SOCIAL_AUTH_USERNAME_IS_FULL_EMAIL = True
SOCIAL_AUTH_SLUGIFY_USERNAMES = 'lower'
SOCIAL_AUTH_SANITIZE_USERNAMES = True
SOCIAL_AUTH_REDIRECT_IS_HTTPS = True

# CORS Settings
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
if not DEBUG:
    CORS_ALLOW_ALL_ORIGINS = False
    cors_origins = _parse_csv_env('CORS_ALLOWED_ORIGINS')
    if custom_domain:
        cors_origins = _unique(cors_origins + [
            f'https://{custom_domain}',
            f'https://www.{custom_domain}',
        ])
    if railway_public_domain:
        cors_origins = _unique(cors_origins + [f'https://{railway_public_domain}'])
    if cors_origins:
        CORS_ALLOWED_ORIGINS = cors_origins

# Email Settings
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@daluailiraq.com')
SERVER_EMAIL = os.getenv('SERVER_EMAIL', 'admin@daluailiraq.com')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

# --- REST Framework Settings ---
REST_FRAMEWORK = {
    'DEFAULT_VERSIONING_CLASS': 'rest_framework.versioning.NamespaceVersioning',
    'DEFAULT_VERSION': 'v1',
    'ALLOWED_VERSIONS': ['v1'],
    'VERSION_PARAM': 'version',
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    'DEFAULT_THROTTLE_CLASSES': [],  # Disabled for local development
    'DEFAULT_THROTTLE_RATES': {
        'anon': '1000/hour',  # Increased for local development
        'user': '10000/hour',
        'auth': '10/minute',
        'login': '5/minute',
        'password-change': '5/minute',
        'password-reset': '5/minute',
    },
}

# --- FLMA JWT (SimpleJWT) ---
from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': False,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# --- Object Storage Configuration (S3/Cloudflare R2) ---
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', '')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
AWS_STORAGE_BUCKET_NAME = os.getenv('AWS_STORAGE_BUCKET_NAME', '')
AWS_S3_ENDPOINT_URL = os.getenv('AWS_S3_ENDPOINT_URL', '')  # For Cloudflare R2, DigitalOcean Spaces, etc.
AWS_S3_REGION_NAME = os.getenv('AWS_S3_REGION_NAME', 'us-east-1')
AWS_S3_CUSTOM_DOMAIN = os.getenv('AWS_S3_CUSTOM_DOMAIN', '')  # CDN domain

# Use S3 storage if configured, otherwise fallback to local filesystem
if all([AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_STORAGE_BUCKET_NAME]):
    DEFAULT_FILE_STORAGE = 'properties.storage_backends.S3Storage'
else:
    DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# --- Image Optimization Configuration ---
IMAGE_MAX_WIDTH = int(os.getenv('IMAGE_MAX_WIDTH', '1920'))
IMAGE_MAX_HEIGHT = int(os.getenv('IMAGE_MAX_HEIGHT', '1080'))
IMAGE_QUALITY = int(os.getenv('IMAGE_QUALITY', '85'))
IMAGE_ENABLE_WEBP = os.getenv('IMAGE_ENABLE_WEBP', 'True').lower() == 'true'
IMAGE_ENABLE_THUMBNAILS = os.getenv('IMAGE_ENABLE_THUMBNAILS', 'True').lower() == 'true'
IMAGE_THUMBNAIL_SIZE = (
    int(os.getenv('IMAGE_THUMBNAIL_WIDTH', '300')),
    int(os.getenv('IMAGE_THUMBNAIL_HEIGHT', '300'))
)

# --- Video Processing Configuration ---
VIDEO_MAX_SIZE_MB = int(os.getenv('VIDEO_MAX_SIZE_MB', '100'))
VIDEO_MAX_DURATION_SECONDS = int(os.getenv('VIDEO_MAX_DURATION_SECONDS', '600'))
VIDEO_ALLOWED_FORMATS = os.getenv('VIDEO_ALLOWED_FORMATS', 'mp4,webm,mov').split(',')
VIDEO_ENABLE_COMPRESSION = os.getenv('VIDEO_ENABLE_COMPRESSION', 'False').lower() == 'true'
VIDEO_COMPRESSION_QUALITY = os.getenv('VIDEO_COMPRESSION_QUALITY', 'medium')

# --- WebSocket Configuration (Production-ready) ---
USE_WEBSOCKETS = os.getenv('USE_WEBSOCKETS', 'False').lower() == 'true'
if USE_WEBSOCKETS:
    try:
        import channels  # noqa: F401
        if 'channels' not in INSTALLED_APPS:
            INSTALLED_APPS.insert(0, 'channels')
        ASGI_APPLICATION = 'dalal_project.asgi.application'
        
        # Use Redis ChannelLayer in production if REDIS_URL is available
        if os.getenv('REDIS_URL'):
            CHANNEL_LAYERS = {
                'default': {
                    'BACKEND': 'channels_redis.core.RedisChannelLayer',
                    'CONFIG': {
                        'hosts': [os.getenv('REDIS_URL')],
                    },
                },
            }
        else:
            # InMemoryChannelLayer is NOT suitable for production with multiple workers
            # Will cause WebSocket connection issues in production
            logger.error("REDIS_URL not set - WebSocket requires Redis in production for proper scaling")
            logger.error("InMemoryChannelLayer will cause issues with multiple workers/processes")
            logger.error("Set REDIS_URL environment variable to enable proper WebSocket support")
            # Disable WebSockets in production without Redis
            if not os.getenv('DEBUG', 'False').lower() == 'true':
                USE_WEBSOCKETS = False
                logger.warning("WebSockets disabled in production - requires REDIS_URL")
            else:
                # Allow InMemoryChannelLayer only in development
                logger.warning("Using InMemoryChannelLayer in development (not for production)")
                CHANNEL_LAYERS = {
                    'default': {
                        'BACKEND': 'channels.layers.InMemoryChannelLayer',
                    },
                }
    except ImportError:
        logger.warning("Channels not installed - WebSocket features disabled")
        USE_WEBSOCKETS = False

# --- Backup Configuration ---
BACKUP_STORAGE_BACKEND = os.getenv('BACKUP_STORAGE_BACKEND', 'local')  # 'local' or 's3'
BACKUP_RETENTION_DAYS = int(os.getenv('BACKUP_RETENTION_DAYS', '30'))
BACKUP_RETENTION_WEEKLY = int(os.getenv('BACKUP_RETENTION_WEEKLY', '4'))
BACKUP_RETENTION_MONTHLY = int(os.getenv('BACKUP_RETENTION_MONTHLY', '3'))

# --- SchoolX Configuration ---
SCHOOLX_URL_PREFIX = '/schoolx'
SCHOOLX_FRONTEND_ROOT = BASE_DIR / 'schoolx_frontend'

# --- ERP Configuration ---
ERP_FRONTEND_ROOT = BASE_DIR / 'erp_frontend'

