import os
import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401, F403

# ---------------------------------------------------------------------------
# Core Production Security
# ---------------------------------------------------------------------------
DEBUG = False

SECRET_KEY = env('SECRET_KEY', default='')
if (
    not SECRET_KEY
    or len(SECRET_KEY) < 32
    or SECRET_KEY.startswith('django-insecure-')
):
    raise ImproperlyConfigured(
        'Production SECRET_KEY must be set to a secure random string (>= 32 chars) '
        'and must not use the django-insecure- development default.'
    )

# ---------------------------------------------------------------------------
# Host & CSRF Whitelisting
# ---------------------------------------------------------------------------
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])
RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '').strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        'ALLOWED_HOSTS must be configured in production (e.g. your-api.onrender.com).'
    )

CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f'https://{RENDER_EXTERNAL_HOSTNAME}'
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

# ---------------------------------------------------------------------------
# Strict CORS Configuration (Cloudflare Pages frontend + custom domain)
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS')
CORS_ALLOWED_ORIGIN_REGEXES = env.list('CORS_ALLOWED_ORIGIN_REGEXES', default=[])
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True

# ---------------------------------------------------------------------------
# Production Database (Neon Serverless PostgreSQL or Managed Postgres)
# ---------------------------------------------------------------------------
if not env('DATABASE_URL', default=''):
    raise ImproperlyConfigured(
        'DATABASE_URL environment variable must be set in production.'
    )

DATABASES = {
    'default': dj_database_url.config(
        env='DATABASE_URL',
        conn_max_age=600,
        conn_health_checks=True,
        ssl_require=True,
    )
}

if DATABASES['default'].get('ENGINE', '').endswith('postgresql'):
    db_options = DATABASES['default'].setdefault('OPTIONS', {})
    db_options.setdefault('connect_timeout', 10)

# ---------------------------------------------------------------------------
# Static & Media Files Storage (Django 5.1 STORAGES + WhiteNoise + Cloudinary)
# ---------------------------------------------------------------------------
# Static files are bundled at build time via `collectstatic` + WhiteNoise.
# Dynamic uploads in MEDIA_ROOT persist on Cloudinary CDN when configured
# (set CLOUDINARY_URL or CLOUDINARY_CLOUD_NAME/API_KEY/API_SECRET in Render).
STORAGES = {
    'default': {
        'BACKEND': (
            'apps.core.storage.CloudinaryMediaStorage'
            if USE_CLOUDINARY
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

# ---------------------------------------------------------------------------
# HTTPS & Security Hardening
# ---------------------------------------------------------------------------
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
# Exempt Render's internal HTTP health check from 301 HTTPS redirect so it gets 200 OK
SECURE_REDIRECT_EXEMPT = [r'^api/v1/health/?$']
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
X_FRAME_OPTIONS = 'DENY'

# HTTP Strict Transport Security (HSTS)
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# ---------------------------------------------------------------------------
# Production REST Framework: JSON Only (Disable Browsable API)
# ---------------------------------------------------------------------------
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
    'rest_framework.renderers.JSONRenderer',
]

# ---------------------------------------------------------------------------
# Production Logging (Stream to Render stdout/stderr without debug noise)
# ---------------------------------------------------------------------------
LOGGING['loggers']['apps']['level'] = env('APP_LOG_LEVEL', default='INFO')
LOGGING['loggers']['django']['level'] = env('DJANGO_LOG_LEVEL', default='INFO')

# ---------------------------------------------------------------------------
# Email — Resend HTTP API (via Anymail) with SMTP Fallback
# ---------------------------------------------------------------------------
# Render free web services restrict outbound SMTP; when RESEND_API_KEY is set,
# Anymail sends notifications over HTTPS using Resend's REST API.
# Otherwise, Django falls back to standard SMTP configuration.
RESEND_API_KEY = env('RESEND_API_KEY', default='').strip()

if RESEND_API_KEY:
    EMAIL_BACKEND = 'anymail.backends.resend.EmailBackend'
    ANYMAIL = {
        'RESEND_API_KEY': RESEND_API_KEY,
    }
    if not env('DEFAULT_FROM_EMAIL', default='').strip():
        DEFAULT_FROM_EMAIL = 'Muleta Sisay Portfolio <onboarding@resend.dev>'
else:
    EMAIL_BACKEND = env(
        'EMAIL_BACKEND',
        default='django.core.mail.backends.smtp.EmailBackend',
    )
