"""Tüm ortamlar için ortak ayarlar. Ortama özel olanlar development.py, production.py, test.py'de."""

from datetime import timedelta
from pathlib import Path

from .ortam import env, env_sayi, env_tarih

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "axes",
    "apps.accounts",
    "apps.denetim",
    "apps.etkinlikler",
    "apps.duyurular",
    "apps.ekip",
    "apps.formlar",
    "apps.kaynaklar",
    "apps.blog",
    "apps.panel",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "apps.panel.middleware.OturumSuresiMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Kilitli hesap yanıtını üretir; listenin sonunda durmalıdır.
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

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
                "django.template.context_processors.media",
                "apps.panel.baglam.menu",
            ],
        },
    },
]

# Veritabanı: PostgreSQL 17 (OPERASYON.md §3). Şifre dosyadan: DB_PASSWORD_FILE.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", "diyak"),
        "USER": env("DB_USER", "diyak"),
        "PASSWORD": env("DB_PASSWORD"),
        "HOST": env("DB_HOST", "db"),
        "PORT": env("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Kullanıcılar e-posta ile giriş yapar (PANEL.md §6).
AUTH_USER_MODEL = "accounts.Kullanici"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # kilitli hesabı şifre denetiminden önce durdurur
    "django.contrib.auth.backends.ModelBackend",
]
LOGIN_URL = "panel:giris"
LOGIN_REDIRECT_URL = "panel:ana"

# Panelin dışarıdan görünen adresi; e-postalardaki bağlantılar bundan üretilir.
PANEL_ADRESI = env("PANEL_ADRESI", "http://localhost:8000").rstrip("/")
# Herkese açık kayıt sayfalarının adresi (sitenin alan adı; panel adresi VPN arkasında olabilir).
# Paylaşım bağlantısı ve karekod bundan üretilir.
KAYIT_ADRESI = env("KAYIT_ADRESI", PANEL_ADRESI).rstrip("/")
# Formun doldurulan sayfası: aynı IP'den aynı forma pencere başına en fazla bu kadar gönderim.
# Kampüs ağında çok kişi aynı IP'yi paylaşır; sınır yalnızca kaba saldırıya karşıdır (K-28).
KAYIT_IP_SINIRI = int(env("KAYIT_IP_SINIRI", "300"))
# Ziyaretçinin IP'sinin okunacağı başlık (request.META adı). Boşsa REMOTE_ADDR kullanılır (yerel).
# Canlıda Django, Caddy'nin arkasındadır: REMOTE_ADDR herkes için Caddy'nin adresidir; ziyaretçinin
# IP'sini Caddy X-Real-IP'ye yazar (production.py). Yalnızca IP sınırı için kullanılır, saklanmaz.
ISTEMCI_IP_BASLIGI = env("DJANGO_ISTEMCI_IP_BASLIGI", "")
# Paneldeki "Sorun bildir": bildirim etkin Teknik sorumlulara gider; burada ayrıca sabit bir adres
# verilebilir (ör. teknik ekibin ortak kutusu). Kişi başına saatte en fazla SORUN_BILDIRIM_SINIRI.
SORUN_BILDIRIM_EPOSTASI = env("SORUN_BILDIRIM_EPOSTASI", "").strip()
SORUN_BILDIRIM_SINIRI = int(env("SORUN_BILDIRIM_SINIRI", "5"))
# Panelin e-postalarına verilen yanıtların gideceği adres (Reply-To). Gönderen adresinin gelen kutusu
# yoktur (noreply); yanıt bu adrese gider. Boşsa başlık eklenmez.
EPOSTA_YANIT_ADRESI = env("EPOSTA_YANIT_ADRESI", "").strip()
# Yönetim Kurulu'na giden "onay bekliyor" bildirimini almayacak adresler (virgülle). Başka kimse
# onaylıyorsa bildirimin kotadan yemesini önler; kişinin rolü ve yetkileri değişmez.
YK_BILDIRIMI_HARIC = frozenset(a.strip().lower() for a in env("YK_BILDIRIMI_HARIC", "").split(",") if a.strip())
# E-posta kotası (apps/panel/kota.py). SMTP sağlayıcısı (SenderTR) krediyi alıcı başına düşer. Boş bırakılan
# sınır uygulanmaz: kredi satın alınıp sınırlar kotanın çok üstüne çıkınca değerler boşaltılır.
# EPOSTA_KREDI: EPOSTA_KREDI_TARIHI günü sağlayıcının panelinde görünen kalan kredi; o günden beri gönderilenler
# düşülür (iki değer birlikte güncellenerek sayaç sağlayıcıyla eşitlenir). EPOSTA_KREDI_HATIRLATMA günü
# (veya sonra, bir kez) Teknik sorumlulara "kredi alın" e-postası gider.
EPOSTA_GUNLUK_SINIR = env_sayi("EPOSTA_GUNLUK_SINIR")
EPOSTA_AYLIK_SINIR = env_sayi("EPOSTA_AYLIK_SINIR")
EPOSTA_KREDI = env_sayi("EPOSTA_KREDI")
EPOSTA_KREDI_TARIHI = env_tarih("EPOSTA_KREDI_TARIHI")
EPOSTA_KREDI_HATIRLATMA = env_tarih("EPOSTA_KREDI_HATIRLATMA")
# Akşam özeti (apps/panel/ozet.py): onay bekleyen işler, silme istekleri ve düzeltme istekleri her gün bu
# saatte (Türkiye saati) tek e-postada; gece_zamanlayici çalıştırır.
OZET_SAATI = env("OZET_SAATI", "18:00")
# Gece görevleri (gece_zamanlayici): her gün bu saatte (Türkiye saati, SS:DD). Yedekler saat başında
# alındığından buçukta çalışır. İzleme adresi (healthchecks.io vb.) gizlidir, yalnızca sunucudaki .env'de.
GECE_SAATI = env("GECE_SAATI", "03:30")
GECE_IZLEME_ADRESI = env("GECE_IZLEME_ADRESI", "").strip()
# Panelde yayına etki eden işlemden sonra sitenin yeniden derlenmesi (deploy hook; K-39). Adres gizlidir,
# yalnızca sunucudaki .env'de tutulur. Boşsa derleme istenmez. Pencere içindeki işlemler birleşir.
SITE_DERLEME_ADRESI = env("SITE_DERLEME_ADRESI", "").strip()
SITE_DERLEME_PENCERESI = int(env("SITE_DERLEME_PENCERESI", "60"))
KAYIT_IP_PENCERESI = int(env("KAYIT_IP_PENCERESI", "600"))  # saniye

