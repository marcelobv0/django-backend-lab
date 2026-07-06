"""
Base Django settings.

Layout mirrors the team's cookiecutter-style setup: a ``config`` project
package with a settings split (``settings`` = base, ``local``/``production``
override it), local apps under ``apps/`` and referenced as ``apps.<name>``,
and every knob driven by the environment through ``django-environ``.

This repo is a *knowledge showcase*, so the heavier infra (Celery, S3, JWT,
allauth) has been trimmed. What's left is the minimum needed to run the four
demos: DRF, CORS, django-filter and Postgres.
"""

from pathlib import Path

import environ

# config/settings/settings.py -> config/settings -> config -> BASE_DIR
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
# Load a local .env if present (never committed). Everything below still has a
# sensible default so the project runs with zero configuration.
env_file = BASE_DIR / ".env"
if env_file.exists():
    env.read_env(str(env_file))

# A throwaway dev default keeps `runserver` working out of the box. Always set
# DJANGO_SECRET_KEY in any real deployment.
SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    default="django-insecure-dev-key-do-not-use-in-production",
)
DEBUG = env.bool("DJANGO_DEBUG", default=True)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["*"])


# Applications
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
    "django_filters",
]
# Local apps live under apps/ and are referenced by their full path; the app
# label defaults to the last component (e.g. "apps.geo" -> label "geo").
LOCAL_APPS = [
    "apps.core",
    "apps.nplusone",
    "apps.routing",
    "apps.geo",
]
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Database
# Configured through DATABASE_URL (django-environ). Defaults to a local Postgres
# so the project is Postgres-first; docker compose (local.yml) wires this up for
# you. Point DATABASE_URL at anything env.db() understands to override, e.g.
# sqlite:///db.sqlite3 for a dependency-free spin.
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgres://lab:lab@localhost:5432/backend_lab",
    ),
}
# Wrap each request in a transaction and keep connections warm.
DATABASES["default"]["ATOMIC_REQUESTS"] = True
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS — open in DEBUG so a local React frontend or the browsable API can call
# the endpoints without ceremony. Lock this down in production.
CORS_ALLOW_ALL_ORIGINS = env.bool("CORS_ALLOW_ALL_ORIGINS", default=DEBUG)
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# Django REST Framework
REST_FRAMEWORK = {
    # Public showcase: no auth required to poke the endpoints.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}
