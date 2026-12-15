import os

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/3.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
from pathlib import Path
from django.core.management.utils import get_random_secret_key

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
MODEL_DIR = Path(BASE_DIR) / ".private"
RUN_DIR = Path(BASE_DIR) / "results"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    MODEL_DIR.mkdir(exist_ok=True, mode=0o700)
    secret = MODEL_DIR / "django.key"
    if not secret.exists():
        with secret.open("x") as f:
            f.write(get_random_secret_key())
    SECRET_KEY = secret.read_text().strip()
DEBUG = os.getenv("DJANGO_DEBUG") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 3600
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE = os.getenv("FRAUD_HTTPS") == "1"
DATA_UPLOAD_MAX_MEMORY_SIZE = 1048576
FILE_UPLOAD_MAX_MEMORY_SIZE = 524288

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "Remote_User",
    "Service_Provider",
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


ROOT_URLCONF = "a_multiperspective_fraud_detection.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "Template/htmls")],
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

WSGI_APPLICATION = "a_multiperspective_fraud_detection.wsgi.application"


# Database
# https://docs.djangoproject.com/en/3.0/ref/settings/#databases

# Local XAMPP credentials stay outside source control. Environment overrides win.
import json
sql_config = {}
sql_file = MODEL_DIR / "xampp.json"
if os.getenv("FRAUD_LOCAL") != "1" and sql_file.exists():
    sql_config = json.loads(sql_file.read_text(encoding="utf-8"))

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "a_multiperspective_fraud_detection",
        "USER": os.getenv("MYSQL_USER", sql_config.get("user", "root")),
        "PASSWORD": os.getenv("MYSQL_PASSWORD", sql_config.get("password", "")),
        "HOST": "127.0.0.1",
        "PORT": os.getenv("MYSQL_PORT", sql_config.get("port", "3306")),
        "OPTIONS": {"charset": "utf8mb4", "init_command": "SET sql_mode='STRICT_TRANS_TABLES'"},
    }
}


# Password validation
# https://docs.djangoproject.com/en/3.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/3.0/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_L10N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/3.0/howto/static-files/

STATIC_URL = "/static/"
STATICFILES_DIRS = [os.path.join(BASE_DIR, "Template/images")]
MEDIA_URL = "/media/"
MEDIA_ROOT = os.path.join(BASE_DIR, "Template/media")

STATIC_ROOT = os.path.join(BASE_DIR, "collected")

STATIC_URL = "/static/"

if os.getenv("FRAUD_LOCAL") != "1":
    MODEL_DIR = MODEL_DIR / "mysql"
    RUN_DIR = RUN_DIR / "mysql"
if os.getenv("FRAUD_LOCAL") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": MODEL_DIR / "lab.sqlite3",
            "OPTIONS": {"timeout": 20},
        }
    }
