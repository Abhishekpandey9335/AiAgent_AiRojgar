import os
from pathlib import Path

import dj_database_url
from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEBUG = os.getenv("DEBUG", "False").lower() == "true"
SECRET_KEY = os.getenv("SECRET_KEY") or get_random_secret_key()
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,.onrender.com").split(",")

INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.staticfiles",
                  "rest_framework", "rest_framework.authtoken", "jobs", "rag", "chats"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# Accounts and chat history. Set DATABASE_URL (free Postgres) in production so they are not lost.
DATABASES = {"default": dj_database_url.parse(
    os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'app.sqlite3').as_posix()}")}
# Job listings live in their own file, rebuilt by seed_jobs.
JOBS_DB = BASE_DIR / "jobs.sqlite3"
AUTH_PASSWORD_VALIDATORS = [{"NAME": f"django.contrib.auth.password_validation.{name}"} for name in
                            ("MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")]

# React build (frontend/dist) is served by Django itself, so one free service is enough.
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
STATIC_URL = "/static/"
WHITENOISE_ROOT = FRONTEND_DIST if FRONTEND_DIST.exists() else None

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle",
                                 "rest_framework.throttling.UserRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/min", "user": "120/min"},
    "NUM_PROXIES": 1,
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 4 * 1024 * 1024
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
