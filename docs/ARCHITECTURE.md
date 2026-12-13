# Mimari

Bu belge sitenin teknik yapısını ve teknoloji seçimlerini anlatır. Kararların gerekçeleri [DECISIONS.md](DECISIONS.md) dosyasında.

## Hedefler

1. **Dayanıklılık:** Her yıl değişen yönetimlere rağmen site yaşamaya devam etmeli. Kod sıkıcı, yaygın ve iyi belgelenmiş teknolojilerle yazılır, yeni gelen biri kısa sürede devralabilir.
2. **Ölçeklenebilirlik:** Topluluk ulusal ölçeğe büyüse de (on binlerce kullanıcı, başvuru dönemlerinde birkaç yüz eşzamanlı istek) mimari değişmeden büyüyebilmeli.
3. **Güvenlik ve KVKK:** Üye ve başvuru verisi kişisel veridir. Yetkisiz erişime ve veri sızıntısına karşı baştan tasarlanır.
4. **Agent dostu:** Kodun büyük kısmı Claude Code gibi agent'larla yazılacak. Bu yüzden yaygın framework'ler, açık klasör yapısı, güncel dokümanlar ve otomatik denetimler tercih edilir.

## Genel görünüm

```
                   ┌──────────────────────────────────┐
  Ziyaretçi ─────▶ │ Site: <alan-adi>                  │  Cloudflare Pages, statik HTML
                   │ Astro'nun derlediği sayfalar       │  (gündem, blog, ekip, kaynaklar)
                   └──────────────────────────────────┘
                                  ▲ derleme sırasında /api/… okunur (K-38)
                                  │ panelde yayın → deploy hook (K-39)
  Yönetim ekibi ──▶ panel.<alan-adi> ┐
                                     ├─▶ Caddy (TLS) ─▶ Django (gunicorn) ─▶ PostgreSQL
  Form dolduran ──▶ form.<alan-adi>  ┘   yurt içi VPS     │                 ─▶ Valkey (önbellek, sayaç)
                                                          ├─ media volume (yüklenen dosyalar)
                                                          └─ gece: gece görevleri (03:30)
```

Panel ve form adresleri Cloudflare'de "DNS only"dır: form verisi Cloudflare'den geçmez, doğrudan yurt içindeki sunucuya gelir (K-42).

## Site

