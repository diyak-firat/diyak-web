# STATUS

Projenin anlık durumu. Her iş bitince güncellenir. Agent'lar işe başlamadan önce bu dosyayı okur, iş bitince günceller.

**Durum:** Site (`diyak.org.tr`) ve panel (`panel.`, `form.`) canlıda; sessiz açılış, yalnızca ekip. Tam açılıştan önceki işler: "Sıradaki", A bölümü.
**Son güncelleme:** 2026-12-18

## Şu an

- (üzerinde çalışılan iş yok; sıradaki iş "Sıradaki", A listesinden alınır)

## Sıradaki

Önem ve yapılabilme sırasıyla. **A** bitince herkese açık duyuru (tam açılış) yapılabilir; B yönetimle birlikte, C sonra.

### A. Tam açılıştan önce

1. [ ] **Google'da bulunma** (Search Console ve Bing tamam):
   - [ ] FÜ SKS'nin topluluklar sayfasında ve topluluğun sosyal medya hesaplarında site bağlantısı (yönetimle görüşülüyor; GitHub organizasyon profilinde var; dış bağlantılar sıralamaya yardım eder)

### B. İçerik (yönetimle)

- [ ] Diğer sosyal medya hesapları (LinkedIn, Hugging Face, Kaggle; `frontend/src/config/site.ts`, doldurulana kadar sitede gizli)
- [ ] Akademik danışmanın bilgileri (yazılı yayın onayıyla, Ekip ekranından); `ekip.json` yer tutucu kalır
- [ ] Repodaki örnek gündem gönderileri ve blog yazısı (`ornek: true`) yalnızca API'siz derlemede görünür; gerçek içerik panelden girilir

### C. Daha sonra

- [ ] **Servislerde ikinci yetkili:** Cloudflare, VPS sağlayıcısı, SenderTR, healthchecks.io ve UptimeRobot'ta teknik sorumlunun yanında ikinci bir yetkili (Başkan veya ikinci teknik sorumlu; Owner / Super Admin)
- [ ] **E-posta kredisi** (~2027-03-06, panel hatırlatır): SenderTR'nin hediye paketi ~13 Mart 2027'de biter; kredi alınır, ödeme topluluk adına. Alınınca sınırlar (günde 1000, ayda 30 000) kullanımın çok üstünde: `.env`'deki `EPOSTA_*` değerleri boşaltılır (OPERASYON.md §10)
- [ ] **İkinci yedek anahtarı ve ikinci bilgisayar kopyası** (OPERASYON.md §4, §7): şu an yedeği tek kişinin anahtarı açıyor ve tek bilgisayara çekiliyor. İkinci kişi (Başkan veya ikinci teknik sorumlu) `age-keygen -pq=false` ile anahtar üretir, açık anahtarı `alicilar.txt`'ye eklenir
- [ ] **Kuantum sonrası yedek anahtarı:** sunucudaki age 1.3+ olunca (Ubuntu 26.04 veya resmî sürüm) `age-keygen` varsayılanıyla (`age1pq1…`) yeni anahtarlar; şu an klasik X25519 (age uyarı veriyor; yedekler en fazla 6 ay saklandığı için düşük risk)
- [ ] **DMARC sıkılaştırma** (~2027-01-13): SenderTR raporları temizse `_dmarc` kaydında `p=none` → `p=quarantine`
- [ ] Deneme ortamı aynı sunucuda, ayrı Docker Compose projesi olarak; canlının Caddy'si üzerinden `deneme-panel.` adresiyle (OPERASYON.md §12)
- [ ] İkinci teknik sorumlu: panel hesabı, VPN ve sunucu kullanıcısı (OPERASYON.md §2, "Teknik erişim")
- [ ] Kalıcı uzak yedek deposu: üniversiteden depolama alanı (bulununca `yedek.env` içindeki `UZAK`)
- [ ] Sentry; disk %80 ve sürekli swap kullanımı için uyarı (OPERASYON.md §10)
- [ ] Görev devrinde (dönem sonu): ayrılanın servis yetkileri, VPN ve sunucu erişimi kaldırılır; ortak şifreler ve kurtarma kodları yenilenir; yedek anahtarları güncellenir
- [ ] Bütçe: giderlerin nereden karşılanacağı (SKS?) ve ödeme yapılan hesapların topluluk adına açılması
- [ ] Object storage ve dosya yükleme akışı
- [ ] **Dosya yedeğinde tekrarsız saklama:** şu an her günlük/aylık/elle yedek `media`'nın tam kopyası. Seçenekler: restic veya borg (yeni araç, karar gerekir), `tar --listed-incremental`. Ne zaman: `media` 300 MB'ı veya disk %60'ı geçince. OPERASYON.md §5, §7, §8 ve yedek betiği birlikte değişir
- [ ] GitHub Actions'a frontend testleri (ilk testler yazıldığında, `.github/workflows/frontend.yml`)

