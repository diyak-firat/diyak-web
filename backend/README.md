# Backend: yönetim paneli ve API

Django yönetim paneli ve API. Plan ve kurallar:

- Teknoloji seçimleri, roller, güvenlik ve KVKK: [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md)
- Veritabanı, yedekleme, yayın ve kurtarma: [docs/OPERASYON.md](../docs/OPERASYON.md)
- Yönetim paneli, formlar ve uygulama sırası: [docs/PANEL.md](../docs/PANEL.md)

Panelin ekranları: duyurular ve etkinlikler, formlar ve yanıtlar, blog, ekip, kaynaklar, onay, kullanıcılar, işlem kaydı, Yardım. Herkese açık kayıt sayfaları (`/kayit/<slug>/`) ve sitenin derlemede okuduğu salt okunur API (`/api/duyurular/`, `/api/blog/`, `/api/ekip/`, `/api/kaynaklar/`, `/api/saglik/`) aynı uygulamadadır.

## Yerelde çalıştırma (Docker)

Repo kökünde, bir kez:

```bash
cp .env.example .env            # COMPOSE_FILE ile geliştirme eklentisini açar
sed -i "s/^DIYAK_UID=.*/DIYAK_UID=$(id -u)/;s/^DIYAK_GID=.*/DIYAK_GID=$(id -g)/" .env
mkdir -p secrets && chmod 700 secrets
openssl rand -base64 48 | tr -d '\n' > secrets/db_password.txt
openssl rand -base64 48 | tr -d '\n' > secrets/django_secret_key.txt
```

Sonra:

```bash
docker compose up -d                              # PostgreSQL, Valkey, Django, gece görevleri (http://localhost:8000)
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py ilk_yonetici ben@ornek.org --bitis 2027-10-31 --eposta-gonderme
docker compose run --rm web pytest                # testler
docker compose run --rm web python manage.py makemigrations
```

`ilk_yonetici` bir davet bağlantısı yazar (yerelde e-postalar konsola düşer). Bağlantıyı açıp şifre belirleyin, telefonunuzdaki doğrulama uygulamasıyla 2FA'yı kurun: panel http://localhost:8000/ adresindedir. Django Admin de 2FA ister; teknik hesaba `is_staff`/`is_superuser` gerekiyorsa `createsuperuser` ile açın ve ilk girişi panelin `/giris/` sayfasından yapıp 2FA'yı orada kurun.

Kod `backend/` klasöründen konteynere bağlıdır; değişiklikler sunucuyu yeniden başlatmadan görünür.

> **`docker compose down -v` çalıştırmayın.** `-v` veritabanını siler. Durdurmak için `docker compose down` yeterli. Yerel veritabanını sıfırlamak gerekirse önce AGENTS.md'deki yerel yedek komutunu çalıştırın.

## Docker olmadan (yalnızca testler)

[uv](https://docs.astral.sh/uv/) ve erişilebilir bir PostgreSQL gerekir:

```bash
cd backend
uv sync
DB_HOST=127.0.0.1 DB_PASSWORD=... uv run pytest
```

## Yerel tanıtım verisi

Panelin ve sitenin bütün özelliklerini sahte içerikle görmek için (duyurular, etkinlikler, formlar ve yanıtlar, blog, kaynaklar ve ekip **silinir**; önce AGENTS.md'deki yerel yedeği alın):

```bash
docker compose run --rm web python manage.py tanitim_verisi --sil-ve-kur
python3 araclar/yerel_site.py      # panelde yayımlananı http://localhost:4400'de gösterir
```

## Dosyalar

```
backend/
├── pyproject.toml, uv.lock   Bağımlılıklar (uv ile kilitli; eklemeden önce sorulur)
├── Dockerfile                prod (gunicorn, yetkisiz kullanıcı) ve dev (test araçları) hedefleri
├── config/settings/          base · development · test · production; ayarlar ortam değişkenlerinden
│                             (gizli bilgiler AD_FILE ile dosyadan: ortam.py)
├── config/api.py             /api/saglik/ (izleme servisi için)
├── apps/accounts/            Kullanici (e-posta ile giriş), dönemlik RolAtamasi, Davet
│                             yetki.py: panel yetki kuralları · servisler.py: davet ve rol işlemleri
│   └── management/commands/  ilk_yonetici, gece_gorevleri, gece_zamanlayici,
│                             kullanilmayan_dosyalar, silinen_dosyalari_geri_al
├── apps/onay/                Ortak onay akışı: onaya gönder, onayla, düzeltme iste, geri çek
├── apps/duyurular/           Duyuru; temizle.py: gövdenin nh3 ile temizliği; servisler.py: düzenleme kuralları
├── apps/etkinlikler/         Duyuruya bağlı etkinlik (K-31)
├── apps/formlar/             Form, alanlar, yanıtlar; kayit.py: herkese açık form sayfası ve spam koruması
├── apps/blog/                Blog yazıları, kod blokları (K-40)
├── apps/ekip/                Dönem, Grup, Kisi, Degisiklik (onaylı donmuş hal); foto.py: Pillow işleme (K-27)
├── apps/kaynaklar/           Yayın, veri kümesi, araç; sıralama ve silme istekleri (K-36)
├── apps/denetim/             IslemKaydi ve kaydet() (kişisel veri yazılmaz)
├── apps/panel/               Panel ekranları, giriş ve 2FA (django-otp), kilit (django-axes), Yardım;
│                             erisim.py: her panel görünümü panel_gerekli ile sarılır
│                             templates/panel/yardim/: Yardım anlatımları · static/panel/: stiller
├── apps/medya_temizligi.py   Kullanılmayan yüklenmiş dosyaların bulunması ve _silinenler/'e taşınması
├── apps/site_derleme.py      Yayın sonrası site derlemesini isteme (deploy hook, K-39)
├── editor/                   Panel metin editörü kaynağı (Tiptap, K-26); derlenmiş hali
│                             apps/panel/static/panel/editor.js. Değiştirince: npm ci && npm run build
├── conftest.py               Ortak test fixture'ları (sahte kullanıcı ve roller)
└── tests/                    Ayar ve uç nokta testleri (uygulama testleri apps/*/tests/ altında)
```

Repo kökündeki `docker-compose.yml` sunucuda da kullanılan servis tanımıdır; `docker-compose.dev.yml` yalnızca yerel geliştirme içindir (K-24).

## Kurallar

- Django 5.2 LTS, Python 3.13, PostgreSQL 17.
- Ayarlar ortam değişkenlerinden okunur. Gizli bilgi kodda yer almaz; sunucuda `secrets/` altındaki dosyalardan gelir.
- Her model değişikliği migration ile gelir. Migration dosyaları repoya eklenir. Migration içeren her yayından önce elle yedek alınır (AGENTS.md, OPERASYON.md).
- Her yeni görünüm ve uç nokta için yetkisiz erişim testi yazılır.
- CI (`.github/workflows/backend.yml`): eksik migration denetimi, pytest, `check --deploy`, Bandit; `ops/` betiklerinin testi ve shellcheck.
- Panelde kullanıcıyı etkileyen her değişiklikte Yardım anlatımları güncellenir (AGENTS.md).