| Katman | Seçim |
| --- | --- |
| Framework | **Astro 7**, `output: 'static'` |
| Dil | TypeScript (strict) |
| Stil | Sade CSS + tasarım değişkenleri (`src/styles/tokens.css`). UI kit yok |
| Yazı tipleri | `@fontsource` paketleriyle kendi sunucumuzdan (Google Fonts'a istek yok) |
| İçerik | Derlemede panelin API'sinden (`DIYAK_API`); API yoksa `src/content/` ve `src/data/` altındaki örnek dosyalardan |
| Kod renklendirme | Shiki, derleme sırasında (blog) |
| JavaScript | Yalnızca küçük, bağımsız betikler: mobil menü, kaydırınca gizlenen üst menü, gündem ve blog süzgeci, kopyala düğmeleri |
| Yayın | Cloudflare Pages: main'e birleşen her commit ve panelde yapılan her yayın siteyi yeniden derler; her PR için önizleme linki üretilir |
| Alan adı | Topluluğun kendi alan adı (ör. `diyak.org.tr`, K-42) |
| Paket yöneticisi | npm, `package-lock.json` repoda |
| Node | 22 LTS (`.nvmrc`) |

### Klasör yapısı

```
frontend/
├── astro.config.mjs
├── public/                 Olduğu gibi kopyalanan dosyalar
│   ├── favicon.svg, og.png
│   ├── belgeler/           Tüzük (PDF)
│   └── logolar/            FÜ logosu
└── src/
    ├── config/site.ts      Site adı, iletişim, sosyal bağlantılar, üye kayıt formu adresi
    ├── i18n/               tr.ts, en.ts: sabit metinler ve menü; index.ts: dil ve sayfa eşleri (K-45)
    ├── content.config.ts   İçerik koleksiyonları ve şemaları (API veya dosya)
    ├── content/            gundem/, blog/: örnek Markdown dosyaları
    ├── data/               ekip.json, kaynaklar.json: örnek dosyalar
    ├── lib/                api.mjs (API'den okuma, medyayı kopyalama), tarih, etiket, kod yardımcıları
    ├── styles/             tokens.css, global.css
    ├── layouts/            BaseLayout.astro
    ├── components/         Header, Footer, Logo ve bölüm bileşenleri (home, gundem, blog, ekip, kaynaklar)
    ├── components/sayfalar/ Ekip ve Kaynaklar sayfalarının iki dilde ortak gövdesi
    └── pages/              index, gundem/, blog/ (RSS dahil), ekip/, kaynaklar/, 404;
                            en/: index, team/, resources/ (İngilizce sürüm)
```

### Neden statik site

Gündem, blog, ekip ve kaynaklar birkaç günde bir değişen içerik. Ziyaretçiye her istekte sunucudan sayfa üretmek gerekmiyor. Statik site ücretsiz barınır, saldırı yüzeyi neredeyse sıfırdır, trafik ne kadar artarsa artsın CDN'den sunulur ve panel sunucusu çökse bile site ayakta kalır. İçerik panelde yönetilir, yayımlanınca site yeniden derlenir.

## Panel (backend)

| Katman | Seçim |
| --- | --- |
| Framework | **Django 5.2 LTS** (Python 3.13) |
| API | Django REST Framework, yalnızca salt okunur ve yalnızca yayımlanmış içerik (K-23) |
| Yönetim paneli | Kendi panelimiz (`panel.<alan-adi>`), sitenin tasarımıyla ([PANEL.md](PANEL.md)). Django Admin yalnızca teknik sorumlular için, VPN arkasında |
| Formlar | Herkese açık kayıt sayfaları `form.<alan-adi>/kayit/<slug>/` (K-42) |
| Giriş | Şifre + TOTP zorunlu (`django-otp`), giriş kilidi (`django-axes`, IP saklanmaz), davetle hesap (K-25) |
| Metin editörü | Tiptap, çıktısı `nh3` ile temizlenir (K-26) |
| Veritabanı | PostgreSQL 17, kendi VPS'imizde Docker içinde; yedekleme ve kurtarma [OPERASYON.md](OPERASYON.md) |
| Önbellek ve sayaçlar | Valkey (`django-redis`; K-28). Kalıcı veri tutmaz |
| Dosyalar | Sunucu diskinde `media` volume'ü; yüklenen görseller Pillow ile işlenir, EXIF silinir (K-27). Kullanılmayan dosyalar gece temizlenir, yedeğe dahildir |
| Gece görevleri | `gece` servisi: kapanışı geçen formu kapatma, süresi dolan yanıtları silme, kullanılmayan dosyalar |
| Çalıştırma | Docker Compose: `db`, `redis` (Valkey), `web` (gunicorn), `gece`, canlıda `caddy` (K-24, K-41) |
| Sunucu | Yurt içi VPS: en az 1 vCPU, 2 GB RAM (+2 GB swap), 25 GB SSD; ölçümle (K-19, K-46) |
| Ortamlar | yerel (geliştirici bilgisayarı), deneme (staging, canlıyla aynı sunucuda ayrı ortam), canlı ([OPERASYON.md §12](OPERASYON.md#12-deneme-ortamı-ve-canlıya-ilk-geçiş)) |

Neden Django: ekip Python biliyor (NLP); kimlik doğrulama, CSRF koruması, yetkilendirme, migration ve yönetim paneli hazır geliyor; güvenlik geçmişi uzun; agent'lar Django'yu çok iyi yazıyor.

"Ölçeklenebilir" burada mikroservis veya Kubernetes demek değil. Bu ölçekte tek bir PostgreSQL ve tek uygulama sunucusu yeterli. Oturumlar veritabanında, sayaçlar Valkey'de tutulur; dosyalar `STORAGES` ayarı üzerinden okunduğu için gerekirse kod değişmeden object storage'a geçilebilir.

### Django uygulamaları

| Uygulama | Sorumluluk |
| --- | --- |
| `accounts` | Kullanıcılar, dönemlik roller, davet, 2FA; gece görevleri ve bakım komutları |
| `panel` | Yönetim paneli ekranları, Yardım, işlem kaydı ekranı ([PANEL.md](PANEL.md)) |
| `onay` | Ortak onay akışı: onaya gönder, onayla, düzeltme iste, geri çek |
| `duyurular` | Gündem gönderileri: metin, kapak, görsel ve PDF ekleri |
| `etkinlikler` | Duyuruya bağlı etkinlik bilgileri (K-31) |
| `formlar` | Kayıt formları, herkese açık form sayfası, yanıtlar, saklama ve silme |
| `blog` | Blog yazıları, kod blokları (K-40) |
| `ekip` | Ekip sayfası: dönemler, gruplar, kişiler, fotoğraflar |
| `kaynaklar` | Yayınlar, veri kümeleri, araçlar; BibTeX ve PDF (K-36) |
| `denetim` | İşlem kaydı: kim neyi ne zaman yaptı (kişisel veri yazılmaz) |

Kapsam dışı (PANEL.md §2): üye paneli, proje başvurusu ve hakem değerlendirmesi, ziyaretçiye e-posta. Gerekirse ayrı karar ve tasarımla eklenir.

### Roller ve yetkiler

| Rol | Kimdir | Kısaca |
| --- | --- | --- |
| Yönetim Kurulu | Seçilmiş Yönetim Kurulu üyeleri | Onaylar ve yayına alır, tüm formların yanıtlarını görür; Başkan ve Başkan Yrd. hesap açar ve rol atar |
| Editör | Birim üyeleri | Duyuru, blog, form, ekip ve kaynak taslağı hazırlar; yayımlayamaz |
| Form sahibi | Bir formdan sorumlu kişi | **Yalnızca kendi formunun** yanıtları |
| Danışman | Akademik danışman | Her şeyi görüntüler, işlem kaydını izler, değiştirmez |
| Teknik sorumlu | 1–2 kişi | Hesap ve sistem bakımı; içerik ve yanıtlara erişmez |

Roller dönemliktir, bitiş tarihi geçen rol hiçbir yetki vermez. Ayrıntılı yetki tablosu: [PANEL.md §4](PANEL.md#4-roller-ve-yetkiler). Yetkiler **nesne düzeyinde** kontrol edilir: bir kullanıcının bir formun yanıtlarını görebilmesi, URL'yi bilmesine değil yetkisine bağlıdır. Her görünüm için yetkisiz erişim testi vardır.

### Yüklenen dosyalar

Panelden yüklenen dosyalar (ekip fotoğrafları, duyuru ve blog görselleri, kapaklar, PDF'ler) sunucu diskindeki `media` volume'ünde durur (K-27, K-37). Görseller Pillow ile yeniden kaydedilir, EXIF silinir; dosya adları rastgeledir. Caddy, yayımlanmamış kayıtların dosyalarını (form ekleri, kaynak PDF'leri) doğrudan sunmaz; bunlar yetki denetimi yapan Django görünümlerinden açılır (K-41). Site derlenirken yayımlanmış içeriğin dosyaları sitenin `/medya/` klasörüne kopyalanır.

Ziyaretçinin dosya yüklediği bir form alanı yoktur. Gerekirse (ör. proje başvurusu) private object storage, süreli bağlantı ve virüs taraması (ClamAV) ile ayrı bir akış olarak tasarlanır.

## Güvenlik

- Yönetici, yönetim ve danışman hesaplarında **2FA zorunlu**.
- Tüm gizli bilgiler ortam değişkenlerinde. Production bilgileri yalnızca sunucuda ve 1–2 teknik sorumluda.
- **Agent'lar production erişim bilgilerini asla görmez.**
- CI (her PR'da): site `check` ve `build`; backend eksik migration denetimi, pytest, `check --deploy`, Bandit; ops betiklerinin testi ve shellcheck; CodeQL. GitHub'da secret scanning ve push protection açık.
- main korumalı, değişiklikler PR ile.
- HTTPS zorunlu, güvenlik başlıkları (HSTS, CSP) açık.
- Django'nun `check --deploy` denetimi temiz olmalı (CI'da ve her yayında `ops/yayinla.sh` içinde çalışır).

## KVKK

- **Site:** Statik site kişisel veri toplamaz; form ve çerez yoktur. Yazı tipleri kendi sunucumuzdan geldiği için ziyaretçi IP'leri Google'a gitmez. Ekip sayfasındaki isim, fotoğraf, e-posta ve bağlantılar kişinin **yazılı onayıyla** yayımlanır (panelde "yazılı onay" işareti olmayan kişi API'ye çıkmaz).
- **Formlar:** Kişisel veri yalnızca paneldeki formlarla, `form.<alan-adi>` üzerinden toplanır ve Cloudflare'den geçmeden yurt içindeki sunucuya gelir (K-42).
  - Her formda aydınlatma metni onayı zorunludur, açık rıza istenirse ayrıca eklenir (K-35). Hazır gelen kişisel alanlar kaldırılabilir.
  - Her yanıtın bir silinme tarihi vardır; gece görevi süresi dolanları siler (K-29). Yedeklerde bu veri, yedeğin saklama süresi kadar yaşar ([OPERASYON.md §5](OPERASYON.md#5-otomatik-yedekleme)).
  - IP adresi veritabanına yazılmaz; spam sayacı IP'nin tuzlu özetiyle Valkey'de kısa süre tutulur.
  - Yanıtları görüntüleme, indirme ve silme işlem kaydına düşer.
- **Sunucu konumu:** Yurt içi VPS (K-19). Yurt dışındaki bir sunucu yurt dışına veri aktarımı sayılır (standart sözleşme ve Kurum'a bildirim gerekir).
- **Açık konular (STATUS.md):** Veri sorumlusu ve etkinlik formlarının aydınlatma metni SKS ve üniversitenin KVKK birimiyle netleştirilecek; e-posta gönderim servisi seçilirken yurt dışı aktarım dikkate alınacak.
- Bu bölüm hukuki görüş değildir. Formlar gerçek kişilere açılmadan önce üniversitenin hukuk birimine danışılmalı.

## Operasyon

Ayrıntılı rehber: [OPERASYON.md](OPERASYON.md)

- **Yedekleme:** Saatlik, günlük ve aylık otomatik yedek; her migration öncesi elle yedek. Yedekler şifreli; sunucu dışındaki kopya başlangıçta geliştirici bilgisayarlarında, ileride kalıcı bir yurt içi depoda. Geri yükleme ayda bir gerçekten denenir.
- **İzleme:** Sentry (hata takibi) ve bir uptime izleyici.
- **Deneme ortamı (staging):** Başlangıçta canlıyla aynı sunucuda, ayrı veritabanı ve sahte veriyle çalışır; yalnızca denerken açılır. Değişiklikler önce burada denenir (K-19).
- **Sahiplik:** GitHub organizasyonu, alan adı, hosting ve e-posta hesapları kişisel hesaplarda değil topluluk adına durur. Akademik danışman da owner'dır.
- **Devir:** Her yönetim değişiminde bu belge, STATUS.md ve erişim listesi yeni ekiple birlikte gözden geçirilir.