Panel: [docs/PANEL.md](docs/PANEL.md) · Kurulum: [backend/README.md](backend/README.md) · Operasyon: [docs/OPERASYON.md](docs/OPERASYON.md).

### Operasyon kayıtları

Aylık geri yükleme provaları buraya yazılır: `tarih · yedek adı · kayıt sayıları · sorun`

- 2026-12-15 · `gunluk_2026-12-14_0300` · 35 tablo, 57 migration; 1 kullanıcı, 1 rol, 0 form, 0 yanıt, 1 aydınlatma metni, 7 işlem kaydı; dosya arşivi açıldı (0 dosya) · sorun yok. Anahtar ve parola doğrulandı (A1). Prova betiği sonradan repoya girdi (`ops/geri_yukleme_provasi.sh`)

## Bekleyen kararlar

- (şu an yok)

## Tamamlananlar

- [x] **İlk makale özeti yayında** (2026-12-18, K-52, #128): "Her Şey [MASK]'ta Gizli"; gövde `frontend/src/components/blog/ozel/`'da, başlık, özet, konular, künye ve GitHub bağlantısı panelden. Blog listesinde, RSS'te ve site haritasında
- [x] **Hakkımızda metni** (2026-12-17, onaylandı): tüzüğün 4. ve 5. maddelerinden, kuruluş yılıyla; İngilizcesi de güncellendi. Alt bilgiye GitHub organizasyonu eklendi
- [x] **İletişim ve kurum bilgileri** (2026-12-17): topluluk e-postası ve Instagram alt bilgide ve kurum bilgisinde (`email`, `sameAs`), kuruluş yılı 2026 (`foundingDate`); İngilizce ad ("Natural Language Processing and Artificial Intelligence Research Society") onaylandı
- [x] Ekip: akademik danışmana Kaggle ve Hugging Face bağlantıları (panelde yalnızca danışmanın formunda; sitede diğer profiller gibi düğme)
- [x] **OPERASYON.md §12 "Canlıya ilk geçiş" listesi işaretlendi** (2026-12-17): akışlar canlıda denendi, davet zinciri çalışıyor (kalan üyeler davet ediliyor); açık kalan tek madde ikinci yedek anahtarı (C)
- [x] Kısa sayfalarda (tek gönderili gündem, 404) alt bilgi ekranın ortasında kalıyordu; artık sayfanın altına oturuyor
- [x] **Sitenin zemini kırık beyaz** (K-51): `#FAF9F6`, bant, etiket ve çizgi tonları da aynı sıcaklıkta (`tokens-site.css`); panel ve kayıt sayfası saf beyazda
- [x] **Koyu tema yalnızca telefon ve tablette** (K-50): bilgisayarda site her zaman açık temada; dokunmatik cihazda cihaz koyu temadaysa koyu (`hover: none` ve `pointer: coarse`)
- [x] Alt bilgide boş İletişim sütunu gizlendi; gündem süzgecinde yalnızca gönderisi olan etiketler, tek etiket varsa süzgeç yok (#120)
- [x] **İlk duyuru yayında** (2026-12-17): "DİYAK | Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu", kapak görseli `og-gorsel.html`'den 1600×840
- [x] GitHub organizasyonunda Secret scanning ve Push protection açık (herkese açık repolarda); organizasyon profilinde (`diyak-firat/.github`) site bağlantısı (2026-12-17)
- [x] **Search Console ve Bing Webmaster Tools** (2026-12-17): `diyak.org.tr` alan adı mülkü (topluluğun Google hesabı, Cloudflare'de TXT), site haritası gönderildi (ilk gün "Getirilemedi"; haritada şimdilik ana sayfa ve `/en/`, içerik geldikçe kendiliğinden büyür); Bing Search Console'dan içe aktarıldı. Yandex isteğe bağlı, yapılmadı
- [x] **Hesaplar topluluğa bağlı** (2026-12-17): servislerin sahibi veya kurtarma adresi topluluğun e-postası, GitHub organizasyonunda 3 owner, ortak şifreler ve 2FA bilgileri parola yöneticisinde (kullanılan her servis bağlı)
- [x] **E-posta kotası ve akşam özeti** (K-49): her e-postanın önceliği var (kritik / önemli / bildirim / düşük); alıcı başına günlük sayaç, `.env`'deki günlük, aylık ve kredi sınırlarının %100 / %90 / %70 / %50'sinde ilgili öncelik durur ve işlem kaydına düşer. Onay bekleyenler, silme ve düzeltme istekleri anında değil, 18:00'de kişi başına tek özetle (geri çekilen iş girmez). Kredinin %60'ında ve 6 Mart 2027'de teknik sorumluya uyarı; kullanım teknik sorumlunun ana ekranında. SenderTR krediyi alıcı başına düşüyor (sunucuda denendi: 1 e-posta, 2 alıcı = 2 kredi)
- [x] **Erişim izleme** (2026-12-17): UptimeRobot, topluluğun hesabı; site ve panelin sağlık adresi ve üyelik formunun sayfası 5 dakikada bir, uyarı topluluğun adresine (OPERASYON.md §10). Sağlık adresi ve kayıt sayfası artık HEAD de kabul ediyor (UptimeRobot HEAD gönderiyordu, 405 alıyordu; #112, #113)
- [x] **Arama motorları için site tarafı** (K-48): derlemede `sitemap.xml` ve `robots.txt` (bağımlılıksız eklenti, derlenen sayfalardan; boş bölüm haritada da yok), ana sayfada kurum bilgisi (schema.org Organization, `logo.png`), ana sayfa başlığı topluluğun adını taşıyor, `diyak.pages.dev` için `noindex`
- [x] **Geri yükleme provası betiği** `ops/geri_yukleme_provasi.sh` (OPERASYON.md §8 yeniden yazıldı): eski komutlardaki dosya deseni (`gunluk_*.age` → `*.dump.age`) ve olmayan tablo adı düzeltildi; hata olursa durur, yalnızca sayıları yazar, geçici veritabanını her durumda siler. Sahte veriyle uçtan uca denendi, shellcheck CI'da
- [x] **Şifre belirleme bağlantısı** (K-47): şifresini unutan kişiye teknik sorumlu Kullanıcılar ekranından e-postayla 48 saat geçerli, tek kullanımlık bağlantı gönderir; şifreyi kişi belirler, 2FA'ya dokunulmaz, oturumlar düşer, giriş kilidi kalkar, işlem kaydına yazılır; anahtar sunucu kayıtlarında gizli. PANEL.md §9, PANEL-KULLANIM §5 ve §8
- [x] Formların hazır Sınıf sorusuna "5. sınıf" ve "6. sınıf" (tıp; diş hekimliği, veteriner, eczacılık)
- [x] **Yedek doğrulandı** (2026-12-15): yedek anahtarı ve parolası çalışıyor, ilk geri yükleme provası başarılı (ayrıntı: Operasyon kayıtları)
- [x] **Panelin e-posta gönderimi:** SenderTR (yurt içi), 587 + STARTTLS; gönderen `noreply@diyak.org.tr` (gelen kutusu yok), yanıtlar `EPOSTA_YANIT_ADRESI`'ne (Reply-To, #96). DKIM ve DMARC (`p=none`) Cloudflare'de; kök alan adında SPF bilerek yok (dönüş adresi SenderTR'nin `bounce.` alt alanında). Değerler sunucudaki `.env`'de
- [x] **Çalışan sistemin ilk günü** (2026-12-14): Başkan ve Başkan Yardımcısı hesapları ve 2FA, "Üyelik kaydı" formu yayında (`form.diyak.org.tr/kayit/uyelik-kaydi/`, FÜ aydınlatma metni), ilk günlük yedek alındı ve bilgisayara çekildi. Davet formunun çift gönderimi düzeltildi, kayıtlarda davet anahtarı gizlendi (#102)
- [x] **İzleme** (healthchecks.io, topluluğun hesabı): saatlik, günlük ve aylık yedek, gece görevleri (`GECE_IZLEME_ADRESI`) ve bilgisayara çekme; sinyal gelmezse e-posta. `www.` → kök alan adı yönlendirmesi (301)
- [x] **Site canlıda** (2026-12-14): Cloudflare Pages (kök `frontend`, `npm run build`, `dist`, `NODE_VERSION=22`, `DIYAK_API`, `DIYAK_API_ZORUNLU=1`), `diyak.org.tr` ve `www.` bağlandı, panelin deploy hook'u `SITE_DERLEME_ADRESI`'nde (denendi: HTTP 200, derleme başladı). Not: `*.pages.dev` adresleri Türkiye'deki sağlayıcılarda engelli; site yalnızca kendi alan adıyla paylaşılır
- [x] **Panel canlıda** (2026-12-14): `/opt/diyak`, `.env` (alan adları, VPN ağı, SMTP), `secrets/`, Caddy ve Let's Encrypt (`panel.`, `form.`; DNS only), Admin yalnızca VPN'den, deneme e-postası, ilk Başkan daveti. Konteyner kullanıcısının grubu 10001 yapıldı (#97; gizli dosyalar okunamıyordu)
- [x] **Yedek kuruldu:** `alicilar.txt` (şimdilik bir anahtar), cron (saatlik, günlük, aylık), `yedekci` (yalnızca VPN'den, salt okunur), ilk elle yedek; bir geliştirici bilgisayarına her gün 10:00'da VPN üzerinden çekiliyor
- [x] **Aydınlatma metni kararı** (kullanıcı, 2026-12-14): bütün formlarda Fırat Üniversitesi'nin "Öğrenci Topluluğu Üyesi İlgili Kişi Aydınlatma Metni" kullanılır (migration ile yüklü); etkinlik formları için ayrı metin yazılmaz
- [x] **Sunucu temel kurulumu** (Ubuntu 24.04, 1 vCPU / 2 GB / 25 GB): SSH yalnızca anahtarla ve root girişi kapalı, UFW (dışarıya 80, 443, 51820/udp), 2 GB swap, Docker, saat dilimi, `/yedek` ve `/opt/diyak`; WireGuard VPN kuruldu, SSH artık yalnızca VPN'den. Kişi ekleme ve çıkarma OPERASYON.md §2'de
- [x] **Blog** (K-40): panelde `blog` uygulaması, Blog ekranı, kod bloklu editör, `/api/blog/`, Yardım; sitede `/blog` listesi (konu süzgeci), yazı sayfası (makale künyesi, yazar), kod renklendirme ve Kopyala düğmesi, menü, `/blog/rss.xml`
- [x] **A4 · Etkinlikler ve formlar** (PANEL.md §12; K-29–K-35): etkinlik duyuruda, form oluşturucu, onay, paylaşım, formun doldurulan sayfası
- [x] **A5 · Yanıtlar ve saklama**: yanıt tablosu (arama, durum süzgeci, sayfalama), durum ve katılım işaretleme, katılmama notu, CSV (formül enjeksiyonu korumalı, BOM), tek yanıt silme (YK, onay penceresi), görüntüleme / CSV / silme işlem kaydında; gece görevi: kapanışı geçen formu kapatma, silinme tarihi gelen yanıtları silme ve arşivleme, kapanışsız formda yanıt başına saklama
- [x] **A6 · Cilalama**: ana ekranda açık formlar ve doluluk, aydınlatma metni ekranı, Sorun bildir, panelde Yardım (9 anlatım, sahte veriyle ekran görüntüleri; `araclar/yardim_goruntuleri.py`), `docs/PANEL-KULLANIM.md` sadeleştirildi (giriş, hesap, roller, teknik sorumlu, KVKK; ekran anlatımları Yardım'da)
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
