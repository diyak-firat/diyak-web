# STATUS

Projenin anlık durumu. Her iş bitince güncellenir. Agent'lar işe başlamadan önce bu dosyayı okur, iş bitince günceller.

**Durum:** Site (`diyak.org.tr`) ve panel (`panel.`, `form.`) canlıda; sessiz açılış, yalnızca ekip. Sıradakiler: yedek izleme, ikinci yedek anahtarı, üyelik formu, gerçek içerik.
**Son güncelleme:** 2026-12-14

## Şu an

- [x] **Blog** (K-40): panelde `blog` uygulaması, Blog ekranı, kod bloklu editör, `/api/blog/`, Yardım; sitede `/blog` listesi (konu süzgeci), yazı sayfası (makale künyesi, yazar), kod renklendirme ve Kopyala düğmesi, menü, `/blog/rss.xml`
- [x] **A4 · Etkinlikler ve formlar** (PANEL.md §12; K-29–K-35): etkinlik duyuruda, form oluşturucu, onay, paylaşım, formun doldurulan sayfası
- [x] **A5 · Yanıtlar ve saklama**: yanıt tablosu (arama, durum süzgeci, sayfalama), durum ve katılım işaretleme, katılmama notu, CSV (formül enjeksiyonu korumalı, BOM), tek yanıt silme (YK, onay penceresi), görüntüleme / CSV / silme işlem kaydında; gece görevi: kapanışı geçen formu kapatma, silinme tarihi gelen yanıtları silme ve arşivleme, kapanışsız formda yanıt başına saklama
- [x] **A6 · Cilalama**: ana ekranda açık formlar ve doluluk, aydınlatma metni ekranı, Sorun bildir, panelde Yardım (9 anlatım, sahte veriyle ekran görüntüleri; `araclar/yardim_goruntuleri.py`), `docs/PANEL-KULLANIM.md` sadeleştirildi (giriş, hesap, roller, teknik sorumlu, KVKK; ekran anlatımları Yardım'da)

## Sıradaki

**Repo ve yayın**
- [ ] Organizasyonda en az iki owner (geliştirici + akademik danışman veya bir yönetim kurulu üyesi)
- [ ] Organizasyon ayarları → Code security: **Secret scanning** ve **Push protection**'ı organizasyon genelinde aç (`diyak-web` reposunda 2026-11-28'de açıldı)
- [ ] Gizli operasyon bilgileri için yer: organizasyonda private `diyak-ops` reposu veya parola yöneticisi; erişim yalnızca teknik sorumlular ve Başkan

