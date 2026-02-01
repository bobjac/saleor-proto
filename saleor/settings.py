"""Django settings for AI Search POC.

This is a standalone configuration for running the AI search module
without the full Saleor codebase.
"""

import os
from pathlib import Path

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-poc-only-change-in-production-abc123xyz"
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get("DEBUG", "True").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "graphene_django",
    "django_celery_beat",
    # Saleor stub apps
    "saleor.account",
    "saleor.channel",
    "saleor.product",
    "saleor.order",
    # AI Search
    "saleor.ai_search",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "saleor.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "saleor.wsgi.application"

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://saleor:saleor@localhost:5432/saleor_ai_search"
)

# Parse DATABASE_URL
import dj_database_url

DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# Custom user model
AUTH_USER_MODEL = "account.User"

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# =============================================================================
# Celery Configuration
# =============================================================================

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

CELERY_TASK_ROUTES = {
    "saleor.ai_search.tasks.*": {"queue": "ai-search"},
}

# =============================================================================
# GraphQL Configuration
# =============================================================================

GRAPHENE = {
    "SCHEMA": "saleor.graphql.schema.schema",
    "MIDDLEWARE": [],
}

# =============================================================================
# AI Search Configuration
# =============================================================================

AI_SEARCH_PROVIDER = os.environ.get("AI_SEARCH_PROVIDER", "azure_openai")

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT = os.environ.get("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.environ.get("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-01")

# OpenAI Configuration (alternative)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

AI_SEARCH = {
    # Embedding settings
    "EMBEDDING_DIMENSIONS": 1536,
    "EMBEDDING_MODEL": os.environ.get("AI_SEARCH_EMBEDDING_MODEL", "text-embedding-3-large"),
    "CHAT_MODEL": os.environ.get("AI_SEARCH_CHAT_MODEL", "gpt-4o"),
    
    # Behavior
    "FALLBACK_THRESHOLD": float(os.environ.get("AI_SEARCH_FALLBACK_THRESHOLD", "0.5")),
    "MAX_QUERY_LENGTH": 500,
    "DEFAULT_RESULTS_LIMIT": 20,
    
    # Performance
    "BATCH_SIZE": 50,
    "CACHE_TTL_SECONDS": 3600,
    
    # Provider
    "PROVIDER": AI_SEARCH_PROVIDER,
}

# =============================================================================
# Logging Configuration
# =============================================================================

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
        },
        "saleor.ai_search": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
    },
}
