"""
Django settings for the AI-Based Deepfake Detection System.

This is a capstone/demo configuration. Before deploying to production,
replace SECRET_KEY, DEBUG, ALLOWED_HOSTS and the database credentials
with values from environment variables (see python-decouple usage below).
"""

from pathlib import Path
from decouple import config, Csv

BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------
# Core / Security
# --------------------------------------------------------------------
SECRET_KEY = config("SECRET_KEY", default="dev-only-secret-key-change-me")
DEBUG = config("DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",
    "widget_tweaks",

    "accounts",
    "detection",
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

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --------------------------------------------------------------------
# Database (MySQL)
# --------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": config("DB_NAME", default="deepfake_detector"),
        "USER": config("DB_USER", default="root"),
        "PASSWORD": config("DB_PASSWORD", default=""),
        "HOST": config("DB_HOST", default="127.0.0.1"),
        "PORT": config("DB_PORT", default="3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}

# --------------------------------------------------------------------
# Password validation
# --------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------
# i18n
# --------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------
# Static & Media
# --------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------
# Auth redirects
# --------------------------------------------------------------------
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "detection:dashboard"
LOGOUT_REDIRECT_URL = "home"

# --------------------------------------------------------------------
# Deepfake Detection System — project-specific configuration
# --------------------------------------------------------------------

# Upload constraints (configurable, per spec section 6 & 14)
MAX_IMAGE_UPLOAD_SIZE_MB = config("MAX_IMAGE_UPLOAD_SIZE_MB", default=10, cast=int)
MAX_VIDEO_UPLOAD_SIZE_MB = config("MAX_VIDEO_UPLOAD_SIZE_MB", default=100, cast=int)

ALLOWED_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]
ALLOWED_VIDEO_EXTENSIONS = [".mp4", ".avi", ".mov"]

ALLOWED_IMAGE_MIME_TYPES = ["image/jpeg", "image/png"]
ALLOWED_VIDEO_MIME_TYPES = ["video/mp4", "video/x-msvideo", "video/quicktime"]

# Video frame sampling (section 7) — analyse 1 frame every N frames,
# capped at MAX_FRAMES_TO_ANALYZE for practicality.
VIDEO_FRAME_SAMPLE_INTERVAL = config("VIDEO_FRAME_SAMPLE_INTERVAL", default=15, cast=int)
MAX_FRAMES_TO_ANALYZE = config("MAX_FRAMES_TO_ANALYZE", default=40, cast=int)

# Risk classification thresholds (section 11) — project-defined, not a
# universal standard. Confidence is the model's probability that the
# media is manipulated.
RISK_THRESHOLDS = {
    "LOW_MAX": 0.35,     # confidence < 0.35  -> Low risk
    "MEDIUM_MAX": 0.65,  # 0.35 <= confidence < 0.65 -> Medium risk
                         # confidence >= 0.65 -> High risk
}

# AI model configuration (section 8)
# Set AI_MODEL_MODE to "real" once a trained model file is available at
# MODEL_PATH. Until then the system runs in clearly-labelled DEMO mode
# and must never present mock output as a genuine AI result.
AI_MODEL_MODE = config("AI_MODEL_MODE", default="demo")  # "demo" or "real"
MODEL_PATH = config("MODEL_PATH", default=str(BASE_DIR / "ai_model" / "trained_model" / "deepfake_cnn.h5"))
FACE_CASCADE_PATH = config(
    "FACE_CASCADE_PATH",
    default="haarcascade_frontalface_default.xml",  # resolved via cv2.data.haarcascades at runtime
)



# Password Reset Email Configuration


# Gmail SMTP Configuration

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = config("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD")

DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
EMAIL_TIMEOUT = 20
