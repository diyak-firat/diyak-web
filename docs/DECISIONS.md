# Kararlar

Projede alınan önemli kararlar ve gerekçeleri. Yeni bir karar alındığında en alta eklenir. Bir karar değişirse eskisi silinmez, "Yerini aldı: K-xx" notu düşülür.

Biçim: **Karar** · **Gerekçe** · **Bedeli** (vazgeçtiğimiz şey)

---

### K-01 · Statik site ile başla, backend'i ihtiyaç doğunca ekle
**Tarih:** 2026-10-27
**Karar:** Faz 1 tamamen statik (Astro). Django backend, ilk dinamik ihtiyaçla (üyelik, başvuru, dosya yükleme) Faz 2'de eklenir.
**Gerekçe:** Bugünkü içerik seyrek değişiyor. Statik site ücretsiz barınır, bakım istemez, saldırı yüzeyi yok denecek kadar azdır.
**Bedeli:** Faz 2'de backend ile frontend'i bağlama işi ayrıca yapılacak.

### K-02 · Monorepo: `frontend/` ve `backend/` aynı repoda
**Tarih:** 2026-11-03
**Karar:** Tek repo, iki ana klasör.
**Gerekçe:** Küçük ekip, tek yerde doküman ve iş takibi. Agent'lar tüm bağlamı tek repoda görür.
**Bedeli:** Yayın ayarlarında kök klasörü belirtmek gerekiyor (`frontend`).

### K-03 · Frontend: Astro
**Tarih:** 2026-10-27
**Karar:** Astro, `output: 'static'`, TypeScript strict.
**Gerekçe:** İçerik odaklı sitelerde neredeyse hiç JS göndermeden hızlı HTML üretir. Markdown içerik ve i18n desteği yerleşik. Öğrenmesi kolay.
**Bedeli:** Hugo kadar "yıllarca dokunmadan çalışan" bir ikili değil; Node bağımlılıklarının güncel tutulması gerekir.

### K-04 · Stil: sade CSS ve tasarım değişkenleri, UI kit yok
**Tarih:** 2026-10-27
**Karar:** Renkler, yazı tipleri ve boşluklar `tokens.css` içinde. Bootstrap, Tailwind UI, shadcn gibi hazır kitler kullanılmaz.
**Gerekçe:** Hazır kitler sitenin "yapay zekâ ile üretilmiş" gibi görünmesinin başlıca nedeni. Tasarım sistemi küçük, sade CSS yeterli.
**Bedeli:** Bileşenleri kendimiz yazıyoruz.

### K-05 · Yazı tipleri kendi sunucumuzdan
**Tarih:** 2026-11-03
**Karar:** Source Serif 4, IBM Plex Sans, IBM Plex Mono `@fontsource` paketleriyle siteyle birlikte sunulur.
**Gerekçe:** Google Fonts'a istek, ziyaretçi IP'sinin yurt dışına gitmesi demek (KVKK). Ayrıca daha hızlı ve çevrim dışı çalışır.
**Bedeli:** Yok denecek kadar az; paket boyutu birkaç yüz KB artar.

### K-06 · Faz 1 içeriği repoda: Markdown ve JSON
**Tarih:** 2026-11-03
**Karar:** Gündem gönderileri `src/content/gundem/*.md`, ekip `src/data/ekip.json`, kaynaklar `src/data/kaynaklar.json`.
**Gerekçe:** Veritabanı gerekmez, her değişiklik git geçmişinde izlenir, şema hatası derlemede yakalanır.
**Bedeli:** Kod bilmeyenler için GitHub web arayüzü gerekir (bkz. CONTENT.md). İçerik paneli kararı bekliyor.

### K-07 · Yayın: Cloudflare Pages
**Tarih:** 2026-10-27
**Karar:** Statik site Cloudflare Pages'te. main'e birleşen her commit yayına çıkar, her PR için önizleme linki üretilir.
**Gerekçe:** Ücretsiz, sunucu bakımı yok, PR önizlemesi inceleme sürecini kolaylaştırıyor.
**Bedeli:** Statik site yurt dışında barınıyor. Faz 1'de kişisel veri toplanmadığı için sorun değil. Faz 2'de kişisel veri işleyen backend için ayrı karar gerekecek.

### K-08 · Backend: Django 5.2 LTS + PostgreSQL (Faz 2)
**Tarih:** 2026-10-27
**Karar:** Django, PostgreSQL, Redis, Celery/RQ, S3 uyumlu object storage.
**Gerekçe:** Ekip Python biliyor. Kimlik doğrulama, yetkilendirme, CSRF, migration ve Django Admin hazır. Agent'lar Django'yu iyi yazıyor. LTS sürüm uzun süre güvenlik güncellemesi alır.
**Bedeli:** Node tabanlı bir full-stack çözüme göre iki ayrı dil ve çalışma ortamı.

### K-09 · Uygulama durumsuz (stateless)
**Tarih:** 2026-10-27
**Karar:** Oturumlar Redis'te veya veritabanında, dosyalar object storage'da. Uygulama sunucusunda kalıcı veri tutulmaz.
**Gerekçe:** Büyüdükçe kod değiştirmeden yeni kopya açılabilir. Ölçeklenebilirliğin asıl şartı bu.
**Bedeli:** Yerel geliştirmede de Redis ve MinIO gibi servisleri çalıştırmak gerekecek (Docker Compose ile).

### K-10 · Git çalışma düzeni
**Tarih:** 2026-11-03
**Karar:**
- Commit dili Türkçe, Conventional Commits biçiminde.
- Her iş branch'te, PR ile birleşir. Yalnızca "Squash and merge".
- CODEOWNERS yok; PR'ı müsait olan kişi inceler.
- Tek geliştirici varken onay şartı yok; ikinci geliştirici gelince en az 1 onay zorunlu.
- PR şablonu var; önce/sonra ekran görüntüsü zorunlu değil.
**Gerekçe:** Küçük ekip için yeterince düzenli, gereksiz yük getirmeyen bir akış.
**Bedeli:** —

### K-11 · Test ve CI zamanla eklenecek
**Tarih:** 2026-11-03
**Karar:** Başlangıçta GitHub Actions yok. İlk testler yazıldığında (en geç Faz 2 başında) her PR'da `check`, `build` ve testleri çalıştıran bir iş akışı eklenir.
**Gerekçe:** Henüz test edilecek mantık neredeyse yok. Yerelde `npm run check` ve `npm run build` yeterli.
**Bedeli:** Bu süreçte denetim geliştiricinin disiplinine kalıyor.

### K-12 · Akademik Danışman, Yönetim'den ayrı gösterilir
**Tarih:** 2026-10-29
**Karar:** Ekip sayfasında Danışman ayrı bölümde, Yönetim yalnızca Başkan ve Başkan Yardımcısı.
**Gerekçe:** Tüzük Madde 6'ya göre Yönetim Kurulu, Genel Kurul'un seçtiği öğrencilerden oluşur. Danışman Rektörlükçe görevlendirilir ve Genel Kurul'a denetçi olarak katılır. Diğer yönetim kurulu üyeleri birimlerde göründüğü için Yönetim bölümünde tekrar edilmez.
**Bedeli:** —

### K-13 · PostgreSQL'i kendimiz yönetiyoruz, yedekleme kurallara bağlı
**Tarih:** 2026-11-27
**Karar:** PostgreSQL yönetilen bir hizmette değil, kendi yurt içi VPS'imizde Docker içinde çalışır. Saatlik, günlük ve aylık otomatik yedek alınır; yedekler `age` ile şifrelenir ve yurt içinde sunucu dışına kopyalanır. Migration içeren her yayından önce elle yedek zorunludur; yayın betiği son 15 dakikada elle yedek görmezse migrate çalıştırmaz. Ayrıntı: OPERASYON.md.
**Gerekçe:** Veri çok küçük, yurt içinde yönetilen PostgreSQL seçeneği az. Kendi yönetimimizde veri yurt içinde kalır, ek maliyet olmaz. Elle yedek kuralı, işi agent'lara bıraktığımızda da yedeğin unutulmamasını garanti eder.
**Bedeli:** Yedek izleme, aylık geri yükleme provası ve sürüm yükseltmeleri bizim sorumluluğumuzda.

### K-14 · Yedeklerin ek kopyası geliştirici bilgisayarına çekilir
**Tarih:** 2026-11-27
**Karar:** Uzak depoya ek olarak, şifreli günlük/aylık/elle yedekler yetkili bir geliştiricinin bilgisayarına her gün **çekilir** (pull). Sunucuda bu iş için yalnızca `/yedek` klasörünü salt okunur gören, komut çalıştıramayan bir kullanıcı vardır.
**Gerekçe:** Ucuz ve yurt içinde kalan ek bir kopya. Çekme yöntemiyle sunucu ele geçirilse bile bilgisayara erişilemez ve sunucuda silinen yedekler bilgisayarda kalır.
**Bedeli:** Kişisel cihazda kişisel veri tutulduğu için asgari kurallar var: yalnızca şifreli dosya, anahtar parolasız durmaz, Yönetim Kurulu'na yazılı bildirim, görev bitince silme (OPERASYON.md §7). Disk şifreleme önerilir ama zorunlu değil. Bu kopya uzak deponun yerini tutmaz.

