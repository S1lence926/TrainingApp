import os
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


BASE_DIR = Path(__file__).resolve().parent.parent


def env_list(name, default=""):
    return [
        item.strip()
        for item in os.environ.get(name, default).split(",")
        if item.strip()
    ]


def vercel_host(value):
    return (
        value.strip()
        .removeprefix("https://")
        .removeprefix("http://")
        .rstrip("/")
    )


IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_URL"))

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-this-key-before-production",
)
DEBUG = os.environ.get(
    "DJANGO_DEBUG", "False" if IS_VERCEL else "True"
).lower() in {"1", "true", "yes"}

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1]"
)

# Vercel подставляет актуальный домен деплоя в VERCEL_URL,
# а production-домен — в VERCEL_PROJECT_PRODUCTION_URL.
for env_name in (
    "VERCEL_URL",
    "VERCEL_BRANCH_URL",
    "VERCEL_PROJECT_PRODUCTION_URL",
):
    host = vercel_host(os.environ.get(env_name, ""))
    if host:
        ALLOWED_HOSTS.append(host)

if IS_VERCEL:
    # Разрешает любой preview/production-домен вида *.vercel.app.
    ALLOWED_HOSTS.append(".vercel.app")

ALLOWED_HOSTS = list(dict.fromkeys(ALLOWED_HOSTS))

# Django за обратным прокси Vercel: HTTPS определяется по заголовку.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
if IS_VERCEL:
    CSRF_TRUSTED_ORIGINS += [
        f"https://{host}"
        for host in ALLOWED_HOSTS
        if host not in {"127.0.0.1", "localhost", "[::1]"}
        and not host.startswith(("*", "."))
    ]
    CSRF_TRUSTED_ORIGINS.append("https://*.vercel.app")
    CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(CSRF_TRUSTED_ORIGINS))

if IS_VERCEL and not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "gym",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "gym.middleware.DemoDatabaseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "fitness_club.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "fitness_club.wsgi.application"
ASGI_APPLICATION = "fitness_club.asgi.application"

# Все параметры подключения к PostgreSQL задаются через переменные окружения.
# На Vercel удобнее DATABASE_URL (Neon, Supabase, Vercel Postgres).
POSTGRES_DB = os.environ.get("POSTGRES_DB", "fitness_club_db")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "fitness_club_user")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "change-me")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "127.0.0.1")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_ENV_SET = any(
    os.environ.get(name)
    for name in (
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
    )
)

DATABASE_URL_ENV_NAMES = (
    "DATABASE_URL",
    "POSTGRES_URL",
    "POSTGRES_URL_NON_POOLING",
    "POSTGRES_PRISMA_URL",
    "DATABASE_URL_UNPOOLED",
    "NEON_DATABASE_URL",
)
DB_URL_SOURCE = next(
    (name for name in DATABASE_URL_ENV_NAMES if os.environ.get(name)),
    None,
)
DATABASE_URL = os.environ.get(DB_URL_SOURCE) if DB_URL_SOURCE else None

# Временный демо-режим для Vercel: если облачная БД не подключена,
# используем SQLite в /tmp. Данные живут до холодного старта функции.
DEMO_SQLITE = IS_VERCEL and not DATABASE_URL and not POSTGRES_ENV_SET

if DATABASE_URL:
    parsed = urlparse(DATABASE_URL)
    query = parse_qs(parsed.query)
    sslmode = (
        query.get("sslmode", [None])[-1]
        or os.environ.get("POSTGRES_SSLMODE")
        or ("require" if IS_VERCEL else None)
    )
    options = {"sslmode": sslmode} if sslmode else {}
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(parsed.path.lstrip("/")),
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "",
            "PORT": str(parsed.port) if parsed.port else "",
            "OPTIONS": options,
        }
    }
elif DEMO_SQLITE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.path.join(
                tempfile.gettempdir(), "trainingapp-demo.sqlite3"
            ),
            "OPTIONS": {"timeout": 20},
        }
    }
    # Куки-сессии позволяют оставаться в аккаунте между инстансами,
    # даже если SQLite-файл живёт только в /tmp одного инстанса.
    SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": POSTGRES_DB,
            "USER": POSTGRES_USER,
            "PASSWORD": POSTGRES_PASSWORD,
            "HOST": POSTGRES_HOST,
            "PORT": POSTGRES_PORT,
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru"
TIME_ZONE = "Asia/Almaty"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# На Vercel сборка collectstatic не выполняется, поэтому WhiteNoise
# ищет файлы напрямую через STATICFILES_FINDERS.
WHITENOISE_USE_FINDERS = IS_VERCEL
WHITENOISE_MAX_AGE = 60 * 60 * 24 * 30
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "workout_list"
LOGOUT_REDIRECT_URL = "workout_list"