# 2FA (PANEL.md §9): TOTP, telefon uygulamasıyla. Hatalı kodlarda django-otp bekleme süresi uygular.
OTP_TOTP_ISSUER = "DİYAK Panel"

# Hatalı giriş kilidi (PANEL.md §9): aynı e-postayla 5 hatalı şifrede 30 dakika kilit.
# IP adresi saklanmaz (PANEL.md §6); kilit yalnızca e-postaya göre uygulanır.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_LOCKOUT_PARAMETERS = ["username"]
AXES_USERNAME_CALLABLE = "apps.panel.guvenlik.axes_kullanici_adi"
AXES_CLIENT_IP_CALLABLE = "apps.panel.guvenlik.ip_saklanmaz"
AXES_RESET_ON_SUCCESS = True
AXES_DISABLE_ACCESS_LOG = True
AXES_VERBOSE = False  # loglara e-posta yazılmasın
AXES_LOCKOUT_TEMPLATE = "panel/kilitli.html"
# axes.W006 "ip_address yok" uyarısı: IP bilinçli olarak saklanmıyor. Axes, aynı e-postaya ait
# denemeleri tarayıcı bilgisinden bağımsız toplar; tarayıcı değiştirerek kilit atlatılamaz
# (apps/panel/tests/test_giris.py).
SILENCED_SYSTEM_CHECKS = ["axes.W006"]

# Şifre en az 12 karakter, yaygın şifre listesi dahil (PANEL.md §9).
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Oturum: en fazla 8 saat veya 1 saat hareketsizlik, çerezler HttpOnly ve SameSite=Lax (PANEL.md §9).
# Her iki süre de apps.panel.middleware.OturumSuresiMiddleware ile sunucuda uygulanır.
SESSION_COOKIE_AGE = 8 * 60 * 60
PANEL_OTURUM_EN_UZUN = 8 * 60 * 60
PANEL_HAREKETSIZLIK = 60 * 60
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"

LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Adreslere sürüm eki: güncellenen panel betiği tarayıcı önbelleğinden eski haliyle gelmez.
    "staticfiles": {"BACKEND": "apps.panel.statik.SurumluStatikDepo"},
}

# Yüklenen herkese açık görseller (ekip fotoğrafları; K-27). Yerelde backend/media/, sunucuda
# `media` volume'ü. Canlıda Caddy sunar. Kişisel/özel dosyalar buraya konmaz (ARCHITECTURE.md).
MEDIA_URL = "/medya/"
MEDIA_ROOT = BASE_DIR / "media"
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

# API (K-23): yalnızca JSON, varsayılan izin KAPALI. Herkese açık uç noktalar görünüm
# düzeyinde açıkça AllowAny alır ve salt okunurdur.
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAdminUser"],
    "UNAUTHENTICATED_USER": None,
}

# Önbellek ve kısa ömürlü sayaçlar: Valkey/Redis (K-28). İstek sınırı sayaçları burada tutulur;
# IP adresi veritabanına yazılmaz (PANEL.md §6, §9).
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_URL", "redis://redis:6379/0"),
        "KEY_PREFIX": "diyak",
        "TIMEOUT": 300,
    }
}

# Loglara kişisel veri yazılmaz (PANEL.md §9). İstek gövdeleri loglanmaz.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    # Davet anahtarı gibi gizli adres parçaları kayda yazılmaz (config/kayit.py).
    "filters": {"gizli_yol": {"()": "config.kayit.GizliYolSuzgeci"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["gizli_yol"]}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"axes": {"level": "ERROR"}},
}