### K-15 · Yönetim paneli: kendi panelimiz (Wagtail ve Sveltia yerine)
**Tarih:** 2026-11-27
**Karar:** Faz 2'de yönetimin ve birim ekiplerinin kullanacağı panel, Django üzerinde kendimiz yazdığımız dar kapsamlı bir paneldir: duyurular, etkinlik kayıt formları, yanıtlar ve ekip sayfası. Panel sitenin `tokens.css` dosyasını kullanır, tamamen Türkçedir. Giriş, oturum, 2FA, HTML temizleme ve dosya yükleme gibi güvenlik parçaları hazır kütüphanelerle (Django auth, `django-otp`, `django-axes`, `nh3`) yapılır, kendimiz yazmayız. Faz 2'de gündem gönderileri ve ekip bilgileri Markdown/JSON'dan Django'ya taşınır. Yayına giden her şey Yönetim Kurulu onayından geçer. Django Admin yalnızca teknik sorumlular içindir. Tasarım: PANEL.md.
**Gerekçe:** Editörlerin ihtiyacı birkaç işle sınırlı. Wagtail'i Astro ile kullanmak ek parçalar (API, önizleme kurulumu) gerektiriyordu ve kullanmayacağımız çok özellik getiriyordu. Kendi panelimiz sitemizle aynı görünür, editörler GitHub hesabı açmak zorunda kalmaz.
**Bedeli:** Panelin bakımı bizde. Kapsam dar tutulmazsa devralacak ekibe yük olur. Zamanlı yayın, sürüm geçmişi gibi hazır özelliklerden vazgeçiliyor. İçerik türleri çok artarsa Wagtail'e geçiş yeniden değerlendirilir.

### K-16 · Esnek form oluşturucu; yalnızca aydınlatma onayı zorunlu
**Tarih:** 2026-11-27
**Karar:** "Form oluştur"a basıldığında ad, soyad, e-posta, bölüm ve sınıf alanları hazır gelir ama kaldırılabilir veya isteğe bağlı yapılabilir. Alan sayısında sınır yoktur. Alan türleri sınırlıdır (kısa/uzun metin, e-posta, tek/çoklu seçim, onay kutusu). Kaldırılamayan tek alan **aydınlatma metni onayıdır**; açık rıza alanı form ayarında istenirse eklenir. Her formun zorunlu aydınlatma metni ve saklama süresi vardır, süre dolunca yanıtlar otomatik silinir. Form, Yönetim Kurulu'nun panelde işaretlediği bir kontrol listesiyle onaylanmadan yanıta açılmaz. Herkese açık form sayfaları (`/kayit/<slug>/`) Django tarafından, sitenin tasarımıyla sunulur.
**Gerekçe:** Ekiplerin farklı etkinlikler için farklı bilgilere ihtiyacı var. Alan türlerinin sınırlı olması doğrulamanın form tanımından sunucuda otomatik üretilmesini sağlıyor. KVKK'nın asgari gereği (aydınlatma) sistem tarafından zorunlu tutuluyor; gereksiz veri istenip istenmediğini Yönetim Kurulu onayda denetliyor. Form durumu (açık, kapalı, kontenjan) canlı olduğu için statik sitede değil backend'de sunulması gerekiyor.
**Bedeli:** Özel nitelikli veri istenmesini sistem tek başına engelleyemiyor, onay kontrol listesine dayanıyor. Dosya yükleme, ödeme ve koşullu sorular ilk sürümde yok.

### K-17 · Panel girişi ve yetki dağıtımı
**Tarih:** 2026-11-27
**Karar:**
- Panel `panel.<alan-adi>` adresinde, internete açık; koruma hesap düzeyinde: zorunlu 2FA, hatalı giriş kilidi, yeni cihaz uyarısı. Django Admin ve SSH yalnızca VPN üzerinden.
- Hesaplar yalnızca davetle açılır. İlk Başkan hesabını teknik sorumlu açar; sonraki davetleri ve rol atamalarını **Başkan ve Başkan Yardımcısı** yapar.
- Roller: Yönetim Kurulu, Editör, Danışman (salt görüntüleme), Teknik. Form sahipliği form bazında verilir.
- Her rol atamasının bitiş tarihi vardır (varsayılan: dönem sonu). Süre dolunca rol kendiliğinden düşer; her dönem roller yeniden dağıtılır.
- Onaylar, Yönetim Kurulu üyesinin panele kendi hesabıyla girip onaylamasıyla verilir; e-postadaki bağlantıyla onay verilmez.
**Gerekçe:** Birim ekiplerinden teknik olmayan kişilerin VPN kurmasını istemek kullanımı zorlaştırır; 2FA'lı hesap koruması bu ölçekte yaygın ve yeterli bir yöntem. Rolleri tüzükteki görev sahiplerinin dağıtması yetkiyi topluluğun yapısıyla eşleştiriyor. Bitiş tarihli roller, öğrenci ekiplerinin her yıl değişmesine rağmen eski üyelerin yetkisinin açık kalmasını engelliyor.
**Bedeli:** Panel giriş sayfası internetten görülebilir; korumanın hesap düzeyinde iyi uygulanması (2FA zorunluluğu, kilit, testler) şart. Her dönem başında rollerin yeniden atanması gerekiyor.

### K-18 · Faz 1 kısa tutulur, ekip sayfası da panelden yönetilir
**Tarih:** 2026-11-27
**Karar:** Faz 1'de duyuru yazmak için ayrı bir araç (Sveltia vb.) kurulmaz; Faz 2'ye hızla geçilir. Faz 1'de gerekirse içerik GitHub web arayüzünden eklenir (CONTENT.md). Faz 2'de ekip sayfası da panelden, Yönetim Kurulu onayıyla yönetilir; sitede yalnızca yayın için yazılı onayı işaretlenmiş kişiler görünür.
**Gerekçe:** Kısa ömürlü geçici bir araç kurmak, sonradan sökülecek bir parça demek. Ekip bilgisi dönem başında toplu değiştiği için panelden ve onayla yönetilmesi ekip için kolaylık, KVKK açısından da kayıt sağlıyor.
**Bedeli:** Faz 2 gelene kadar içerik değişiklikleri geliştiricilerden geçiyor.

### K-19 · Başlangıçta tek sunucu: deneme ortamı aynı sunucuda, uzak yedek geliştirici bilgisayarlarında
**Tarih:** 2026-11-27
**Karar:** Başlangıçta 4 GB'lık tek bir yurt içi VPS kullanılır. Deneme (staging) ortamı aynı sunucuda, canlıdan tamamen ayrı bir Docker Compose projesi olarak çalışır: ayrı veritabanı, ayrı şifreler, yalnızca sahte veri, gerçek e-posta göndermez, yalnızca VPN'den erişilir ve yalnızca deneme yapılırken açıktır. Kalıcı bir uzak depo kurulana kadar yedeklerin sunucu dışındaki kopyası, şifreli yedeklerin en az bir, mümkünse iki geliştiricinin bilgisayarına her gün çekilmesidir (K-14); her çekme izleme servisine sinyal gönderir. Gerçek veri ilk günden canlı ortamda doğar, taşınması gerekmez. Ayrıntı: OPERASYON.md §7 ve §12.
**Gerekçe:** İkinci sunucu başlangıçta gereksiz maliyet. Trafik düşükken 4 GB iki ortama yetiyor. Deneme ortamındaki veri atılabilir olduğu için ileride ikinci sunucuya taşımak zahmetsiz.
**Güncelleme (2026-12-13):** Ölçümle 1 vCPU, 2 GB RAM ve 25 GB SSD'nin yettiği görüldü: canlıya benzer kurulum tek çekirdekte saniyede ~150 form gönderimi ve ~280 form sayfası karşıladı, yük altında bütün servisler ~330 MB kullandı. Şartları: 2 GB swap, görsel işlemenin bellek sınırları (K-46), Docker kayıt sınırı ve yayında eski imaj temizliği (OPERASYON.md §2, §6). Deneme ortamı açıkken ~300 MB daha gerekir.
**Bedeli:** Deneme ortamı canlıyla aynı kaynakları paylaşıyor; başvuru dönemlerinde kapalı tutulmalı. Sunucu dışındaki tek kopya kişisel bilgisayarlarda olduğu için çekmenin aksamadığı izleme servisiyle takip edilmeli. Kalıcı uzak depo (ör. üniversite depolama alanı) bulununca eklenecek.

### K-20 · Önce masaüstü, mobil görünüm sonra toparlanacak
**Tarih:** 2026-11-27
**Karar:** Mevcut mobil görünüm yeterli değil. Sitenin masaüstü tasarımı ve işlevleri tamamlandıktan sonra tüm sayfaların mobil görünümü ayrı bir çalışma olarak ele alınacak. O zamana kadar değişiklikler masaüstünde kontrol edilir; telefonda yalnızca taşma ve kırılma olmaması (yatay kaydırma, üst üste binme, kullanılamayan düğme) aranır.
**Gerekçe:** Tasarım masaüstünde oturmadan mobil için ayrıntılı çalışmak iki kez iş yapmak demek.
**Bedeli:** Bu süreçte telefon kullanıcıları için deneyim sınırlı. Panelin telefondan kullanılabilirliği (PANEL.md) bu mobil çalışmanın parçası olarak ele alınır.

### K-21 · Logo renkleri sitenin renk tanımlarından gelir
**Tarih:** 2026-11-27
**Karar:** Logo, `design/logo/` altındaki SVG'ler ve sitedeki `Logo.astro` olarak kullanılır. Renkleri `tokens.css` ile aynıdır: lacivert `#1E2142`, mercan `#E5533A`. İlk referans PNG'lerdeki biraz farklı tonlar esas alınmaz.
**Gerekçe:** Logo ile sitenin renkleri tek kaynaktan gelir, iki ayrı lacivert ve mercan oluşmaz.
**Bedeli:** Eski PNG'ler kullanılırsa ton farkı görünür; yeni basılı ve dijital materyaller `design/logo/` dosyalarından üretilmeli.

