"""
Configuration Django de Hakimi Shop.

Les valeurs sensibles se règlent par variables d'environnement
(voir le fichier .env.example à la racine du projet).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=None):
    return os.environ.get(name, default)


SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-insecure-change-me-hakimi-shop-0123456789")
DEBUG = env("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "*").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
# Render donne l'adresse publique du site : on l'autorise automatiquement
RENDER_HOST = env("RENDER_EXTERNAL_HOSTNAME", "")
if RENDER_HOST:
    if "*" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.sitemaps",
    "shop",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "hakimi.urls"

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
                "shop.context_processors.shop_globals",
            ],
        },
    },
]

WSGI_APPLICATION = "hakimi.wsgi.application"

# En ligne : PostgreSQL (variable DATABASE_URL fournie par l'hébergeur). Sur le PC : SQLite.
if env("DATABASE_URL"):
    import dj_database_url

    DATABASES = {"default": dj_database_url.parse(env("DATABASE_URL"), conn_max_age=600, conn_health_checks=True)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}},
]

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Djibouti"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Captures de paiement & photos clients : jamais servies publiquement
PRIVATE_MEDIA_ROOT = Path(env("PRIVATE_MEDIA_ROOT", BASE_DIR / "private_media"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "shop:login"
LOGIN_REDIRECT_URL = "shop:home"
LOGOUT_REDIRECT_URL = "shop:home"

FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

if not DEBUG:
    SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "0"))
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --------------------------------------------------------------------------
# Hakimi Shop
# --------------------------------------------------------------------------
SHOP_NAME = "Hakimi Shop"
# Numéro WhatsApp de l'administrateur (format international, sans + ni espaces)
SHOP_ADMIN_WHATSAPP = env("SHOP_ADMIN_WHATSAPP", "25377171923")
SHOP_PHONE_DISPLAY = env("SHOP_PHONE_DISPLAY", "+253 77 17 19 23")
SHOP_SNAPCHAT = env("SHOP_SNAPCHAT", "hak.abonnement")
SHOP_EMAIL = env("SHOP_EMAIL", "hakimiabonnement0@gmail.com")
SHOP_CURRENCY = "FDJ"

# Notification WhatsApp automatique de l'admin (optionnel).
# Option 1 — CallMeBot (gratuit) : https://www.callmebot.com/blog/free-api-whatsapp-messages/
CALLMEBOT_APIKEY = env("CALLMEBOT_APIKEY", "")
# Option 2 — WhatsApp Cloud API (Meta)
WHATSAPP_CLOUD_TOKEN = env("WHATSAPP_CLOUD_TOKEN", "")
WHATSAPP_CLOUD_PHONE_ID = env("WHATSAPP_CLOUD_PHONE_ID", "")
# Assistant du site (IA). Toute API compatible OpenAI convient. Sans clé, il répond quand même
# aux questions courantes et renvoie vers WhatsApp.
#   Gemini (gratuit) : AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai  AI_MODEL=gemini-3.1-flash-lite
#   Groq (gratuit)   : AI_BASE_URL=https://api.groq.com/openai/v1                           AI_MODEL=openai/gpt-oss-120b
#   Grok (payant)    : AI_BASE_URL=https://api.x.ai/v1
AI_API_KEY = env("AI_API_KEY", "")
AI_BASE_URL = env("AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
AI_MODEL = env("AI_MODEL", "gemini-3.1-flash-lite")
AI_TIMEOUT = int(env("AI_TIMEOUT", "20"))
AI_DAILY_LIMIT = int(env("AI_DAILY_LIMIT", "300"))      # appels à l'IA par jour et par processus
AI_PER_IP = int(env("AI_PER_IP", "12"))                 # appels à l'IA par visiteur et par 10 minutes

# URL publique du site (pour mettre un lien vers la commande dans le message)
SHOP_PUBLIC_URL = env("SHOP_PUBLIC_URL", f"https://{RENDER_HOST}" if RENDER_HOST else "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"shop": {"handlers": ["console"], "level": "INFO"}},
}
