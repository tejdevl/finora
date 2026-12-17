"""Fail closed. Use only behind Finora's private TLS proxy."""
import ipaddress
import re

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403


def required(name, minimum=1):
    value = os.environ.get(name, "").strip()
    if len(value) < minimum or value.lower().startswith(("replace", "change", "example")):
        raise ImproperlyConfigured(f"Configure {name}")
    return value


PRODUCTION = VERIFY_EMAIL = True
if DEBUG or len(set(required("DJANGO_SECRET_KEY", 50))) < 12:
    raise ImproperlyConfigured("Unsafe production settings")
domain = required("FINORA_HOST")
if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", domain):
    raise ImproperlyConfigured("Expected a single DNS host")
ALLOWED_HOSTS = [domain]
FRONTEND_URL = "https://" + domain
CORS_ALLOWED_ORIGINS = []
CSRF_TRUSTED_ORIGINS = [FRONTEND_URL]
TRUSTED_PROXY = str(ipaddress.ip_address(required("TRUSTED_PROXY")))
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Strict"
SESSION_COOKIE_AGE = 1800
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_PRELOAD = True
SECURE_REFERRER_POLICY = "no-referrer"
CONTENT_POLICY = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                  "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
                  "frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
REDIS_PASSWORD = required("REDIS_PASSWORD", 24)
required("PGPASSWORD", 24)
required("PGHOST")
if not re.fullmatch(r"[A-Za-z0-9_-]+", REDIS_PASSWORD):
    raise ImproperlyConfigured("Use URL-safe Redis secrets")
DATABASES["default"]["OPTIONS"] = {"connect_timeout": 5, "options": "-c statement_timeout=60000"}
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = required("EMAIL_HOST")
DEFAULT_FROM_EMAIL = required("DEFAULT_FROM_EMAIL")
# Never serialize request objects or uncaught exception details to logs or mail.
LOGGING = {"version": 1, "disable_existing_loggers": True,
           "handlers": {"discard": {"class": "logging.NullHandler"}},
           "root": {"handlers": ["discard"]}}