### K-22 · Kurum logoları: üst menüde yalnızca FÜ logosu, SKS adıyla
**Tarih:** 2026-11-27
**Karar:** Üst menüde Fırat Üniversitesi'nin resmî kurumsal kimlik kılavuzundan alınan dairesel logosu durur (`frontend/public/logolar/firat.svg`). SKS Daire Başkanlığı'nın ayrı bir logosu bulunmadığı için SKS üst menüde yer almaz; tam adı alt bilgide yazar.
**Gerekçe:** Tüzük 9/7 "adı ve/veya logosu" der; ad yeterli. SKS'nin kendi sitesi de FÜ logosunu kullanıyor. Var olmayan bir logo uydurulmaz.
**Bedeli:** SKS ileride resmî bir logo yayımlarsa üst menüye eklenip eklenmeyeceği yeniden değerlendirilir.

### K-23 · API katmanı: Django REST Framework
**Tarih:** 2026-11-27
**Karar:** Faz 2'deki API, Django REST Framework (DRF) ile yazılır. API'nin kapsamı dardır: Astro'nun derleme sırasında okuduğu salt okunur, yalnızca yayımlanmış içeriği döndüren uç noktalar (`/api/duyurular/`, `/api/etkinlikler/`, `/api/ekip/`; PANEL.md). Panel, formlar, giriş ve yetki DRF'den değil, Django görünümleri ve şablonlarından geçer. DRF'nin tarayıcıdan gezilebilen API arayüzü (browsable API) kapalı tutulur, yalnızca JSON döner.
**Gerekçe:**
- Topluluk her yıl el değiştirir. DRF en yaygın Django API kütüphanesi; yeni gelen öğrencinin bilme, sorusuna yanıt bulma ve agent'ların doğru kod yazma olasılığı en yüksek olan seçenek (ARCHITECTURE.md ilke 4: yaygın framework).
- Uzun ömürlü ve geniş bakım ekibine sahip; Django sürümleriyle uyumu düzenli izleniyor. Django Ninja daha genç ve bakımı daha dar bir ekibe dayanıyor.
- Serializer'larda alanlar tek tek yazılır (`fields = [...]`, `__all__` yasak). Ekip uç noktasının yalnızca yayın onaylı alanları döndürmesi (KVKK) böylece kodda açıkça görünür ve test edilir.
- Ninja'nın üstünlükleri (daha az kod, tip ipuçları, hız, otomatik OpenAPI) üç salt okunur uç noktada belirgin bir kazanç sağlamıyor.
**Bedeli:** DRF'de aynı iş için biraz daha fazla kod yazılır (serializer + view/viewset). Kullanılmayan özellikler bilinçli olarak kapalı tutulmalı:
- Genel ayarda yalnızca `JSONRenderer` açık (browsable API yok); varsayılan izin **kapalı** (`DEFAULT_PERMISSION_CLASSES = [IsAdminUser]`), varsayılan kimlik doğrulama sınıfı yok.
- Herkese açık uç noktalar görünüm düzeyinde açıkça `AllowAny` alır ve yalnızca `ReadOnlyModelViewSet` / `ListAPIView` gibi salt okunur görünümlerdir. Yazma işlemi API'den yapılmaz.
- Her uç nokta için "taslak/onaysız kayıt dönmüyor" ve "izin verilmeyen alan dönmüyor" testleri yazılır.

### K-24 · Compose dosyaları: sunucu tanımı kökte, yerel eklenti ayrı
**Tarih:** 2026-11-27
**Karar:** Repo kökündeki `docker-compose.yml` canlı ve deneme sunucusunda tek başına kullanılan servis tanımıdır (OPERASYON.md'deki `/opt/diyak/` yerleşimiyle uyumlu). Yerel geliştirme ayarları (`runserver`, kodun konteynere bağlanması, `127.0.0.1:8000` portu, test araçlarını içeren `dev` imajı) `docker-compose.dev.yml` içindedir ve yalnızca yerel `.env` dosyasındaki `COMPOSE_FILE=docker-compose.yml:docker-compose.dev.yml` satırıyla devreye girer. Sunucudaki `.env` bu satırı içermez. Gizli bilgiler Docker secrets ile `secrets/*.txt` dosyalarından okunur (`AD_FILE` ortam değişkenleri). Redis, MinIO ve ClamAV onları kullanan ilk özellikle eklenir.
**Gerekçe:** Yerelde ve sunucuda aynı servis tanımı çalışır; `docker compose exec -T db ...` gibi komutlar (AGENTS.md, OPERASYON.md) iki yerde de aynı kalır. `docker-compose.override.yml` kullanılmadı çünkü sunucuda repo çekildiğinde otomatik yüklenip geliştirme ayarlarını canlıya taşırdı.
**Bedeli:** Yerelde `.env` dosyası kurulmadan `docker compose` canlı ayarlarla başlar; kurulum adımı `backend/README.md` dosyasında.

### K-25 · Giriş güvenliği: django-otp, django-axes, segno; IP saklanmaz
**Tarih:** 2026-11-28
**Karar:** Panel girişi iki adımlıdır: Django'nun şifre doğrulaması, ardından `django-otp` ile TOTP kodu. Hatalı şifre kilidi `django-axes` ile yapılır (aynı e-postayla 5 hatalı denemede 30 dakika). Kurulum ekranındaki karekod `segno` ile üretilir. Django Admin de `OTPAdminSite` ile 2FA ister. Yeni cihaz uyarısı için tarayıcıya imzalı bir çerez bırakılır; sunucuda cihaz kaydı tutulmaz. Oturum süreleri (8 saat, 1 saat hareketsizlik) küçük bir ara katmanla uygulanır.
**Gerekçe:**
- Giriş, oturum ve 2FA için sınanmış kütüphaneler kullanılır (PANEL.md §1, AGENTS.md). `django-otp` hatalı kodlarda bekleme süresi uygular; ayrıca yazmaya gerek kalmaz.
- `segno` saf Python'dur, bağımlılığı yoktur ve `django-otp`'nin desteklediği iki karekod kütüphanesinden biridir. `qrcode` + Pillow'a göre daha hafif.
- PANEL.md §6 IP saklamayı yasaklar. Axes'in IP alanı `AXES_CLIENT_IP_CALLABLE` ile boş bırakılır, kilit yalnızca e-postaya göre uygulanır. Axes aynı e-postanın denemelerini tarayıcı bilgisinden bağımsız topladığı için tarayıcı değiştirerek kilit atlatılamaz (testi var); bu yüzden `axes.W006` uyarısı susturuldu. Axes'in ayrıntılı logları kapalıdır (`AXES_VERBOSE=False`), loglara e-posta yazılmaz.
**Bedeli:** IP'ye göre kilit olmadığı için biri bir kullanıcının e-postasını bilerek o hesabı 30 dakika kilitleyebilir. Küçük bir kullanıcı kitlesinde kabul edilebilir; sorun olursa yeniden değerlendirilir. Herkese açık formların IP başına sınırı (Redis'te kısa süreli sayaç) ayrı bir iştir (A4).

