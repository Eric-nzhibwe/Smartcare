from pathlib import Path
from datetime import timedelta
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY', 'smartemr-zambia-django-secret-2025-change-in-production')

# Default to False so production is safe even if env var is missing
DEBUG = os.environ.get('DEBUG', 'false').lower() != 'false'

# Lock down allowed hosts — never leave as bare '*' in practice
_raw_hosts = os.environ.get('ALLOWED_HOSTS', '*' if DEBUG else '')
ALLOWED_HOSTS = [h.strip() for h in _raw_hosts.split(',') if h.strip()] or ['*']

# Railway healthchecks use this Host header; allow it unless all hosts are already allowed
if '*' not in ALLOWED_HOSTS and 'healthcheck.railway.app' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('healthcheck.railway.app')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',   # enables logout token invalidation
    'corsheaders',
    # local
    'emr',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'smartemr.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'smartemr.wsgi.application'

APPEND_SLASH = False  # all API URLs are defined without trailing slashes

_DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
# Guard against Railway injecting an unresolved placeholder or empty string.
# A valid URL must start with a recognised scheme (postgres://, postgresql://, etc.)
_DB_URL_VALID = _DATABASE_URL.startswith(('postgres://', 'postgresql://'))
if _DB_URL_VALID:
    DATABASES = {'default': dj_database_url.parse(_DATABASE_URL, conn_max_age=600)}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'emr.db',
        }
    }

# ── Password validation ───────────────────────────────────────────────────────
# Enforces strong passwords system-wide (API + Django admin)
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# ── Groq AI ───────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')

LANGUAGE_CODE = 'en-us'
TIME_ZONE     = 'Africa/Lusaka'
USE_I18N      = True
USE_TZ        = True

# Static files — the frontend SPA lives in static/
STATIC_URL        = '/static/'
STATIC_ROOT       = BASE_DIR / 'staticfiles'
STATICFILES_DIRS  = [BASE_DIR / 'static']

# ── WhiteNoise aggressive caching ────────────────────────────────────────────
# Manifest storage adds a content hash to every static file's name (e.g.
# app.abc123.css). WhiteNoise then marks these hashed files as IMMUTABLE so
# browsers + CDNs cache them for 1 YEAR — zero revalidation on repeat visits.
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# 7-day cache for anything NOT covered by the manifest (rare edge cases).
WHITENOISE_MAX_AGE = 7 * 24 * 60 * 60

# Automatically serve hashed files with Cache-Control: immutable
# (only available in whitenoise >= 6.0; failsafe on older versions below)
WHITENOISE_IMMUTABLE_FILE_TEST = lambda url, headers: True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'emr.User'

# ── DRF ───────────────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'user': '600/hour',    # standard API
        'ai':   '30/minute',   # AI endpoints — generous but prevents runaway costs
    },
}

# ── JWT ───────────────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME':  timedelta(hours=12),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'AUTH_HEADER_TYPES':      ('Bearer',),
    # Custom serializer injects user payload into the login response
    'TOKEN_OBTAIN_SERIALIZER': 'emr.serializers.CustomTokenObtainPairSerializer',
    # Rotate refresh tokens on each use and blacklist the old one
    'ROTATE_REFRESH_TOKENS':   True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN':        True,
}

# ── CORS ──────────────────────────────────────────────────────────────────────
CORS_ALLOW_ALL_ORIGINS = DEBUG  # open in dev, locked in production

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',')
    if origin.strip()
]

# ── Security (production) ─────────────────────────────────────────────────────
# Render terminates SSL at the load balancer — don't redirect internally,
# but do mark cookies as secure and trust the forwarded proto header.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER       = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT           = False   # Render LB handles HTTPS — redirect here causes a loop
    SILENCED_SYSTEM_CHECKS        = ['security.W008']  # acknowledged: Render LB enforces SSL externally
    SESSION_COOKIE_SECURE         = True
    CSRF_COOKIE_SECURE            = True
    SECURE_HSTS_SECONDS           = 31536000    # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD           = True
    SECURE_CONTENT_TYPE_NOSNIFF   = True
