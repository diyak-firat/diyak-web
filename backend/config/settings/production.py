"""Canlı ve deneme ortamı. `manage.py check --deploy` temiz olmalıdır (CI'da denetlenir)."""

from .base import *  # noqa: F403
from .ortam import env, env_bool, env_list

DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Django, TLS'i sonlandıran ters vekilin (Caddy) arkasında çalışır.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Caddy her isteğe ziyaretçinin IP'sini X-Real-IP olarak yazar, ziyaretçinin gönderdiğini ezer (Caddyfile).
# web servisi dışarı açık olmadığından bu başlık yalnızca Caddy'den gelebilir.
ISTEMCI_IP_BASLIGI = env("DJANGO_ISTEMCI_IP_BASLIGI", "HTTP_X_REAL_IP")
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# HSTS preload bilinçli olarak kapalı: listeden çıkmak aylar sürer ve preload yalnızca ana alan
# adına uygulanabilir (site büyük olasılıkla firat.edu.tr'nin bir alt alan adında olacak).
SECURE_HSTS_PRELOAD = False
SILENCED_SYSTEM_CHECKS = [*SILENCED_SYSTEM_CHECKS, "security.W021"]  # noqa: F405
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
# 587: STARTTLS (varsayılan). 465: baştan TLS (SSL); sağlayıcı yalnızca bunu veriyorsa EMAIL_PORT=465.
EMAIL_USE_SSL = EMAIL_PORT == 465
EMAIL_USE_TLS = not EMAIL_USE_SSL
# SMTP yanıt vermezse istek bu kadar saniye sonra bırakılır; panelin çalışan süreçleri takılı kalmaz.
EMAIL_TIMEOUT = int(env("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = env("DJANGO_DEFAULT_FROM_EMAIL", "webmaster@localhost")