### K-26 · Panel metin editörü: Tiptap; Astro–API bağlantısı sonra
**Tarih:** 2026-11-28
**Karar:** Panelde duyuru metni Tiptap ile yazılır. Araç çubuğu PANEL.md §9'daki izin listesiyle sınırlıdır: kalın, italik, başlık (h2/h3), madde ve numaralı liste, alıntı, bağlantı. Tiptap npm paketleri tek bir JavaScript dosyasına derlenir ve bu dosya backend'in statik dosyalarına konur; Docker imajı Node gerektirmez. Editör yalnızca kolaylıktır: sunucu, gelen HTML'i her kayıtta `nh3` ile temizler. Astro'nun gündemi `/api/duyurular/`'dan çekmesi A2'nin panel ve API kısmı bittikten sonra, hosting kararı verilince ayrı bir işte yapılır.
**Gerekçe:**
- Tiptap'ın çekirdeği MIT lisanslıdır, hazır bir arayüz dayatmaz; araç çubuğu sitenin tasarımıyla (`tokens.css`) yazılabilir. Trix daha sade ama kendi görünümünü ve izin listemizde olmayan öğeleri (ör. ek dosya) getirir.
- Astro'yu API'ye bağlamak site derlemesini çalışan bir backend'e bağımlı kılar. Hosting (KVKK) kararı verilmeden bunu yapmak siteyi yayınlanamaz hale getirebilir.
**Bedeli:** Panel için küçük bir JS derleme adımı olur (PANEL.md §11'deki "metin editörü tek istisnadır" kuralı). Derlenmiş dosya repoda tutulur; paket güncellenince yeniden derlenir.

### K-27 · Ekip fotoğrafları: Pillow ile işlenir, sunucu diskinde durur
**Tarih:** 2026-11-28
**Karar:** Panelden yüklenen ekip fotoğrafları Pillow ile açılıp doğrulanır, döndürme bilgisine göre çevrilir, kare kırpılıp 800×800'e küçültülür ve JPEG olarak **yeniden kodlanır** (EXIF ve gömülü ek veri atılır). Dosyalar şimdilik sunucu diskinde, Docker'ın `media` volume'ünde durur ve `/medya/` altından sunulur (canlıda Caddy). Her yükleme yeni bir dosyadır; onaylı ekip sayfası eski fotoğrafı göstermeye devam edebilir.
**Gerçekleşme şekli:** Ekip sayfası panelde serbestçe düzenlenen bir çalışma kopyasıdır. Onaya gönderilince o anki hali (yalnızca yazılı yayın onayı olan kişiler ve herkese açık alanlar) `ekip.Degisiklik` kaydına donmuş olarak yazılır; `/api/ekip/` en son onaylananı döndürür.
**Gerekçe:**
- ARCHITECTURE.md'deki akış (presigned URL, object storage, ClamAV) kişisel ve özel dosyalar (başvuru ekleri vb.) içindir. Ekip fotoğrafları herkese açık yayımlanacak görsellerdir ve yalnızca 2FA ile giriş yapmış panel kullanıcıları yükler.
- Object storage hosting kararına bağlı. Django'nun dosya depolama katmanı (`STORAGES`) sayesinde ileride kod değişmeden object storage'a geçilebilir.
- Yeniden kodlama, bir görüntü dosyasına gizlenmiş içeriğin yayına çıkmasını engeller; virüs taraması bu görseller için şart değildir.
**Bedeli:** `media` volume'ü veritabanı gibi yedeklenmeli (STATUS.md). Hiçbir sürümde kullanılmayan eski fotoğraf dosyaları birikir; temizliği gece görevine eklenecek.

### K-28 · Önbellek ve kısa ömürlü sayaçlar: Valkey + django-redis
**Tarih:** 2026-11-28
**Karar:** Herkese açık formların istek sınırı (IP başına sayaç) ve önbellek için Compose'a bir Valkey servisi eklendi; Django `django-redis` ile bağlanır (`REDIS_URL`). Kalıcılık kapalı (`--save ''`, `--appendonly no`), bellek 64 MB ile sınırlı. Port dışarı açılmaz. Testler bellek içi önbellek kullanır.
**Gerekçe:**
- PANEL.md §9 spam koruması için kısa süreli sayaç ister ve IP'nin veritabanına yazılmasını yasaklar (§6). Süreli anahtarlar (TTL) bunun için en basit yoldur; sayaçlar kendiliğinden silinir.
- Valkey, Redis'in Linux Foundation altındaki BSD lisanslı çatalıdır ve aynı protokolü konuşur. Redis 7.4 sonrası sürümlerin lisansı değişti; ileride lisans sorusu çıkmasın diye Valkey seçildi. `django-redis` ikisiyle de çalışır.
- Kalıcılık kapalı olduğu için yedeklenecek bir şey tutmaz; yeniden başlayınca sayaçlar sıfırlanır, bu kabul edilebilir.
**Bedeli:** Sunucuda bir konteyner daha (birkaç MB bellek). Valkey çökerse form gönderimi istek sınırı denetiminde hata vermemeli (A4'te ele alınır).

### K-29 · Form yanıtları 10 yıl saklanır; katılım işaretlenir
**Tarih:** 2026-11-28
**Karar:** Etkinlik formlarının ilk aydınlatma metni, Fırat Üniversitesi'nin "Öğrenci Topluluğu Üyesi İlgili Kişi Aydınlatma Metni"dir (üniversitenin açık rıza sistemi). Bu metin faaliyet ve üye kayıt listelerinin 10 yıl saklanacağını söyler; PANEL.md'deki "etkinlikten 90 gün sonra sil" önerisi kaldırıldı, varsayılan saklama süresi aydınlatma metnindeki süre (10 yıl) oldu. Süre dolunca yanıtlar yine otomatik silinir. Ayrıca etkinlikten sonra her kayıt için katılım (katıldı / katılmadı) işaretlenir; yeni formların yanıt tablosunda, tekil alanı daha önce "katılmadı" işaretli bir yanıtla eşleşen kişinin yanında bilgi notu çıkar.
**Gerekçe:** Kullanıcı kararı (2026-11-28). Kontenjanlı etkinliklerde, daha önce kayıt olup gelmeyen kişileri ikinci sıraya koymak topluluk için faydalı. Saklama süresi üniversitenin yayımladığı metinle uyumlu olmalı.
**Bedeli:**
- Katılımcı verisi 10 yıl panelde ve yedeklerde durur; yetki ve işlem kaydı kuralları bu yüzden daha önemli hale gelir.
- Metin e-posta adresini ve topluluk üyesi olmayan katılımcıları açıkça saymıyor. Formlarda yalnızca aydınlatma onayı zorunlu, diğer alanlar kaldırılabilir; hangi alanların sorulacağına form hazırlanırken ve Yönetim Kurulu onayında dikkat edilir. Etkinliklere özgü bir aydınlatma metni için SKS ve kvkk@firat.edu.tr'ye danışılması STATUS.md'de.

### K-30 · Form alan türleri, kayıt usulü ve editör ekleri
**Tarih:** 2026-11-28
**Karar:**
- Alan türlerine `acilir_liste`, `tarih` (tarih veya tarih-saat), `olcek` (başı ve sonu editörce ayarlanır, uç etiketleri isteğe bağlı) eklendi. Seçimli alanlarda isteğe bağlı "Diğer: ___" seçeneği var. `kisa_metin` alanına isteğe bağlı biçim denetimi geldi: öğrenci numarası veya telefon.
- Kayıt usulü form başına seçilir: **ilk gelen** (kontenjan dolunca yeni kayıtlar yedek listeye düşer, form kapanmaz) veya **başvuru** (kapanıştan sonra kabul / yedek / ret seçimi). Yanıtın `durum` alanı bu yüzden eklendi.
- Editör forma kapak görseli, sorulara görsel ve PDF ekleri ekleyebilir. Katılımcı tarafında dosya yükleme yok.
**Gerekçe:** Kullanıcı kararları (2026-11-28). Başvuru usulü, daha önce kayıt olup katılmayanları ikinci sıraya koyma isteğiyle (K-29) birlikte çalışır. Öğrenci numarası biçimi, formlar arası eşleştirmeyi e-postadan daha güvenilir yapar. Görseller K-27 akışından geçer.
**Bedeli:** PDF ekleri K-27'nin görsel istisnasını genişletir: PDF yeniden kodlanamaz. Bu yüzden yalnızca editör yükler, tür içerikten doğrulanır, boyut sınırlıdır ve ziyaretçiye indirme (`Content-Disposition: attachment`, `nosniff`) olarak sunulur, sayfa içinde açılmaz.

### K-31 · Etkinlik, duyurunun bir parçasıdır
**Tarih:** 2026-11-28
**Karar:** Paneldeki ayrı Etkinlikler ekranı kaldırıldı. Etkinlik, etiketi "Etkinlik" olan duyurunun içinden açılır ve düzenlenir: biçim (yüz yüze / çevrim içi, açılır liste), başlangıç, isteğe bağlı bitiş, yer ve yalnızca yüz yüze etkinlikte harita bağlantısı. Etkinliğin adı duyurunun başlığıdır. Duyurular listesine etkinlik tarihi sütunu ve "yaklaşan / geçmiş etkinlikler" süzgeci eklendi. `Etkinlik` modeli kalır; kayıt formları ona bağlanır.
**Gerekçe:** Kullanıcı kararı (2026-11-28). Aynı iş (etkinlik açmak) iki yerden yapılabiliyordu ve iki yerdeki seçenekler farklıydı (duyurudan açılan etkinlikte bitiş ve çevrim içi yoktu); editörler hangisini kullanacağını bilemezdi. Etkinlik sitede zaten yalnızca bir duyurunun altında görünür. Tek yerden düzenlenince etkinliğin tarihi ve yeri duyuruyla aynı onay kuralına girer: yayındaki etkinliği yalnızca Yönetim Kurulu değiştirir.
**Bedeli:** Duyurusu olmayan etkinlik açılamaz. Kayıt formu bir etkinliğe bağlanacaksa önce etkinlik duyurusu taslağı yazılır (yayımlanması gerekmez).

### K-32 · Silme isteği ve Başkan onayı; yanıtı olan etkinlik iptal edilir
**Tarih:** 2026-11-28
**Karar:**
- Editör ve Yönetim Kurulu yalnızca hiç yayımlanmamış, kayıt formu olmayan taslağı doğrudan siler.
- Yayımlanmış duyuruyu veya formu olan etkinliği silmek için gerekçeli **silme isteği** gönderilir. Başkan veya Başkan Yardımcısı onaylar ya da reddeder.
- Başkan ve Başkan Yardımcısı doğrudan silebilir. Herkes için silme önce bir onay penceresi açar; pencere neyin silineceğini yazar. JavaScript kapalıysa ayrı onay sayfası açılır.
- Kayıt yanıtı alınmış etkinlik silinmez, **iptal edilir**: sitede görünmez, formları kapanır, yanıtlar saklama süresince kalır.
**Gerekçe:** Kullanıcı kararı (2026-11-28). Kullanıcının sözleriyle: "kimse için yanlışlıkla sil e tıkladım etkinlik iptal oldu gibi bir durum yaşanmasın"; silmede yalnızca editörlere güvenilmemeli. Yanıtlar topluluğun en önemli verisidir ve saklama süresi aydınlatma metnine bağlıdır (K-29). Bir etkinliğin iptali bu süreyi kısaltmamalı; kişi talebiyle tek yanıt silme ayrı yoldan yapılır (§8).
**Bedeli:**
- Editör yayımlanmış bir yazım hatalı duyuruyu kendisi kaldıramaz; Yönetim Kurulu "yayından kaldır"ı kullanır, silmek için Başkan'ın onayı beklenir.
- Silinen duyuruların içeriği geri gelmez (yalnızca yedekten); işlem kaydında kim, ne zaman, kimin isteğiyle sildiği kalır.

### K-33 · Aynı kişiden birden çok yanıt varsayılan olarak kabul edilir
**Tarih:** 2026-11-28
**Karar:** Forma "aynı kişiden birden çok yanıt kabul et" ayarı eklendi ve varsayılan olarak açık. Açıkken aynı tekil değerle (ör. e-posta) yeni yanıt gönderilebilir. Kontenjanda kişi tek sayılır ve en son yanıtı geçerlidir; yanıt tablosunda kişinin yanıtları birlikte görünür. Kapalıyken eski kural geçerli: ikinci yanıt veritabanı kısıtıyla reddedilir (`tekil_kilit`). Yanıt geldikten sonra ayar ve tekil alan değiştirilemez.
**Gerekçe:** Kullanıcı kararı (2026-11-28): katılımcı formu yanlış doldurmuş olabilir; Google Formlar'daki "başka bir yanıt gönder" gibi düzeltme imkânı olmalı.
**Bedeli:**
- Bir kişinin tablo satırı birden çok olabilir; kontenjan hesabı ve CSV'de "en son yanıt" kuralı uygulanmalı (kayıt sayfası ve A5).
- Başkası bir kişinin e-postasını yazarak onun adına yeni yanıt gönderebilir. Eski yanıt silinmez, ikisi de tabloda görünür; form sahibi fark eder. Kontenjanlı ve hassas formlarda ayar kapatılabilir.

### K-34 · Formun paylaşımı: duyuru düğmesi, bağlantı, karekod; kayıt sonrası bağlantı
**Tarih:** 2026-11-28
**Karar:**
- Etkinliğe bağlı açık form, sitede etkinlik duyurusunun altında "Kayıt ol" / "Başvur" düğmesiyle açılır.
- Her form için panelde paylaşım bağlantısı ve karekod (PNG, SVG) üretilir; karekod için var olan `segno` kullanılır.
- Kayıt sayfaları sitenin alan adı altındadır (`KAYIT_ADRESI`), panel adresinde değil.
- Forma "kayıt sonrası mesaj" ve "kayıt sonrası bağlantı" (ör. WhatsApp grubu) eklendi.
- Tek yanıt kabul eden formda tarayıcı hatırlanır ve yeniden gelen kişiye form yerine bu mesaj ve bağlantı gösterilir.
- Kopyalama düğmesi yalnızca simgedir (ekran okuyucu için adı "Bağlantıyı kopyala").
**Gerekçe:** Kullanıcı kararı (2026-11-28). Etkinliğe bağlı olmayan formlar (üyelik kaydı, anket) sosyal medyada ve afişte paylaşılacak. Üyelik kaydı resmî değil pratik bir kayıt; sonunda topluluğun WhatsApp grubuna katılım bağlantısı verilecek. PANEL.md'deki "QR kod kapsam dışı" maddesi bilet/giriş karekodu içindi; paylaşım karekodu kapsama alındı.
**Bedeli:**
- Kayıt sonrası bağlantı, formu gönderen herkese görünür; bağlantıyı Yönetim Kurulu onay kontrol listesinde doğrular.
- Sitedeki düğmenin durumu (ör. kontenjan dolunca "Yedek listeye kaydol") site yeniden derlenince güncellenir. Kayıt sayfası her zaman güncel durumu kendisi gösterir.

### K-35 · Form türü, PDF'li onay sorusu, isteğe bağlı açık rıza
**Tarih:** 2026-11-28
**Karar:**
- "Kayıt usulü" ayarı **Form türü** oldu: Kayıt (ilk gelen), Başvuru, Anket / geri bildirim. Son düğmenin yazısı türe göre sabittir (Kayıt ol / Başvur / Gönder); editör değiştiremez. Anket kontenjan almaz ve etkinliğe bağlı olsa bile sitede düğme çıkarmaz. Veritabanında alan adı `kayit_usulu` olarak kaldı, yalnızca seçenek eklendi.
- Onay kutusu sorusuna formun PDF eklerinden biri bağlanabilir: "Etkinlik kurallarını okudum, kabul ediyorum (Kurallar, PDF)". Bağlanmayan PDF'ler formun başında indirme bağlantısıdır.
- Aydınlatma onayı zorunlu kalır; formda metnin tamamı ve resmî kaynağının bağlantısı gösterilir.
- Açık rıza kutusu **isteğe bağlıdır**; işaretlemeyen de formu gönderir. Kutunun yanındaki cümleyi editör yazar.
**Gerekçe:** Kullanıcı kararları (2026-11-28).
- Etkinliğe bağlı bir memnuniyet anketinin sonunda "Kayıt ol" yazması ve sitede ikinci bir kayıt düğmesi çıkarması editörü yanıltıyordu.
- KVKK'ya göre hizmetin ön şartı yapılan açık rıza geçersiz sayılır.
- Açık rıza tek bir somut izindir (ör. fotoğraf paylaşımı); ayrı bir belge gerektirmez.
**Bedeli:** Serbest düğme yazısı yok: üyelik kaydı gibi formlar da "Kayıt ol" ile biter.

### K-36 · Kaynaklar panelden yönetilir; sıralama ve silme istekleri
**Tarih:** 2026-11-29
**Karar:**
- `/kaynaklar` sayfasındaki yayınlar, veri kümeleri ve araçlar `kaynaklar` uygulamasından yönetilir ve duyurularla aynı onay akışından geçer.
- Bir kaynak satırı: tür, başlık, tek satırlık "bilgi satırı" (yazarlar, yayın yeri, yıl ya da açıklama, boyut, lisans), en çok 6 bağlantı (yalnızca https), isteğe bağlı bir PDF ve BibTeX. Hiçbir alanda HTML yoktur.
- Bilgi satırı yapılandırılmış alanlara bölünmedi. Yazar ve yıl bilgisi BibTeX'te zaten var.
- İsteğe bağlı **açıklama** (birkaç cümlelik özet, düz metin) yalnızca `/kaynaklar` sayfasında görünür; ana sayfadaki satırlar kısa kalır (kullanıcı kararı, 2026-11-29).
- Sıra yalnızca yayındaki kaynaklar içindir. Yönetim Kurulu sırayı doğrudan değiştirir, editör sıralama isteği gönderir. Beklerken liste değişen istek geçersiz olur.
- Silme duyurulardaki K-32 kurallarıyla yapılır (silme isteği, Başkan veya Başkan Yardımcısı kararı).
- `/api/kaynaklar/` sitenin `kaynaklar.json` şemasıyla aynı alanları döndürür. Dosyadaki üç kayıt yer tutucu olduğu için panele aktarılmaz.
- PDF formlardaki kurallarla doğrulanır ve yalnızca indirme olarak sunulur. Yalnızca yayındaki kaynağın PDF'i herkese açıktır.
**Gerekçe:** Kullanıcı kararı (2026-11-29). Kaynaklar sitenin panelden değiştirilemeyen tek sık güncellenen bölümüydü. Editörün sıra ve silme konusunda da istek gönderebilmesi istendi.
**Bedeli:**
- Sitedeki sıra da onaydan geçtiği için küçük bir sıra değişikliği Yönetim Kurulu'nu bekler.
- Kaynaklar sitede ancak Astro API'den beslenince görünür (STATUS, "Site panel içeriğini göstersin").

### K-37 · Duyurularda kapak görseli, metin içi görsel ve metin içi PDF
**Tarih:** 2026-11-29 (aynı gün düzeltildi: PDF'ler metin içine alındı, açıklama görünen alt yazı oldu)
**Karar:**
- Duyuruya isteğe bağlı kapak görseli, metin içinde görsel ve metin içinde PDF bağlantısı eklenebilir. Görseller formlardaki ve ekip fotoğraflarındaki akıştan geçer: Pillow ile yeniden kodlanır, EXIF silinir. PDF'ler formlardaki PDF kurallarıyla doğrulanır.
- `nh3`: `img[src, alt]` eklendi; `src` yalnızca `/medya/duyurular/gorseller/<32 hex>.jpg`. Bağlantı `href`'i `https:`, `mailto:` veya `/medya/duyurular/belgeler/<32 hex>.pdf` olabilir. Editör de yalnızca bu adresleri kabul eder; yapıştırılan dış görseller girmez.
- Görselin açıklaması isteğe bağlı bir **alt yazıdır** ve ekranda görünür (kullanıcı kararı: açıklama yalnızca `alt` niteliğinde kaldığında hiçbir yerde görünmüyordu). Metinde `<figure><img alt=""><figcaption>…</figcaption></figure>`; ekran okuyucu iki kez okumasın diye `alt` boştur. API'de kapak `{adres, alt_yazi}`.
- Özet taslakta boş olabilir; onaya göndermek için gerekir. Böylece form özet yüzünden reddedilip seçilen kapak görseli kaybolmaz.
- Ayrı "PDF ekleri" bölümü ve `DuyuruEki` tablosu kaldırıldı (kullanıcı kararı; tablo hiçbir sunucuya çıkmamıştı). PDF, editörde görünen adıyla bir bağlantı olarak metne girer.
- Görsel ve PDF düğümleri yeni bir npm paketi eklenmeden, Tiptap çekirdeğiyle yazıldı.
- API metindeki görsel ve PDF adreslerini ve kapağı tam adres olarak verir; site derlenirken indirir (STATUS, Astro–API maddesi).
- Statik dosya adreslerine değişiklik zamanından sürüm eki konur (`?v=`); güncellenen panel betiği tarayıcı önbelleğinden eski haliyle gelmez.
**Gerekçe:** Kullanıcı kararı (2026-11-29). Duyurular afiş, fotoğraf ve program belgesiyle paylaşılıyor. Dış görsellere izin vermek izleme pikseli ve EXIF'li dosya riski taşır.
**Bedeli:**
- Metinden çıkarılan görsel veya PDF dosyası diskte kalır (STATUS: kullanılmayan dosyaları silen gece görevi).
- Metindeki PDF'ler ve görseller, duyuru yayımlanmadan da tahmin edilemez adresleriyle erişilebilirdir (ekip fotoğraflarıyla aynı yaklaşım). Canlıda PDF klasörü yalnızca indirme olarak sunulmalı.
- Görsel ve PDF eklemek JavaScript gerektirir.

### K-38 · Site panel içeriğini derleme sırasında API'den okur
**Tarih:** 2026-11-29
**Karar:**
- Astro, `DIYAK_API` ortam değişkeni tanımlıysa gündemi `/api/duyurular/`'dan, ekibi `/api/ekip/`'ten, kaynakları `/api/kaynaklar/`'dan derleme sırasında okur. Tanımlı değilse site bugünkü dosyalardan derlenir (`src/content/gundem`, `src/data/*.json`).
- API'den okunan bölümde dosyadaki örnekler kullanılmaz; ikisi karışmaz. Panelde yayımlanmış ekip yoksa ekip sayfası `ekip.json`'dan derlenir.
- Bir uç noktaya ulaşılamazsa uyarı yazılır ve o bölüm dosyalardan derlenir. `DIYAK_API_ZORUNLU=1` ise derleme durur. Canlı derlemede açık tutulur, çünkü bir ağ hatası canlı siteyi yer tutucu içeriğe döndürmemeli.
- Duyuru kapakları, metindeki görseller ve PDF'ler, kaynak PDF'leri ve ekip fotoğrafları derlemenin sonunda sitenin `/medya/` klasörüne kopyalanır; içerikteki adresler yerel yola çevrilir (`frontend/src/lib/api.mjs`, `src/entegrasyon/medya.mjs`). Site çalışırken panel sunucusuna bağlı değildir. Yalnızca panelin kendi adresindeki ve güvenli biçimdeki yollar kopyalanır. PDF'ler Cloudflare'de `_headers` ile yalnızca indirme olarak sunulur.
- Yeni bağımlılık eklenmedi (Node'un `fetch`'i kullanılır).
**Gerekçe:** Kullanıcı kararı (2026-11-29): sunucu kararını beklemeden yapılsın, adres sonra değişsin; API'ye ulaşılamazsa site dosyalarla derlensin.
**Bedeli:**
- İçerik siteye ancak yeniden derlemeyle gelir. Panelde yayımlama veya yayından kaldırma derlemeyi tetikleyen deploy hook'u ayrı iş (STATUS).
- Ana sayfadaki ilk kaynaklar artık API'deki genel sıraya göre gelir (önce yayınlar).

### K-39 · Panelde yayın sonrası site derlemesi (deploy hook)
**Tarih:** 2026-11-29
**Karar:**
- Sitede görünen içeriği değiştiren her işlem sitenin yeniden derlenmesini ister: onay, yayındaki düzenleme, yayından kaldırma, silme, iptal, sıralama, form açma ve kapama.
- Bu işlemler zaten işlem kaydına yazıldığı için tetikleme tek yerden yapılır (`denetim.kayit.kaydet` → `apps/site_derleme.py`). Yeni bir işlem eklenince ayrıca bağlamak gerekmez.
- İstek işlem veritabanına yazıldıktan sonra ve arka planda gönderilir; panelin yanıtını bekletmez, başarısız olursa yalnızca günlüğe yazılır.
- Art arda gelen işlemler 60 saniyelik pencerede birleşir: ilki hemen, pencere içindekiler için pencere bitince bir kez daha istenir (Valkey sayacı).
- Adres (`SITE_DERLEME_ADRESI`) gizlidir ve yalnızca sunucudaki `.env`'de tutulur.
- Yerel tanıtım için `araclar/yerel_site.py` siteyi panelin API'sinden derleyip sunar ve API değişince yeniden derler. Yerelde konteynerden bilgisayara gelen bağlantıyı güvenlik duvarı engelleyebildiği için yön terstir.
**Gerekçe:** Kullanıcı isteği (2026-11-29): panelde yapılan değişikliğin sitede göründüğü gösterilebilsin. K-38 ile site içeriği derlemede okuduğu için derlemenin tetiklenmesi gerekiyordu.
**Bedeli:**
- Panel süreçlerinde kısa ömürlü iş parçacıkları açılır. Birden çok süreçte birleştirme önbellek sayacıyla yapılır; önbelleğe ulaşılamazsa her işlem ayrı derleme ister.
- Kontenjanın dolması gibi işlem kaydına düşmeyen değişiklikler (sitede "Yedek listeye kaydol" yazısı) bir sonraki derlemede görünür.

### K-40 · Blog: makale özetleri ve kod blokları
**Tarih:** 2026-12-07
**Karar:**
- Sitede ayrı bir `/blog` bölümü açılır. Yazılar çoğunlukla bir makalenin teknik özetidir. Panelde ayrı `blog` uygulaması ve Blog ekranı; onay akışı, silme kuralları (K-32), kapak ve metin içi görseller duyurularla aynıdır.
- Duyurudan farkı: isteğe bağlı makale künyesi (ad, yazarlar, yer, yıl, https bağlantı), yazar adı (kişinin onayıyla) ve en çok 5 konu (blog sayfasında süzme).
- Kod blokları: Tiptap'in hazır kod bloğu ve satır içi kod eklentileri açılır (yeni paket yok). Sunucu `pre` ve `code`'a yalnızca blog yazısında izin verir; `class` yalnızca listedeki diller için `language-<dil>` olabilir (Python, Bash, JSON, YAML, SQL, JavaScript, LaTeX, düz metin).
- Kod sitede derleme sırasında renklendirilir: Astro'nun kendi `Code` bileşeni (Shiki), `css-variables` temasıyla; renkler yalnızca `tokens.css` değişkenlerinden gelir (DESIGN.md). Her bloğun üstünde dil adı ve *Kopyala* düğmesi vardır; JavaScript kapalıyken kod okunur, düğme çıkmaz. Kod çalıştırılmaz.
**Gerekçe:** Kullanıcı isteği (2026-12-07): blog makale özetlerinden oluşacak ve teknik olacak; zaman zaman Python kodu gerekecek. Renklendirme ve alanlar kullanıcı seçimi.
**Bedeli:**
- Duyuru ve blog için iki ayrı model ve ekran takımı var; ortak akış `apps/onay` ve temizleme kodunda paylaşılır.
- Panel önizlemesinde kod tek renktir; renklendirme yalnızca sitede görünür.

### K-41 · Canlı ortamda Caddy: iki adres, yol kuralları, ziyaretçi IP'si
**Tarih:** 2026-12-07
**Karar:**
- Dışarıya yalnızca Caddy açılır (80, 443). TLS sertifikası otomatik alınır. Caddy yalnızca canlı sunucuda başlar (`COMPOSE_PROFILES=canli`); yerelde ve deneme ortamında başlamaz.
- İki adres vardır (`.env`): `PANEL_ALANI` panel, API ve panelin statik dosyaları; `KAYIT_ALANI` yalnızca `/kayit/`, statik dosyalar ve formun görselleri (kapak ve soru görselleri). Panel adresinde `/kayit/` yoktur, kayıt adresinde panel, API ve Admin yoktur. Django'nun izinli adresleri, `PANEL_ADRESI` ve `KAYIT_ADRESI` bu iki değerden üretilir.
- Django Admin yalnızca `YONETIM_AGI`'ndan (VPN) açılır; tanımsızsa kimseye açılmaz.
- `/medya/formlar/ekler/` ve `/medya/kaynaklar/belgeler/` doğrudan açılmaz (Django'nun indirme adresleri kullanılır); `/medya/duyurular/belgeler/` her zaman indirme olarak, `nosniff` ile sunulur.
- Ziyaretçinin IP'si (yalnızca kayıt formunun istek sınırı için; saklanmaz): Caddy bağlantının IP'sini `X-Real-IP` olarak yazar ve ziyaretçinin gönderdiğini ezer; Django canlıda yalnızca bu başlığı okur. Caddy'nin önünde bir CDN olursa aralıkları `GUVENILIR_VEKILLER`'e yazılır.
- `collectstatic` web konteyneri her başladığında `static` volume'üne yapılır; Caddy salt okunur bağlar. Yeni paket (WhiteNoise vb.) eklenmedi.
**Gerekçe:** STATUS'taki "kayıt sayfası canlıya çıkarken" maddesi; `REMOTE_ADDR` Caddy arkasında herkes için aynı olduğundan istek sınırı tüm ziyaretçileri tek kişi sayardı.
**Bedeli:**
- Kayıt sayfalarının adresi K-42 ile `form.<alan-adi>` oldu.
- Gizli dosyalar `root:10001`, `640` olmalı (OPERASYON.md §3).

### K-42 · Kendi alan adı; kayıt sayfaları `form.` alt adresinde
**Tarih:** 2026-12-08
**Karar:**
- Topluluk kendi alan adını alır (ör. `diyak.org.tr`); üniversiteden alt alan adı istenmez.
- Üç adres: `<alan-adi>` site (Cloudflare Pages), `panel.<alan-adi>` panel, `form.<alan-adi>` herkese açık form sayfaları. Paylaşılan form bağlantısı `form.<alan-adi>/kayit/<adres>/` olur. K-34'teki "kayıt sayfaları sitenin alan adı altındadır" maddesinin yerini alır.
- Alt adresin adı `form.`: kayıt formlarının yanında başvuru ve anketler de burada (kullanıcı kararı, 2026-12-08). Adresteki `/kayit/` yolu kodda sabittir, örnek bağlantı: `form.<alan-adi>/kayit/memnuniyet-anketi/`.
- `panel.` ve `form.` doğrudan sunucuyu gösterir. Alan adının DNS'i Cloudflare'de olursa bu iki kayıt "DNS only" (gri bulut) olur, Cloudflare proxy'si kullanılmaz.
**Gerekçe:** Kullanıcı kararı (2026-12-08). Sitenin adresindeki `/kayit/` isteklerini Cloudflare üzerinden sunucuya aktarmak, form verisini (ad, e-posta) yurt dışındaki Cloudflare sunucularından geçirirdi (KVKK, yurt dışına aktarım); ayrıca ek aktarma kodu ve IP okuma karmaşası getirirdi. Ayrı alt adres kod değişikliği gerektirmez (`KAYIT_ALANI`, K-41).
**Bedeli:** Paylaşılan bağlantı biraz daha uzun. Sitedeki "Kayıt ol" düğmeleri ve karekodlar `KAYIT_ADRESI`'nden üretildiği için ayrıca iş yok.

### K-43 · İçeriği olmayan bölüm yayımlanmaz
**Tarih:** 2026-12-12
**Karar:**
- Gündem, blog, kaynaklar ve ekip için derleme sırasında içerik olup olmadığına bakılır (`frontend/src/lib/bolumler.ts`). Boş bölümün liste sayfası ve RSS beslemesi üretilmez (adres 404 verir). Menüde, alt bilgide, ana sayfada ve 404 sayfasında o bölüme bağlantı çıkmaz. "Yakında" yazısı yoktur.
- Liste sayfaları bu yüzden `[...yol].astro` (RSS `[rss].xml.ts`) biçimindedir: `getStaticPaths` bölüm doluysa tek yol, boşsa hiç yol döner.
- Ekip: API yanıt verdiyse ve panelde yayımlanmış ekip yoksa (`donem: null`) veya kimse yoksa ekip boş sayılır. `ekip.json`'daki yer tutuculara yalnızca API tanımlı değilken ya da ulaşılamazken dönülür; gündem, blog ve kaynaklar zaten böyle çalışıyordu.
**Gerekçe:** Kullanıcı kararı (2026-12-12). Site yayına çıktığında ekip bilgileri ve ilk içerik hazır olmayacak; boş ya da "yakında" yazan sayfa yarım görünür. Önceki davranışta panelde ekip yayımlanmamışken canlı sitede "[Ad Soyad]" yer tutucuları görünürdü.
**Bedeli:** Bölümün açılması bir derleme gerektirir; bu, panelin yayın işlemlerinde zaten tetiklenir (K-39). Boş koleksiyon için Astro derlemede "collection is empty" uyarısı yazar; bu beklenen bir durumdur.

### K-44 · Koyu tema sistemin ayarından gelir
**Tarih:** 2026-12-12
**Karar:**
- Site, ziyaretçinin işletim sistemi veya tarayıcısı koyu temadaysa koyu açılır (`prefers-color-scheme: dark`). Elle seçim düğmesi ve hatırlanan tercih yoktur, bu yüzden JavaScript de gerekmez.
- Renk değişkenlerinin adları aynı kalır; koyu değerler yalnızca sitenin okuduğu `tokens-koyu.css` dosyasındadır (`tokens.css` panelle ortak olduğu için ona girmez).
- Koyu temada yüzeyler nötr koyu gridir; lacivert kullanılmaz, Hakkımızda bandı ve alt bilgi de sayfayla aynı nötr tonlardadır (DESIGN.md "Koyu tema"). İlk sürümde her şey lacivert tona boyanmıştı ve tek renk bütün sayfayı kaplıyordu (kullanıcı geri bildirimi, 2026-12-12).
- **Panel ve kayıt sayfası (`form.`) bilinçli olarak yalnızca açık temadadır.** Panel iş ekranıdır ve ayrı, geniş bir stil dosyası vardır; koyu tema bakım yükünü ikiye katlar. Kayıt sayfası kısa bir formdur, açık temada okunur. Kullanıcı kararı (2026-12-12).
**Gerekçe:** Kullanıcı isteği (2026-12-12): tema sistem varsayılanına göre gelsin, elle seçilmesin.
**Bedeli:** Tasarım sistemine ikinci bir renk takımı eklendi; yeni renkler iki temada da kontrol edilir. Koyu temalı bir cihazda site koyu, panel açık açılır; bu kabul edildi.

### K-45 · İngilizce sürüm yalnızca sabit sayfalarda
**Tarih:** 2026-12-12
**Karar:**
- İngilizce sayfalar `/en/` altındadır: ana sayfa (`/en/`), ekip (`/en/team/`), kaynaklar (`/en/resources/`). Türkçe adreslerin öneki yoktur (Astro i18n, `prefixDefaultLocale: false`).
- Gündem, blog, 404, panel ve kayıt sayfaları yalnızca Türkçedir. İngilizce menü ve alt bilgi onlara "(in Turkish)" notuyla bağlanır; İngilizce ana sayfada gündem bölümü yoktur. Dar masaüstünde menüdeki not gizlenir, alt bilgide kalır.
- Sabit metinler ve menü `frontend/src/i18n/tr.ts` ve `en.ts` dosyalarındadır; `en.ts` Türkçenin tipini taşır, eksik metin derlemede hata verir. Bileşenler dili `Astro.currentLocale`'den okur. Ekip ve Kaynaklar sayfalarının gövdesi `components/sayfalar/` altında iki dilde ortaktır.
- Panelden gelen içerik çevrilmez (kaynak başlıkları, kişi adları, danışmanın birimi). Yalnızca görev ve birim adları küçük bir sözlükle çevrilir (Başkan → President, Birim Sorumlusu → Unit Lead, birimlerde Üye → Unit Member); sözlükte olmayan ad olduğu gibi kalır.
- Üst menüde dil geçişi (`EN` / `TR`): sayfanın öbür dildeki karşılığına, yoksa öbür dilin ana sayfasına gider. İki dilde de olan sayfalar `hreflang` bağlantılarıyla birbirini gösterir. İçeriği olmayan bölüm (K-43) iki dilde de üretilmez.
- Çeviri kelime kelime değildir; anlam aynı kalır, İngilizcenin ve NLP alanının alışılmış dili kullanılır (reading group, shared tasks, low-resource, Faculty Advisor).
**Gerekçe:** Kullanıcı isteği; diğer üniversitelerin toplulukları ve yabancı öğrenciler için topluluğu tanıtan sayfalar yeterli, sık değişen içeriği iki dilde tutacak emek yok.
**Bedeli:** Sabit bir metin değişince iki dosya da güncellenir. Topluluğun İngilizce adı ("Natural Language Processing and Artificial Intelligence Research Society") resmî bir ad değildir, yönetimle netleştirilmelidir.

### K-46 · Görsel işlemenin bellek sınırları
**Tarih:** 2026-12-13
**Karar:** Panelden yüklenen bütün görseller (ekip fotoğrafı, kapak, metin ve soru görselleri) tek bir ortak modülden geçer (`apps/gorsel.py`):
- En fazla 25 megapiksel (telefonların 24 MP fotoğrafları geçer), WebP'de 12 megapiksel. Sınır, görüntü açılmadan başlık bilgisinden denetlenir.
- JPEG baştan küçültülerek açılır (Pillow `draft`); kırpma ve küçültme ara kopya üretmeden tek adımda yapılır; döndürme ve renk dönüşümü küçük görsele uygulanır.
- Sunucuda aynı anda tek görsel işlenir (dosya kilidi; gunicorn worker'ları arasında da geçerlidir).
**Gerekçe:** 1 çekirdek / 2 GB sunucu ölçümü (2026-12-13). Açılmış görsel dosya boyutundan bağımsız olarak piksel başına 3–4 bayt tutar; eski kodda 49 MP'lik görsel 400–560 MB, 3,8 MB'lık 49 MP WebP 949 MB kullanıyordu ve 3 worker aynı anda görsel işleyebiliyordu. Yeni kodda 24 MP JPEG 13–43 MB, 24 MP PNG yaklaşık 120–215 MB, 12 MP WebP yaklaşık 190 MB; kilit sayesinde bu tepeler üst üste binmez. Pillow'un WebP çözücüsü açarken görüntüyü birkaç kez kopyaladığı için WebP'nin sınırı düşüktür. HEIC desteklenmez (eklentisi kurulu değil), reddedilir.
**Bedeli:** Aynı anda yüklenen ikinci görsel bir saniyeden kısa bir süre bekler. 25 MP'den büyük fotoğraflar (ör. 48–50 MP tam çözünürlük modu) ve 12 MP'den büyük WebP'ler reddedilir; kullanıcıya küçültmesi veya JPEG kaydetmesi söylenir.

### K-47 · Şifre belirleme bağlantısı yalnızca teknik sorumludan
**Tarih:** 2026-12-15
**Karar:**
- Herkese açık "şifremi unuttum" yoktur. Şifresini unutan kişiye teknik sorumlu Kullanıcılar ekranından e-postayla şifre belirleme bağlantısı gönderir (`accounts.SifreBelirleme`).
- Bağlantı tek kullanımlık ve 48 saat geçerlidir; belirtecin yalnızca SHA-256 özeti saklanır (davetteki gibi). Yeni bağlantı kişinin kullanılmamış eski bağlantısını siler. Kapatılmış hesapta bağlantı çalışmaz.
- Teknik sorumlu kendi hesabına gönderemez. Şifreyi yalnızca kişi belirler; teknik sorumlu şifreyi görmez, koymaz.
- 2FA'ya dokunulmaz: bağlantı yalnızca şifreyi değiştirir, girişte yine kod istenir. Telefon da kaybolduysa 2FA ayrıca sıfırlanır.
- Şifre belirlenince kişinin açık oturumları düşer, hatalı giriş kilidi kalkar, "şifreniz değiştirildi" e-postası gider. Bağlantının gönderilmesi (`sifre_baglantisi`) ve şifrenin belirlenmesi (`sifre_degistirme`, `kaynak: sifre_baglantisi`) işlem kaydına yazılır. Bağlantı adresi (`/sifre/<anahtar>/`) sunucu kayıtlarında gizlenir.
**Gerekçe:** Kullanıcı kararı (2026-12-14). İlk gün bir hesap şifre yazımı yüzünden kilitlendi ve şifre değiştirmenin panelden yolu yoktu (`manage.py changepassword` sunucu erişimi ister). Herkese açık sıfırlama, e-posta adresini bilen herkese bir saldırı yüzeyi açar ve küçük bir ekip için gereksizdir; teknik sorumlu kişiyi zaten tanır.
**Bedeli:** Teknik sorumlu ulaşılamazsa şifresini unutan kişi bekler. İkinci teknik sorumlu (STATUS C) bu bekleyişi kısaltır.

### K-48 · Site haritası bağımlılıksız, derlenen sayfalardan
**Tarih:** 2026-12-15
**Karar:**
- `sitemap.xml` ve `robots.txt` derleme sonunda küçük bir Astro eklentisiyle yazılır (`frontend/src/entegrasyon/site-haritasi.mjs`); `@astrojs/sitemap` eklenmez. Harita, Astro'nun derlediği HTML sayfalarının listesinden üretilir: 404, RSS ve panelden kopyalanan dosyalar girmez; içeriği olmayan bölüm (K-43) zaten üretilmediği için haritada da yoktur. Yeni sayfa için elle bir şey yapılmaz.
- Ana sayfada (Türkçe ve İngilizce) schema.org `Organization` bilgisi: ad, kısa ve resmî ad, logo (`public/logo.png`, `design/logo/diyak-profil.svg`'den 512 px), açıklama, üst kurum Fırat Üniversitesi; e-posta ve sosyal medya yalnızca doldurulmuşsa.
- Ana sayfanın başlığı "DİYAK · <topluluğun adı> · Fırat Üniversitesi"dir; diğer sayfalarınki değişmedi.
- `diyak.pages.dev` adresine `X-Robots-Tag: noindex` (`public/_headers`); arama motorları yalnızca `diyak.org.tr`'yi dizinler.
**Gerekçe:** Kullanıcı kararı (2026-12-15): yeni bağımlılık yerine elle yazılmış harita. Site küçük, `lastmod` ve hreflang'lı harita girdileri gerekmez (sayfalarda `hreflang` bağlantıları zaten var).
**Bedeli:** Haritada `lastmod` yok; arama motorları değişikliği taramayla bulur.

### K-49 · E-posta kotası ve akşam özeti
**Tarih:** 2026-12-17
**Karar:**
- Panelin her e-postasının bir önceliği vardır (kritik, önemli, bildirim, düşük). Gönderilen e-postalar alıcı başına günlük sayaca (`panel.EpostaSayaci`) yazılır; `.env`'deki günlük, aylık ve kredi sınırlarının %100 / %90 / %70 / %50'sine gelince ilgili öncelik gönderilmez ve işlem kaydına düşer. Boş bırakılan sınır uygulanmaz.
- Kredi, sağlayıcının panelinde görünen kalan kredi ve o günün tarihiyle girilir (`EPOSTA_KREDI`, `EPOSTA_KREDI_TARIHI`); sayaç o günden beri gönderilenleri düşer. İki değer birlikte güncellenerek sayaç sağlayıcıyla eşitlenir. Kredinin %60'ında ve `EPOSTA_KREDI_HATIRLATMA` gününde Teknik sorumlulara birer kez e-posta gider.
- Onay bekleyen işler, silme istekleri ve düzeltme istekleri anında değil, her gün 18:00'de (`OZET_SAATI`) kişi başına tek e-postalık **akşam özetiyle** bildirilir. Özet o anki duruma bakar; yeni bir şey yoksa gitmez. Silme kararı ve sıralama reddi tek kişiye gittiği ve seyrek olduğu için anında gider.
- Özeti ayrı bir servis değil, var olan `gece` servisi (`gece_zamanlayici`) çalıştırır.
**Gerekçe:** Kullanıcı kararı (2026-12-17). SMTP sağlayıcısının (SenderTR) ücretsiz paketi günde 100, ayda 3000 e-posta ve toplam yaklaşık 1000 kredi veriyor; krediyi alıcı başına düştüğü sunucuda denendi (tek e-posta, iki alıcı: 2 kredi). En büyük tüketici, Yönetim Kurulu'nun her onaya gönderimde ayrı ayrı aldığı bildirimdi. Akşam özeti hem krediyi korur hem de onaya gönderilip hemen geri çekilen içerikle Yönetim Kurulu'nu rahatsız etmez. Kredi satın alınınca sınırlar kullanımın çok üstüne çıkar ve boşaltılır.
**Bedeli:** Yönetim Kurulu onay bekleyen işi en geç akşam öğrenir (ana ekranda hemen görünür). Sayaç sağlayıcıdan bağımsızdır: panel dışından gönderilen e-postalar sayılmaz, kredi değerleri ara sıra sağlayıcının paneline bakılarak eşitlenir. Sağlayıcının günü veya ayı bizimkinden farklı sayıyorsa kritik e-postalar sınırın hemen altında reddedilebilir.

### K-50 · Koyu tema yalnızca telefon ve tablette
**Tarih:** 2026-12-17
**Karar:**
- Site bilgisayarda her zaman açık temadadır. Koyu tema (K-44) yalnızca dokunmatik cihazda ve cihaz koyu temadaysa açılır: `@media (prefers-color-scheme: dark) and (hover: none) and (pointer: coarse)`.
- Ayrım ekran genişliğine göre değil, giriş aygıtına göre yapılır: bilgisayarda pencereyi daraltan kişi koyu temayı görmez; dokunmatik ekranlı dizüstüler fareyle kullanıldığı için açık temada kalır. Tabletler telefon gibi cihazın temasını izler.
- K-44'ün geri kalanı (renk değerleri, elle seçim olmaması, panelin ve kayıt sayfasının yalnızca açık temada olması) aynen geçerlidir.
**Gerekçe:** Kullanıcı kararı (2026-12-17): bilgisayarda koyu tema profesyonel durmuyor; sitenin masaüstündeki yüzü tasarımın asıl hali olan açık tema olmalı. Telefonda cihaz temasına uymak gece okumada göz yormaz ve beklenen davranıştır.
**Bedeli:** Bilgisayarda koyu tema kullanan ziyaretçi siteyi açık görür. Fare bağlanmış tablet gibi sınırdaki cihazlarda tarayıcının bildirdiği birincil giriş aygıtı belirler.


## K-51 · Sitenin zemini kırık beyaz, panel beyaz

**Tarih:** 2026-12-17
**Karar:** Sitenin açık temasında sayfa zemini `#FAF9F6` (kırık beyaz); açık bant, etiket ve çizgi tonları da aynı sıcaklığa çekildi (`--tint #F2F1EC`, `--chip #EBEAE4`, `--line #E3E2DC`). Değerler yalnızca sitenin yüklediği `tokens-site.css`'tedir; ortak `tokens.css` ve paneldeki kopyası değişmez, panel ve kayıt sayfası saf beyazda kalır. Koyu tema (K-44, K-50) etkilenmez.
**Gerekçe:** Kullanıcı kararı (2026-12-17), yerelde birkaç ton karşılaştırıldıktan sonra: saf beyaz uzun metinde sert duruyordu; hafif kırık beyaz yayın ve dergi havasına, serif başlıklara uyar. Ton bilerek hafif tutuldu (sarıya kaçan zemin alışkanlığa göre değişen bir tercih). Panel bir çalışma aracı olduğu için tablolar ve formlar beyazda daha net okunur. Kontrast: gövde metni 16:1, en soluk metin (`--muted`) en koyu zeminde (`--chip`) 5.8:1.
**Bedeli:** Beyaz zeminli görseller (logo, şema) sitede kutu gibi görünür; saydam zemin tercih edilir. Site ile panel arasında küçük bir ton farkı olur.

## K-52 · Gövdesi repoda yazılan blog yazısı

**Tarih:** 2026-12-18
**Karar:** Editörün taşıyamadığı bir blog yazısının (açılır bölümler, akış şeması, grafik) gövdesi repoda bir Astro bileşeni olarak yazılabilir (`frontend/src/components/blog/ozel/`). Yazı yine panelde açılır ve onaydan geçer; başlık, özet, konular, yazar, makale künyesi ve yayın tarihi panelden gelir. Bileşen, yazının paneldeki adresiyle (slug) `ozel/index.ts`'e kaydedilir; bu adreste yazı yoksa kullanılmaz. Paneldeki metin bileşenin sonundaki yuvaya konur. Kişisel bilgiler (yazarın adı, kişisel GitHub bağlantısı gibi) bileşene değil panele yazılır.
**Gerekçe:** Kullanıcı kararı (2026-12-18). İlk makale özeti ("Her Şey [MASK]'ta Gizli") editörün dışında, sitenin tasarımına benzetilmiş tek bir HTML sayfası olarak hazırlandı. Sayfayı editöre taşımak emeği bozardı, olduğu gibi yayımlamak ise başlık, alt bilgi, koyu tema ve yazı tipleri açısından sitenin dışında kalırdı. Yazar adının repoya girmemesi de (AGENTS.md) yazının bilgilerinin panelde kalmasını gerektiriyor. Böylece yazı blog listesinde, RSS'te ve site haritasında kendiliğinden yer alır; panelden kaldırılınca sitedeki sayfası da kalkar.
**Bedeli:** Bu yazının gövdesi panelden düzenlenemez, değişiklik PR ister. Panelde yazının başlığı ilk kayıttan önce değişirse adres de değişir ve kaydın güncellenmesi gerekir. Kalıcı bir "hazır HTML yükleme" özelliği değildir; böyle yazılar çoğalırsa ayrı karar gerekir.
