"""Local development overrides. Use with DJANGO_SETTINGS_MODULE=config.settings.local."""

from config.settings.settings import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