**Hesaplar ve e-posta** (servis hesapları tek kişiye bağlı kalmasın)
- [ ] Topluluğa ait bir e-posta adresi (tercihen Bilgi İşlem'den). Aşağıdaki servis hesaplarının sahibi bu adres olur, kişisel adres olmaz
- [ ] Hesaplar bu adresle açılır veya ona devredilir: Cloudflare, VPS sağlayıcısı, healthchecks.io, Sentry / uptime izleme, GitHub organizasyonu (fatura ve kurtarma e-postası). Kişisel adresle geçici açılan hesap sonra devredilir
- [ ] Her serviste en az iki yetkili (teknik sorumlu + Başkan): ikinci kişi Owner / Super Admin üye olarak eklenir
- [ ] 2FA tek kişinin telefonuna bağlı değil: TOTP gizli anahtarı ve kurtarma kodları parola yöneticisinde veya `diyak-ops`'ta, en az iki kişinin erişiminde (repoya asla girmez)
- [ ] Panelin e-posta gönderimi (SMTP; davet olmadan hesap açılamaz): sağlayıcı SenderTR (yurt içi), 587 + STARTTLS; gelen kutusu yok, gönderen `noreply@diyak.org.tr`, yanıtlar `EPOSTA_YANIT_ADRESI`'ne (Reply-To, topluluğun adresi). DKIM ve DMARC (`p=none`) Cloudflare'de; kök alan adında SPF bilerek yok (dönüş adresi SenderTR'nin `bounce.` alt alanında). Değerler sunucudaki `.env`'de: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DJANGO_DEFAULT_FROM_EMAIL`, `EPOSTA_YANIT_ADRESI`. DMARC ~2027-01-13'te raporlara bakılıp `p=quarantine`'e sıkılaştırılır
- [ ] Görev devrinde (dönem sonu): ayrılan kişinin servis yetkileri kaldırılır, parola yöneticisindeki ortak şifreler ve kurtarma kodları yenilenir

**Gerçek içerik ve görseller**
- [ ] `www.diyak.org.tr` → `diyak.org.tr` yönlendirmesi (Cloudflare → Rules → Redirect Rules → "Redirect from WWW to root")
- [ ] Topluluğun İngilizce adını yönetimle netleştir (şu an "Natural Language Processing and Artificial Intelligence Research Society"; `frontend/src/i18n/en.ts`) ve İngilizce metinleri bir kez daha gözden geçir
- [ ] Topluluk e-postası ve sosyal medya bağlantıları → `frontend/src/config/site.ts` (doldurulana kadar sitede gizli)
- [ ] **Canlıya geçerken üyelik formu:** panelde başlığı tam olarak "Üyelik kaydı" olan formu aç ve yayına al (adres başlıktan üretilir: `form.<alan-adi>/kayit/uyelik-kaydi/`; sitedeki "Üye kayıt formu" düğmesi buraya gider, `site.ts`, `uyeKayitFormu`). Sınıf sorusunda Mezun seçeneği olmaz (tüzük: mezunlar üye olamaz); aydınlatma metni üniversitenin üye metniyle
- [ ] Örnek gündem gönderilerini ve blog yazısını (`ornek: true`) gerçek içerikle değiştir
- [ ] Akademik danışman ve ekip üyelerinin gerçek bilgilerini (yazılı yayın onayıyla) panelin Ekip ekranından gir; `ekip.json` yer tutucu kalır
- [ ] Kuruluş yılını ve Hakkımızda metnini yönetimle son kez gözden geçir

## Yayına hazırlanırken

Siteyi bir bağlantıyla ekibe/danışmana göstermek gerektiğinde veya alan adı geldiğinde yapılır (K-07 geçerli, yalnızca zamanı ertelendi).


## Birikmiş işler

- [ ] **Dosya yedeğinde tekrarsız saklama:** şu an her günlük/aylık/elle yedek `media`'nın tam kopyası (sunucuda ~30 kopya). Değişmeyen dosyaları tekrar saklamayan bir yöntemle aynı geçmiş çok daha az diskle tutulur. Seçenekler: restic veya borg (şifreli, tekrarsız; yeni araç, karar gerekir), `tar --listed-incremental` (yeni araç yok, geri yüklemesi zahmetli). Ne zaman: `media` 300 MB'ı veya disk %60'ı geçince. OPERASYON.md §5, §7, §8 ve yedek betiği birlikte değişir
- [ ] GitHub Actions'a testleri ekle (ilk testler yazıldığında, `.github/workflows/frontend.yml`)

## Sunucu ve panel

Panel: [docs/PANEL.md](docs/PANEL.md) · Kurulum: [backend/README.md](backend/README.md) · Operasyon: [docs/OPERASYON.md](docs/OPERASYON.md).

- [ ] Bütçe: giderlerin nereden karşılanacağı (SKS?) ve ödeme yapılan hesapların topluluk adına açılması
- [ ] Object storage ve dosya yükleme akışı
- [ ] **Yedek izleme:** healthchecks.io'da topluluk adına hesap; saatlik, günlük, aylık yedek, bilgisayara çekme ve gece görevleri için kontroller. Adresler sunucuda `/opt/diyak/ops/yedek.env` ve `.env`'e (`GECE_IZLEME_ADRESI`), bilgisayarda çekme betiğine yazılır. Kurulana kadar yedek durursa haber gelmez
- [ ] **İkinci yedek anahtarı ve ikinci bilgisayar kopyası** (OPERASYON.md §4, §7): şu an yedeği tek kişinin anahtarı açıyor ve tek bilgisayara çekiliyor. İkinci kişi (Başkan veya ikinci teknik sorumlu) `age-keygen -pq=false` ile anahtar üretir, açık anahtarı `alicilar.txt`'ye eklenir
- [ ] İkinci teknik sorumluyu VPN'e ve sunucuya ekle (OPERASYON.md §2, "Teknik erişim"); acil değil, ikinci kişi belli olunca. Dönem sonunda ayrılanın VPN ve sunucu erişimi kaldırılır
- [ ] Deneme ortamı aynı sunucuda, ayrı Docker Compose projesi olarak (OPERASYON.md §12)
- [ ] Kalıcı uzak yedek deposu: üniversiteden depolama alanı iste (bulununca `yedek.env` içindeki `UZAK` doldurulur)
- [ ] Canlıya ilk geçiş kontrol listesi (OPERASYON.md §12)
- [ ] Gece görevlerinin izlenmesi: healthchecks.io'da "gece görevleri" kontrolü açılır, adresi sunucudaki `.env`'e `GECE_IZLEME_ADRESI` olarak yazılır (yedek izlemesiyle aynı hesap)
- [ ] Deneme ortamının canlının Caddy'si üzerinden açılması (OPERASYON.md §12: ortak `proxy` ağı ve `deneme-panel.` adresi); deneme ortamı kurulurken
- [ ] İlk geri yükleme provası (OPERASYON.md §8)
- [ ] Sentry ve uptime izleme; disk %80 ve sürekli swap kullanımı için uyarı (OPERASYON.md §10)

**Site ile panelin bağlanması**

### Operasyon kayıtları

Aylık geri yükleme provaları buraya yazılır: `tarih · yedek adı · kayıt sayıları · sorun`

- (henüz yok)

## Bekleyen kararlar

- (şu an yok)

## Tamamlananlar

- [x] **Site canlıda** (2026-12-14): Cloudflare Pages (kök `frontend`, `npm run build`, `dist`, `NODE_VERSION=22`, `DIYAK_API`, `DIYAK_API_ZORUNLU=1`), `diyak.org.tr` ve `www.` bağlandı, panelin deploy hook'u `SITE_DERLEME_ADRESI`'nde (denendi: HTTP 200, derleme başladı). Not: `*.pages.dev` adresleri Türkiye'deki sağlayıcılarda engelli; site yalnızca kendi alan adıyla paylaşılır
- [x] **Panel canlıda** (2026-12-14): `/opt/diyak`, `.env` (alan adları, VPN ağı, SMTP), `secrets/`, Caddy ve Let's Encrypt (`panel.`, `form.`; DNS only), Admin yalnızca VPN'den, deneme e-postası, ilk Başkan daveti. Konteyner kullanıcısının grubu 10001 yapıldı (#97; gizli dosyalar okunamıyordu)
- [x] **Yedek kuruldu:** `alicilar.txt` (şimdilik bir anahtar), cron (saatlik, günlük, aylık), `yedekci` (yalnızca VPN'den, salt okunur), ilk elle yedek; bir geliştirici bilgisayarına her gün 10:00'da VPN üzerinden çekiliyor
- [x] **Aydınlatma metni kararı** (kullanıcı, 2026-12-14): bütün formlarda Fırat Üniversitesi'nin "Öğrenci Topluluğu Üyesi İlgili Kişi Aydınlatma Metni" kullanılır (migration ile yüklü); etkinlik formları için ayrı metin yazılmaz
- [x] **Sunucu temel kurulumu** (Ubuntu 24.04, 1 vCPU / 2 GB / 25 GB): SSH yalnızca anahtarla ve root girişi kapalı, UFW (dışarıya 80, 443, 51820/udp), 2 GB swap, Docker, saat dilimi, `/yedek` ve `/opt/diyak`; WireGuard VPN kuruldu, SSH artık yalnızca VPN'den. Kişi ekleme ve çıkarma OPERASYON.md §2'de
- [x] Alan adı `diyak.org.tr` (DNS Cloudflare'de), yurt içi tek sunucu (Ubuntu 24.04; canlı ve deneme aynı sunucuda), SMTP sağlayıcısı SenderTR; `astro.config.mjs` `site` değeri güncellendi
- [x] **E-posta hatası işlemi bozmaz:** SMTP'ye ulaşılamazsa giriş, davet, onaya gönderme ve şifre değiştirme tamamlanır, e-posta yalnızca gitmez (kayda alıcı adresi yazılmaz); davet ve sorun bildiriminde ekranda söylenir. SMTP zaman aşımı 10 sn, 465 portu da desteklenir; ayarlar `.env.example`'da
- [x] **Küçük sunucu hazırlığı** (1 vCPU / 2 GB / 25 GB ölçümü): görsel işlemenin bellek sınırları (#91, K-46: 25 MP, WebP 12 MP, JPEG `draft`, aynı anda tek görsel); Docker kayıtları servis başına 3 × 10 MB; yayın betiği başarılı yayından sonra eski imajları ve haftalık derleme önbelleğini siler; OPERASYON.md'de swap ve disk/bellek bakımı
- [x] **Mobil görünüm** (K-20; #84 site, #86 panel): 390px'te site ve panel taranıp düzeltildi (menüler, tablolar kart, form oluşturucu, editörler, sabit Kaydet düğmeleri, ekip birimleri açılır kapanır); kayıt sayfasının seçenek satırları zaten 44px
- [x] **İngilizce sürüm** (K-45): `/en/`, `/en/team/`, `/en/resources/`; metinler `src/i18n/`, görev ve birim adları sözlükle, menüde dil geçişi ve `hreflang`; gündem, blog ve üyelik formu Türkçe kalır ("(in Turkish)" notu)
- [x] Koyu tema nötr tonlara çekildi (lacivert sayfayı kaplıyordu; Hakkımızda ve alt bilgi de nötr). Telefonda dil düğmesi (EN/TR) menüye gizlenmez, üst çubukta durur. Panel ve kayıt sayfası bilinçli olarak açık temada (K-44)
- [x] **Koyu tema** (K-44): site, sistemin ayarı koyuysa koyu açılır (elle seçim yok); renkler `tokens-koyu.css`'te
- [x] Üye kayıt formu düğmesi 404 veriyordu: kayıt bağlantılarının kökü artık `DIYAK_API`'den (`panel.` → `form.`) üretiliyor, yoksa yerel panel. Formların hazır Sınıf sorusundan "Mezun" çıkarıldı (tüzük: mezunlar üye olamaz)
- [x] **İçeriği olmayan bölüm görünmez** (K-43): gündem, blog, kaynaklar veya ekip boşsa sayfası, RSS'i ve menü, alt bilgi, ana sayfa, 404 bağlantıları üretilmez. Panelde ekip yayımlanmamışken sitenin `ekip.json` yer tutucularını göstermesi düzeltildi
- [x] Belgeler güncellendi: README, AGENTS, ARCHITECTURE, backend README, CONTENT ve PANEL'deki "Faz 1 / Faz 2" anlatımı kaldırıldı, mimari belgesi kurulan yapıya göre yeniden yazıldı
- [x] **Yüklenen dosyalar yedekte:** `ops/yedekle.sh` repoda; günlük, aylık ve elle yedekte `media` volume'ü de şifreli arşivlenir (`*.medya.tar.age`). Yerel tanıtım verisiyle uçtan uca denendi (yedek, açma, PostgreSQL'e geri yükleme, dosyaların birebir karşılaştırılması). Türkçe yerel ayarda saatlik yedeğin çökmesi ve yedek dosyalarının `yedekci` tarafından okunamaması düzeltildi. Testi CI'da
- [x] **Yayın betiği** repoda (`ops/yayinla.sh`, OPERASYON.md §6): bekleyen migration varken son 15 dakikada alınmış elle yedek yoksa durur; eş zamanlı yayın kilidi, `web` ve `gece` derlemesi, yayın sonrası sağlık denetimi ve geri dönüş sürümü. Sahte docker/git ile testi CI'da (`ops betikleri`, shellcheck)
- [x] Silinenlere taşınan dosyaları geri alma: `manage.py silinen_dosyalari_geri_al`, OPERASYON.md §9-E
- [x] **Gece görevleri her gece çalışıyor:** Compose'ta `gece` servisi (`gece_zamanlayici`, varsayılan 03:30, isteğe bağlı izleme sinyali); hiçbir kayıtta geçmeyen 7 günden eski yüklenmiş dosyalar `media/_silinenler/`'e taşınır, 30 gün sonra kalıcı silinir (toplu silmeye karşı güvenlik sınırı); `manage.py kullanilmayan_dosyalar` ile listelenir
- [x] Karar: kendi alan adı, kayıt sayfaları `form.<alan-adi>`da (K-42)
- [x] **Canlı ortamda Caddy** (K-41): TLS, panel ve kayıt adreslerinin ayrılması, Admin yalnızca VPN ağından, medya yol kuralları (form ekleri ve kaynak PDF'leri kapalı, duyuru belgeleri indirme olarak), ziyaretçi IP'si `X-Real-IP` ile, başlangıçta `collectstatic`, `.env` değerleri web servisine geçer; `secrets/` izinleri OPERASYON.md §3'te. Yerelde canlıya benzer ayrı bir Compose projesiyle denendi
- [x] Yanıt tablosu ve CSV yanıt numarasına (geliş sırası) göre sıralanır; tanıtım verisinde gönderim saatleri numarayla aynı sırada; işlem kaydında silinen yanıt "Yanıt #3 · Form adı" olarak görünür
- [x] Yerel tanıtım verisi (`manage.py tanitim_verisi --sil-ve-kur`): etkinlik, kayıt ve yedek liste, başvuru, anket, katılım notu, üyelik formu, kaynaklar, panelde bekleyen işler; gündem detayında etkinlik etiketinin okunmaması düzeltildi
- [x] Sitede boş referanslar: üye kaydı PDF yerine paneldeki forma bağlantı; `#` ve köşeli parantezli bağlantılar (sosyal medya, e-posta, ekip, kaynak) gizlenir; menüde Gündem ve Kaynaklar kendi sayfalarına gider
- [x] **Deploy hook** (K-39): yayına etki eden işlemler (işlem kaydından) site derlemesini ister, 60 sn pencerede birleşir; yerel tanıtım için `araclar/yerel_site.py`
- [x] Panelde **Sorun bildir** (sol menünün altında; e-postayla Teknik sorumlulara, sorgusuz sayfa yolu, saatte 5)
- [x] **Site panel içeriğini gösteriyor** (K-38): `DIYAK_API` tanımlıysa gündem, ekip ve kaynaklar derlemede API'den okunur; görseller ve PDF'ler `dist/medya/`'ya kopyalanır; API'ye ulaşılamazsa dosyalara dönülür (`DIYAK_API_ZORUNLU=1` ile durur). Gündem sayfasında kapak ve alt yazısı, bitiş saati, harita bağlantısı ve kayıt düğmesi
- [x] Dosya kutuları yüklü dosya varken "Dosya seçilmedi" demez (duyuru kapağı, kaynak PDF'i, ekip fotoğrafı); tam sayfa önizleme yeni sekmede açılır, indirme bağlantıları kaydedilmemiş değişiklik uyarısı çıkarmaz
- [x] Duyurularda kapak görseli, metin içi görsel ve metin içi PDF (yalnızca kendi yüklediğimiz adresler; isteğe bağlı, görünen alt yazı); API'de `kapak` ve tam görsel/PDF adresleri (K-37). Statik dosyalara sürüm eki (tarayıcı eski betiği kullanmasın)
- [x] Kaynaklara isteğe bağlı açıklama (birkaç cümlelik özet): panelde, API'de ve sitede yalnızca `/kaynaklar` sayfasında
- [x] Kaynak sırası sürükle-bırak ve klavyeyle (ok tuşları) düzenlenir; aynı sıra numarası iki satıra yazılınca sessizce yok sayılmak yerine hata verilir
- [x] **Kaynaklar yönetimi** (bu PR; K-36): `kaynaklar` uygulaması (yayın / veri kümesi / araç, bilgi satırı, https bağlantılar, PDF, BibTeX), duyurularla aynı onay akışı, sıralama isteği (Yönetim Kurulu onayı, liste değişirse geçersiz), silme isteği (K-32 kuralları), `/api/kaynaklar/` (sitenin şemasıyla) ve yayındaki kaynağın PDF'i, Kaynaklar ekranları, ana ekran ve rehber. `kaynaklar.json`'daki kayıtlar yer tutucu olduğu için aktarılmadı
- [x] Önbellek ve kısa ömürlü sayaçlar için Valkey servisi ve `django-redis` (K-28)
- [x] **A3 · Ekip sayfası** (PR #29 ve bu PR; K-27): dönem, grup ve kişi modelleri, Pillow ile fotoğraf işleme (EXIF silinir), onaylanan halin dondurulması, `/api/ekip/` (yalnızca yazılı yayın onaylı kişiler), Ekip ekranı (dönem açma, sitedeki bölümlerle başlatma, kişi ve fotoğraf, sıralama, önizleme), onay ekranı (sitedeki halden fark), rehber. `ekip.json`'daki kişiler yer tutucu olduğu için aktarılmadı; grup yapısı "sitedeki bölümlerle başlat" seçeneğiyle geliyor. Astro'nun ekip sayfasını API'den çekmesi gündemle birlikte (K-26)
- [x] **A2 · Onay altyapısı ve duyurular, panel tarafı** (PR #25, #26 ve bu PR): `Duyuru`, yalın `Etkinlik`, ortak onay akışı, `nh3` temizliği, Tiptap editörü (K-26), duyuru ekranları, onay ekranı, e-posta bildirimleri, `/api/duyurular/` (yalnızca yayımlanmış). Astro bağlantısı ve deploy hook ayrı iş
- [x] Panel kullanım rehberi → `docs/PANEL-KULLANIM.md` (şimdilik A1 ekranları; her aşamada genişler). Public repo kuralları AGENTS.md'ye eklendi
- [x] Panel: İşlem kaydı ekranı (eylem ve kişi filtresi, sayfalama; Yönetim Kurulu, Danışman, Teknik)
- [x] **A1 · Temel ve hesaplar** (PR #17–#20): dönemlik roller, davet (48 saat, tek kullanımlık), yetki kuralları, `denetim` işlem kaydı; şifre + TOTP girişi (Admin dahil), `django-axes` kilidi (IP saklanmaz), yeni cihaz uyarısı, oturum süreleri, `ilk_yonetici`; panel iskeleti ve menüsü, Kullanıcılar ekranı (teknik için 2FA sıfırlama ve kilit açma), Hesabım, `gece_gorevleri` (K-25)
- [x] Compose yerelde ilk kez çalıştırıldı (2026-11-28): migrate, testler, `/api/saglik/`
- [x] Backend iskeleti: Django 5.2 LTS, DRF (K-23 varsayılanları), e-posta ile giriş yapan `accounts.Kullanici`, `/api/saglik/`, ayarlar (base/development/test/production), Dockerfile, Compose (K-24), CI (`backend testleri`: migration, pytest, `check --deploy`, Bandit)
- [x] API katmanı kararı: Django REST Framework (K-23)
- [x] Open Graph görseli → `frontend/public/og.png` (kaynak `design/og/`), `og:*` ve `twitter:card` etiketleri
- [x] Astro 7.4.1 → 7.4.13 (güvenlik düzeltmesi GHSA-mh32-jxcr-mh9f); `npm audit` temiz
- [x] Tüzük PDF'i bozuk başlık bilgisi olmadan yeniden üretildi (içerik birebir aynı)
- [x] Gündem RSS beslemesi → `/gundem/rss.xml` (`<head>` ve alt bilgide bağlantı)
- [x] Kaynaklar sayfası (`/kaynaklar`): türlere göre gruplu, BibTeX açılır kutusu ve kopyalama düğmesi
- [x] Gündem arşivinde yıla göre gruplama (`/gundem`); filtrede boş kalan yıl gizlenir
- [x] Fırat Üniversitesi logosu resmî kurumsal kimlik kılavuzundan SVG olarak eklendi; SKS adıyla alt bilgide (K-22)
- [x] Tüzüğün son hâli eklendi → `frontend/public/belgeler/tuzuk.pdf`
- [x] Repo ayarları: yalnızca squash merge, birleşen dallar otomatik silinir
- [x] main koruması: PR zorunlu (onay 0, ikinci geliştirici gelince 1), yöneticiler dahil, force push ve silme kapalı, `check ve build` geçmeli
- [x] GitHub Actions: her PR'da `npm run check` ve `npm run build` → `.github/workflows/frontend.yml`
- [x] Git reposu açıldı, GitHub'a (`diyak-firat/diyak-web`) push edildi
- [x] İskelet yerelde doğrulandı (`npm run check`, `npm run build`)
- [x] Logo ve favicon referans PNG'lere göre yeniden çizildi: 6 satırlık "D" motifi
- [x] Tasarım prototipi onaylandı → `design/prototip.html`
- [x] Mimari ve teknoloji kararları yazıldı → `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`
- [x] Çalışma düzeni belirlendi → `CONTRIBUTING.md`
- [x] Astro iskeleti: ana sayfa, gündem listesi ve detay sayfası, ekip sayfası, 404
- [x] Operasyon rehberi: yedekleme, yayın, kurtarma → `docs/OPERASYON.md`
- [x] Yönetim paneli tasarım belgesi → `docs/PANEL.md` (kararlar: K-15 kendi panelimiz, K-16 esnek form, K-17 giriş ve yetkiler, K-18 Faz 1 kısa + ekip panelden)
