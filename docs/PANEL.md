# Yönetim Paneli Tasarım Belgesi

Bu belge, yönetimin ve birim ekiplerinin duyuru yayımlamak, etkinlik kayıt formu açmak, yanıtları görmek ve ekip sayfasını güncellemek için kullanacağı **kendi panelimizin** tanımıdır. Kararlar ve gerekçeleri: [DECISIONS.md K-15, K-16, K-17, K-18](DECISIONS.md).

> **Agent'lar için:** Bu belge panelin kapsamını ve kurallarını tanımlar. Kapsam dışındaki bir özelliği eklemeden, veri modelini değiştirmeden veya §9'daki güvenlik kurallarından birini gevşetmeden önce kullanıcıya sor. Uygulama sırası §12'de; her aşamanın kabul ölçütleri sağlanmadan sonrakine geçme.

## İçindekiler

1. [Amaç ve ilkeler](#1-amaç-ve-ilkeler)
2. [Kapsam](#2-kapsam)
3. [Giriş ve hesaplar](#3-giriş-ve-hesaplar)
4. [Roller ve yetkiler](#4-roller-ve-yetkiler)
5. [Ekranlar](#5-ekranlar)
6. [Veri modeli](#6-veri-modeli)
7. [Form oluşturucu](#7-form-oluşturucu)
8. [Akışlar](#8-akışlar)
9. [Güvenlik kuralları](#9-güvenlik-kuralları)
10. [Arayüz kuralları](#10-arayüz-kuralları)
11. [Teknik yapı](#11-teknik-yapı)
12. [Uygulama sırası](#12-uygulama-sırası)

---

## 1. Amaç ve ilkeler

- **Kod bilmeyen biri eğitim almadan kullanabilmeli.** Bir birim üyesi ilk kez açtığında duyuru yazıp onaya gönderebilmeli.
- **İhtiyaç kadar.** Panel dört işi iyi yapar: duyuru, etkinlik kayıt formu, yanıtlar, ekip sayfası. Yeni özellik ancak gerçek bir ihtiyaç doğunca eklenir.
- **Sitenin parçası gibi görünür.** Aynı renkler, yazı tipleri ve bileşenler (`tokens.css`).
- **Güvenliğin zor kısmı hazır araçlarda.** Giriş, oturum, 2FA, HTML temizleme ve dosya yükleme sınanmış kütüphanelerle yapılır. Kendimiz yazmayız.
- **Yayına giden her şeyi Yönetim Kurulu onaylar.** Onay, panele kendi hesabıyla girmiş bir Yönetim Kurulu üyesi tarafından verilir.
- **Kişisel veri en az düzeyde.** Formlarda yalnızca aydınlatma metni onayı zorunludur; hazır gelen diğer alanlar kaldırılabilir. Her yanıtın bir silinme tarihi vardır: aydınlatma metnindeki saklama süresi (şu an 10 yıl, K-29) dolunca yanıt silinir.

## 2. Kapsam

**İlk sürümde var:**

- Duyuru yazma, düzenleme, önizleme, onaya gönderme, yayımlama, yayından kaldırma
- Etkinlik duyurusu (yüz yüze / çevrim içi, tarih, yer, harita bağlantısı) ve etkinliğe bağlı (ya da bağımsız) kayıt formu
- Esnek form oluşturucu (§7)
- Herkese açık form sayfası, kontenjan ve kapanış tarihi
- Yanıtları tablo halinde görme, arama, CSV indirme
- Saklama süresi dolan yanıtların otomatik silinmesi
- Etkinlikten sonra katılımın işaretlenmesi (katıldı / katılmadı) ve sonraki formların yanıtlarında, aynı kişinin daha önce kayıt olup katılmadığının gösterilmesi (K-29)
- **Ekip sayfasının yönetimi:** dönem, danışman, yönetim, birimler, kişiler, fotoğraflar
- **Kaynakların yönetimi** (`/kaynaklar` sayfası): yayınlar, veri kümeleri ve araçlar; bağlantılar, isteğe bağlı PDF ve BibTeX; sitedeki sıra (K-36)
- **Blog** (`/blog` sayfası): makale özetleri ve teknik yazılar; kod blokları, makale künyesi, yazar adı, konular (K-40)
- Davetle hesap açma, dönemlik rol atama, 2FA
- İşlem kaydı (kim neyi ne zaman yaptı)

**İlk sürümde yok (bilinçli olarak):**

- Zamanlı yayın, sürüm geçmişi ve geri alma (işlem kaydı yeterli)
- Çok dilli içerik
- Formlarda dosya yükleme alanı (gerekirse sonra, `dosyalar` akışıyla)
- Koşullu sorular ("şunu seçerse bunu sor")
- Ödeme, bilet, girişte okutulan karekod (formun bağlantısını paylaşmak için karekod var, K-34)
- Proje başvuruları ve hakem süreci (ayrı uygulama: `basvurular`, ARCHITECTURE.md)
- Sürükle-bırak sayfa düzenleyici
- Üniversite hesabıyla tek oturum (SSO): üniversite öğrencilere kurumsal hesap veriyorsa sonradan eklenebilir

## 3. Giriş ve hesaplar

### Panele nereden girilir

- Adres: **`panel.<alan-adi>`** (ör. `panel.diyak.org.tr`). Sitenin alt bilgisinde bağlantısı yoktur, adres ekiplere iletilir.
- Panel internete açıktır, VPN gerekmez. Koruma hesap düzeyindedir: güçlü şifre + **zorunlu 2FA** + hatalı giriş kilidi + yeni cihazdan girişte e-posta uyarısı (§9).
- **Django Admin ve sunucuya SSH** ise yalnızca teknik sorumlular içindir ve VPN arkasındadır. Burada daha geniş yetki olduğu için daha sıkı kısıtlama uygulanır.

### Hesap nasıl açılır

1. Hesaplar **yalnızca davetle** açılır, kendi kendine kayıt yoktur.
2. Davet eden kişi (§4, "Rol atama") davet edilenin e-postasını ve rolünü girer. Mümkünse üniversite e-postası kullanılır.
3. Davet edilene 48 saat geçerli bir bağlantı gider. Kişi şifresini belirler ve **2FA'yı kurmadan panele giremez** (telefon uygulaması: Google Authenticator, Microsoft Authenticator, Aegis vb.).
4. 2FA cihazını kaybeden kişinin 2FA'sını teknik sorumlu sıfırlar. Bu işlem işlem kaydına düşer.

### İlk kurulum

İlk Başkan hesabını teknik sorumlu bir yönetim komutuyla açar (`manage.py ilk_yonetici`). Sonraki tüm hesapları Başkan veya Başkan Yardımcısı panelden davetle açar.

## 4. Roller ve yetkiler

| Rol | Kimdir | Kısaca |
| --- | --- | --- |
| **Yönetim Kurulu** | Seçilmiş Yönetim Kurulu üyeleri | Onaylar ve yayına alır, tüm formların yanıtlarını görür |
| **Editör** | Birim üyeleri (iletişim, medya, etkinlik, proje) | Duyuru, form ve ekip içeriği taslağı hazırlar |
| **Danışman** | Akademik danışman | Her şeyi görüntüler, işlem kaydını izler, değiştirmez |
| **Teknik sorumlu** | 1–2 kişi | Hesap ve sistem bakımı; içerik ve yanıtlara erişmez |

**Form sahibi** bir rol değil, form bazında verilen bir yetkidir: formu hazırlayan editör ve onun seçtiği kişiler o formun yanıtlarını görür.

### Rol atama ve dönem

- **Rolleri Başkan ve Başkan Yardımcısı atar.** Teknik sorumlu yalnızca Teknik rolünü ve ilk Başkan hesabını yönetir.
- Her rol atamasının bir **bitiş tarihi** vardır, varsayılan olarak dönem sonu (bir sonraki Olağan Genel Kurul). Tarih gelince rol kendiliğinden düşer.
- Bu sayede her dönem başında yeni Yönetim Kurulu rolleri yeniden dağıtır. Ayrılan kişilerin yetkisi unutulup açık kalmaz.
- Dönem bitişinden 14 gün önce Başkan'a "şu kişilerin rolleri sona eriyor" e-postası gider.
- Her atama ve kaldırma işlem kaydına yazılır (kim, kime, hangi rol, ne zamana kadar).

### Yetki tablosu

| İşlem | Editör | Yönetim Kurulu | Danışman | Teknik |
| --- | :-: | :-: | :-: | :-: |
| Duyuru taslağı oluştur / düzenle / onaya gönder | ✓ | ✓ | | |
| Duyuruyu yayımla / yayından kaldır | | ✓ | | |
| Hiç yayımlanmamış, formsuz kendi taslağını sil | ✓ | ✓ | | |
| Silme isteği gönder (yayımlanmış veya formlu duyuru / etkinlik) | ✓ | ✓ | | |
| Silme isteğini onayla / reddet, doğrudan sil | | Başkan, Başkan Yrd. | | |
| Etkinlik ve form taslağı oluştur / onaya gönder | ✓ | ✓ | | |
| Formu onaylayıp yanıtlara aç | | ✓ | | |
| Formu erken kapat | form sahibi | ✓ | | |
| Yanıtları görüntüle / CSV indir | form sahibi | ✓ (tümü) | ✓ (görüntüleme) | |
| Tek bir yanıtı sil (kişi talebiyle) | | ✓ | | |
| Aydınlatma metinlerini görüntüle | ✓ | ✓ | ✓ | |
| Aydınlatma metni sürümü aç / düzenle / sil | | ✓ | | |
| Ekip sayfası taslağı düzenle | ✓ | ✓ | | |
| Ekip sayfası değişikliğini yayımla | | ✓ | | |
| Kaynak taslağı oluştur / düzenle / onaya gönder | ✓ | ✓ | | |
| Kaynağı yayımla / yayındakini düzenle / yayından kaldır | | ✓ | | |
| Kaynakların sitedeki sırasını değiştir | sıralama isteği | ✓ (doğrudan veya isteği onaylayarak) | | |
| Kaynak silme | hiç yayımlanmamış kendi taslağı; diğerleri için istek | aynı; isteği onaylama Başkan, Başkan Yrd. | | |
| Blog yazısı oluştur / düzenle / onaya gönder | ✓ | ✓ | | |
| Blog yazısını yayımla / yayındakini düzenle / yayından kaldır | | ✓ | | |
| Blog yazısı silme | hiç yayımlanmamış kendi taslağı; diğerleri için istek | aynı; isteği onaylama Başkan, Başkan Yrd. | | |
| Kullanıcı davet et, rol ata/kaldır | | Başkan, Başkan Yrd. | | yalnızca ilk Başkan ve Teknik rolü |
| İşlem kaydını görüntüle | | ✓ | ✓ | ✓ |
| 2FA sıfırla, hesap kilidini aç | | | | ✓ |

Teknik sorumlu **yanıtları ve form içeriklerini göremez**. Django Admin'de de yanıt içerikleri gösterilmez (§9).

## 5. Ekranlar

Tüm ekranlar Türkçe.

| Ekran | İçerik | Kimler |
| --- | --- | --- |
| **Giriş** | E-posta + şifre, ardından 2FA kodu | Herkes |
| **Ana ekran** | **Onay bekleyenler** (Yönetim Kurulu için en üstte), taslaklarım, açık formlar ve doluluk oranları, son 7 günün yanıt sayıları | Herkes (yetkisine göre) |
| **Duyurular** | Liste: başlık, etiket, etkinlik tarihi, durum, son değişiklik. Filtre: durum, etiket, etkinlik zamanı (yaklaşan / geçmiş) | Editör, Yönetim Kurulu |
| **Duyuru düzenle** | Başlık, etiket, özet, metin editörü (alt yazılı metin içi görsel ve PDF bağlantısı), kapak görseli ve isteğe bağlı alt yazısı. Özet taslakta boş olabilir, onaya göndermek için gerekir. Etiket "Etkinlik" ise etkinlik bilgisi: biçim (yüz yüze / çevrim içi), başlangıç, bitiş, yer, harita bağlantısı (yalnızca yüz yüze). Etkinliklerin ayrı ekranı yoktur (K-31). **Canlı önizleme** (sitedeki gönderi sayfasının görünümü). Düğmeler: Kaydet · Onaya gönder · (Yönetim Kurulu) Yayımla | Editör, Yönetim Kurulu |
| **Formlar** | Liste: başlık, etkinlik, durum, yanıt / kontenjan, kapanış. Filtre: durum. Etkinlik duyurusunun sayfasında "Kayıt formu" bölümü ve **Kayıt formu ekle** düğmesi | Editör, Yönetim Kurulu, Danışman (görür) |
| **Form oluştur / düzenle** | Form ayarları (bağlı etkinlik, açılış, kapanış, kontenjan, kayıt usulü, birden çok yanıt, tekil alan, kayıt sonrası mesaj ve bağlantı, aydınlatma metni, saklama süresi, açık rıza, form sahipleri, kapak görseli, PDF ekleri) ve sorular (§7). Formun **canlı önizlemesi**. **Paylaş** kutusu: bağlantı, simgeli kopyalama düğmesi, karekod (PNG ve SVG) | Editör, Yönetim Kurulu |
| **Onay ekranı** | Onaya gönderilen duyuru, form veya ekip değişikliğinin tam görünümü; formlar için kontrol listesi; Onayla / Düzeltme iste (not ile) | Yönetim Kurulu |
| **Yanıtlar** | Formun yanıt tablosu, arama, CSV indir, tek yanıt silme, katılım işaretleme (katıldı / katılmadı). Daha önce kayıt olup katılmayan kişilerin yanında bilgi notu. Üstte: "Bu yanıtlar GG.AA.YYYY tarihinde otomatik silinecek" | Form sahibi, Yönetim Kurulu, Danışman |
| **Ekip** | Dönem; danışman; yönetim; birimler ve kişiler. Kişi: ad, görev, e-posta, fotoğraf, isteğe bağlı bağlantılar (Kaggle ve Hugging Face yalnızca danışmanda), **"yayın için yazılı onay alındı"** kutusu. Sıralama sürükleyerek. Değişiklikler onaya gönderilir | Editör, Yönetim Kurulu |
| **Aydınlatma metinleri** | Formlar ekranından açılır. Sürümler (yürürlükteki işaretli), yürürlük tarihi, saklama süresi, kullanan form ve yanıt sayısı. **Yeni sürüm** yürürlükteki metnin kopyasıyla başlar. Yanıt almış sürüm değiştirilemez, yeni sürüm açılır; saklama süresi onu kullanan formlarınkinden kısa olamaz; yalnızca hiçbir formun kullanmadığı sürüm silinir. Her değişiklik işlem kaydına yazılır | Görüntüleme: Editör, Yönetim Kurulu, Danışman; değiştirme: Yönetim Kurulu |
| **Kaynaklar** | Türe göre gruplu liste (Yayınlar, Veri kümeleri, Araçlar): başlık, durum, son değişiklik; durum süzgeci. **Sırayı düzenle** (tür başına, yalnızca yayındakiler). Kaynak düzenle: tür, başlık, bilgi satırı, bağlantılar, PDF, BibTeX ve sitedeki satırın **canlı önizlemesi** | Editör, Yönetim Kurulu, Danışman (görür) |
| **Blog** | Yazı listesi (başlık, konular, durum, son değişiklik; durum süzgeci). Yazı düzenle: başlık, özet, yazar, konular, makale künyesi, kapak, kod bloklu metin ve sitedeki sayfanın **canlı önizlemesi** | Editör, Yönetim Kurulu, Danışman (görür) |
| **Kullanıcılar** | Davet et, rol ata (bitiş tarihiyle), rolü kaldır, hesabı kapat; rolü yakında bitecekler listesi | Başkan, Başkan Yrd., Teknik (kısıtlı) |
| **İşlem kaydı** | Tarih, kişi, işlem, nesne. Filtrelenebilir | Yönetim Kurulu, Danışman, Teknik |
| **Yardım** | Kısa bilgi ve rolüne göre süzülmüş adım adım anlatımlar (`/yardim/<konu>/`), sahte veriyle alınmış ekran görüntüleri. Ekranların başlığında “Bu ekran nasıl kullanılır?” bağlantısı | Herkes |
| **Sorun bildir** | Sol menünün altında, her sayfada. Tek metin kutusu; sayfanın yolu (sorgusuz), kişi, saat ve tarayıcı eklenir. E-postayla etkin Teknik sorumlulara (ve ayarlıysa `SORUN_BILDIRIM_EPOSTASI`); metin veritabanında saklanmaz, işlem kaydına yalnızca olay yazılır; kişi başına saatte 5 | Herkes |
| **Hesabım** | Şifre değiştir, 2FA cihazları, son girişler | Herkes |

**Herkese açık sayfalar** (panel dışında, sitenin tasarımıyla):

- `/kayit/<slug>/`: Formun doldurulan sayfası. Giriş gerektirmez. Yalnızca onaylanmış (açık veya kapalı) form görünür; taslak ve onay bekleyen form 404 verir. Kapalıysa "Kayıtlar kapandı", açılış gelmediyse açılış tarihini söyler; kontenjan dolduysa yedek listeye alınacağını söyler ve düğme "Yedek listeye kaydol" olur. JavaScript kapalıyken de çalışır (ölçek numaralı düğmelere döner).
- `/kayit/<slug>/tamam/`: Gönderim sonrası pencere: kayıt sonrası mesaj, varsa bağlantı ve simgeli kopyalama düğmesi, yedek listedeyse bunu söyleyen not, birden çok yanıt kabul eden formda "Başka bir yanıt gönder".
- `/kayit/<slug>/belge/<id>/`: Formun PDF eki, her zaman indirme olarak.
- Gönderimden sonra tarayıcıya imzalı bir çerez bırakılır (yalnızca yanıt kimliği, 1 yıl). Tek yanıt kabul eden formda kişi yeniden geldiğinde form yerine aynı pencere görünür (K-34).

## 6. Veri modeli

Django uygulamaları: `accounts`, `duyurular`, `etkinlikler`, `formlar`, `ekip`, `kaynaklar`, `blog`, `denetim`. Ekranlar `panel` uygulamasında.

```
accounts.Kullanici            Django'nun AbstractUser'ı
  e-posta (giriş kimliği), ad, soyad

accounts.RolAtamasi
  kullanici, rol (yonetim_kurulu | editor | danisman | teknik)
  gorev_adi         ör. "Başkan", "Başkan Yardımcısı", "İletişim Birimi" (Başkan/Yrd. davet ve atama yetkisini belirler)
  baslangic, bitis  bitis geçince rol etkisizdir
  atayan, olusturma

accounts.Davet
  eposta, rol, gorev_adi, bitis, token (tek kullanımlık, 48 saat), davet_eden, kullanildi

duyurular.Duyuru
  baslik            str ≤ 140
  slug              benzersiz, otomatik (Türkçe karakterler sadeleştirilir)
  etiket            Etkinlik | Duyuru | Çağrı | Yayın
  ozet              str ≤ 300
  govde             temizlenmiş HTML (§9)
  kapak_gorseli     isteğe bağlı; yeniden kodlanır, EXIF silinir (en çok 1600 px genişlik)
  kapak_alt         kapak görselinin alt yazısı (görselin altında görünür), isteğe bağlı
                    metin içi görseller ve PDF'ler ayrı tabloda tutulmaz; govde'deki <img>/<a> adresleridir
  etkinlik          → etkinlikler.Etkinlik, isteğe bağlı
  durum             taslak | onay_bekliyor | yayinda | kaldirildi | iptal (K-32)
  yayin_tarihi      yayımlanınca dolar
  olusturan, onaylayan, onay_notu, olusturma, guncelleme

etkinlikler.Etkinlik           Ayrı ekranı yok; etkinlik etiketli duyurunun içinden düzenlenir (K-31)
  ad                duyurunun başlığı (kaydederken eşitlenir)
  baslangic (tarih-saat), bitis (isteğe bağlı), yer
  cevrim_ici        bool (ekranda "Biçim: yüz yüze / çevrim içi")
  harita_baglantisi yalnızca Google Haritalar, yalnızca yüz yüze etkinlikte
  iptal_tarihi      yanıtı olan etkinlik silinmez, iptal edilir (K-32)

duyurular.SilmeIstegi         Editörün silme isteği; Başkan veya Başkan Yrd. karar verir (K-32)
  duyuru, isteyen, gerekce, durum (bekliyor | onaylandi | reddedildi)
  karar_veren, karar_notu, olusturma, karar_tarihi
  Bir duyuru için aynı anda tek bekleyen istek olur

formlar.AydinlatmaMetni       Sürümlü: yanıt hangi metne onay verdiyse o kayıtlıdır
  baslik, metin, surum, yururluk_tarihi
  kaynak_adresi     resmî metnin bağlantısı, isteğe bağlı (ör. üniversitenin açık rıza sistemi)
  saklama_gun       bu metinle toplanan yanıtların saklanma süresi (ilk metin: 3650 gün = 10 yıl)

formlar.Form
  etkinlik          → Etkinlik, isteğe bağlı
  baslik, aciklama, slug
  durum             taslak | onay_bekliyor | acik | kapali | arsiv
  acilis, kapanis   tarih-saat, ikisi de isteğe bağlı (açılış boşsa onaylanınca açılır; kapanış boşsa elle
                    kapatılana kadar açık kalır; erken kapatılınca kapanış o an olur)
  kontenjan         int, boşsa sınırsız
  kayit_usulu       form türü: ilk_gelen (Kayıt) | basvuru (Başvuru) | anket (Anket / geri bildirim) (K-30, K-35)
                    son düğme türe göre sabittir: Kayıt ol / Başvur / Gönder; ankette kontenjan yoktur
  kapak_gorseli     isteğe bağlı (editör yükler)
  ekler             → FormEki (PDF), isteğe bağlı
  alanlar           JSON (§7 şeması), sayı sınırı yok
  tekil_alan        alan kimliği, isteğe bağlı (ör. "eposta"): aynı kişinin yanıtlarını tanır
  coklu_yanit       bool, varsayılan true: aynı kişiden birden çok yanıt kabul et (K-33)
  aydinlatma_metni  → AydinlatmaMetni (zorunlu)
  tesekkur_mesaji   kayıt sonrası mesaj (ör. "Üyelik kaydınızı yaptınız!"), düz metin ≤ 300
  tesekkur_baglantisi  kayıt sonrası bağlantı (ör. WhatsApp grubu), https, isteğe bağlı (K-34)
  acik_riza_gerekli bool ("açık rıza sor") + acik_riza_metni (kutunun yanındaki cümle)
  saklama_gun       int, zorunlu; varsayılan aydınlatma metnindeki süre (K-29), metindekinden uzun olamaz
  silinme_tarihi    hesaplanır: etkinlik bitişi (yoksa kapanış) + saklama_gun. Etkinliği ve kapanışı olmayan
                    formda (ör. üyelik kaydı) boştur; her yanıt kendi gönderiminden saklama_gun sonra silinir
  sahipler          → Kullanici (çoka çok)
  olusturan, onaylayan, onay_notu, zaman damgaları

formlar.Yanit
  form              → Form
  sira              formun kendi içindeki yanıt numarası (#1, #2…, geliş sırası); tablo ve CSV bu sıraya göre dizilir, silme onayında ve işlem kaydında görünür
  cevaplar          JSON {alan_id: değer}   (tüm alanlar, varsayılanlar dahil)
  tekil_deger       tekil_alan seçildiyse onun normalize edilmiş değeri
  tekil_kilit       form tek yanıt kabul ediyorsa tekil_deger'in kopyası; (form, tekil_kilit) benzersiz
  aydinlatma_surumu → AydinlatmaMetni (zorunlu)
  acik_riza         bool (form açık rıza soruyorsa kişinin işaretleyip işaretlemediği; isteğe bağlı, K-35)
  gonderim          tarih-saat
  durum             basvurdu | kabul | yedek | ret (K-30)
  katilim           bilinmiyor | katildi | katilmadi (etkinlikten sonra form sahibi veya Yönetim Kurulu işaretler)

ekip.Donem
  ad ("2026–2027"), baslangic, bitis, aktif

ekip.Grup                     Danışman, Yönetim, birimler
  donem, ad, sira

ekip.Kisi
  grup, ad, gorev ("Başkan", "Birim Sorumlusu", "Üye"…), eposta, foto, sira
  baglantilar       JSON {linkedin, github, orcid, scholar, …} (isteğe bağlı)
  yayin_onayi_tarihi  doluysa sitede görünür; boşsa görünmez
  kullanici         → Kullanici, isteğe bağlı (panel hesabıyla bağlantı)

ekip.Degisiklik               Ekip sayfası değişiklikleri onaydan geçer
  durum (taslak | onay_bekliyor | yayinda), olusturan, onaylayan, ozet

kaynaklar.Kaynak              /kaynaklar sayfasındaki bir satır (K-36)
  tur               yayin | veri_kumesi | arac
  baslik            düz metin ≤ 200
  slug              benzersiz, otomatik; API'de "id"
  bilgi             "bilgi satırı", düz metin ≤ 300 (sitede başlığın altındaki gri satır)
                    ör. Yayın: "Yazarlar · Konferans veya dergi, yıl"; diğerleri: "Açıklama · Boyut · Lisans"
  aciklama          isteğe bağlı birkaç cümlelik özet, düz metin ≤ 1500, paragraflar boş satırla;
                    yalnızca /kaynaklar sayfasında görünür, ana sayfada görünmez
  baglantilar       JSON [{ad, url}], en çok 6; url yalnızca https
  pdf, pdf_adi      isteğe bağlı PDF (editör yükler; formlardaki PDF kurallarıyla), bağlantıların başında görünür
  bibtex            isteğe bağlı düz metin ≤ 5000; "@" ile başlar, süslü parantezleri dengeli
  sira              tür içinde sitedeki sıra; yayımlanınca türün sonuna eklenir
  durum             taslak | onay_bekliyor | yayinda | kaldirildi
  yayin_tarihi, olusturan, onaylayan, onay_notu, olusturma, guncelleme

kaynaklar.SiraIstegi          Editörün sıralama isteği; Yönetim Kurulu onaylar veya reddeder
  tur, eski (yayındaki kaynak kimlikleri, istek anındaki sırayla), yeni (önerilen sıra)
  isteyen, durum (bekliyor | onaylandi | reddedildi | gecersiz), karar_veren, karar_notu, olusturma, karar_tarihi
  Bir tür için aynı anda tek bekleyen istek olur

kaynaklar.SilmeIstegi         duyurular.SilmeIstegi'nin aynısı, kaynak için (K-32 kuralları)

blog.Yazi                     /blog sayfasındaki bir yazı (K-40)
  baslik ≤ 160, slug (benzersiz, otomatik), ozet ≤ 300
  govde             nh3 ile temizlenmiş HTML; duyuru izin listesine ek olarak pre ve code
                    (code class yalnızca "language-<dil>", dil KOD_DILLERI listesinden)
  kapak_gorseli, kapak_alt   duyurudaki gibi
  yazar             isteğe bağlı düz metin ≤ 120; yalnızca kişinin onayıyla
  konular           JSON liste, en çok 5, her biri ≤ 30 karakter; tekrarlar (büyük/küçük harf) atılır
  makale_baslik, makale_yazarlar, makale_yer, makale_yil, makale_baglanti (yalnızca https)
                    özetlenen makalenin künyesi, isteğe bağlı; biri doluysa makale adı zorunlu
  durum             taslak | onay_bekliyor | yayinda | kaldirildi
  yayin_tarihi, olusturan, onaylayan, onay_notu, olusturma, guncelleme

blog.SilmeIstegi              duyurular.SilmeIstegi'nin aynısı, yazı için (K-32 kuralları)

denetim.IslemKaydi
  kullanici, eylem, nesne_turu, nesne_id, zaman, ayrinti (JSON, kişisel veri içermez)
```

IP adresi **saklanmaz**. Spam sınırlaması için gereken sayaçlar Redis'te kısa süreli tutulur.

## 7. Form oluşturucu

### Nasıl çalışır

"Form oluştur"a basıldığında form, sık kullanılan alanlar **hazır eklenmiş** olarak açılır. Editör bunları istediği gibi kaldırabilir, sırasını değiştirebilir, zorunlu/isteğe bağlı yapabilir ve sınırsız sayıda yeni alan ekleyebilir.

**Hazır gelen alanlar (kaldırılabilir):**

| Alan | Tür | Varsayılan |
| --- | --- | --- |
| Ad | kısa metin | zorunlu |
| Soyad | kısa metin | zorunlu |
| E-posta | e-posta | zorunlu, tekil alan |
| Bölüm | kısa metin | isteğe bağlı |
| Sınıf | tek seçim (Hazırlık, 1–4, Yüksek lisans, Doktora, Diğer). Mezun seçeneği yok: tüzüğe göre mezunlar üye olamaz | isteğe bağlı |

**Her formda bulunan, kaldırılamayan alanlar:**

| Alan | Kural |
| --- | --- |
| Aydınlatma metnini okudum ve anladım | **Her zaman zorunlu.** Formun sonunda; metnin tamamı ve resmî kaynağının bağlantısıyla birlikte. Kaldırılamaz, isteğe bağlı yapılamaz |
| Açık rıza | Yalnızca form ayarında "açık rıza sor" seçilirse görünür. Kutunun yanındaki cümleyi editör yazar (ör. fotoğraf paylaşım izni). **İsteğe bağlıdır:** rıza hizmetin ön şartı yapılamaz; işaretlemeyen de formu gönderir, sonuç yanıtta saklanır (K-35) |

### Alan türleri

| Tür | Kural |
| --- | --- |
| `kisa_metin` | ≤ 200 karakter. İsteğe bağlı biçim (`bicim`): `ogrenci_no` (yalnızca rakam, 5–15 hane) veya `telefon` (rakam, boşluk, `+`, `(`, `)`, `-`; 10–15 rakam) |
| `uzun_metin` | ≤ 2000 karakter |
| `eposta` | E-posta biçimi doğrulanır |
| `tek_secim` | 2–50 seçenek, her biri ≤ 150 karakter; düğmeler (radyo) halinde |
| `acilir_liste` | `tek_secim` ile aynı kurallar; açılır liste halinde gösterilir |
| `coklu_secim` | 2–50 seçenek, isteğe bağlı en fazla seçim sayısı |
| `tarih` | `kip`: `tarih` veya `tarih_saat`; isteğe bağlı en erken ve en geç değer |
| `olcek` | Tam sayı; başı ve sonu editör belirler (`en_az` 0–1, `en_cok` 2–10); isteğe bağlı iki uç etiketi (≤ 50). Formda fare, dokunma veya ok tuşlarıyla kaydırılan bir kaydırıcı olarak görünür; kişi dokunana kadar "seçilmedi" durumundadır (dokunulmamış ölçek ortadaki değeri göndermez). JavaScript kapalıyken numaralı düğmeler kullanılır |
| `onay` | Tek onay kutusu. İsteğe bağlı `ek`: formun PDF eklerinden biri; formda "etiket (belge adı, PDF)" olarak görünür, ör. "Etkinlik kurallarını okudum, kabul ediyorum (Kurallar, PDF)". Soruya bağlı PDF, sorudan ayrılmadan silinemez. PDF her zaman indirme olarak ve görünen adıyla verilir (ör. "Etkinlik kuralları.pdf") (K-35) |

Her alanın `id` (otomatik, değişmez), `tur`, `etiket` (≤ 200), `aciklama` (isteğe bağlı, ≤ 500), `zorunlu` ve isteğe bağlı `gorsel` (soru görseli) bilgisi vardır. **Alan sayısında sınır yoktur.** Tekil alan zorunlu bir `eposta` veya `kisa_metin` alanı olmalıdır.

- **"Diğer" seçeneği:** `tek_secim`, `acilir_liste` ve `coklu_secim` alanlarında `diger: true` ise sona "Diğer" eklenir; seçilince kısa bir metin kutusu (≤ 150) açılır ve doldurulması zorunlu olur.
- **Görseller ve ekler (yalnızca editör yükler):** Forma bir kapak görseli ve her soruya isteğe bağlı bir görsel eklenebilir; ekip fotoğraflarıyla aynı akıştan geçer (Pillow ile yeniden kodlanır, EXIF silinir; K-27). Forma PDF ekleri (ör. katılım koşulları) eklenebilir: yalnızca PDF, ≤ 10 MB, dosya türü içerikten doğrulanır, ziyaretçiye indirme olarak sunulur. **Katılımcılar dosya yükleyemez** (§2).

```json
{
  "surum": 1,
  "alanlar": [
    { "id": "ad", "tur": "kisa_metin", "etiket": "Ad", "zorunlu": true },
    { "id": "eposta", "tur": "eposta", "etiket": "E-posta", "zorunlu": true },
    { "id": "q7k2", "tur": "tek_secim", "etiket": "Dizüstü bilgisayar getirebilecek misiniz?",
      "zorunlu": true, "secenekler": ["Evet", "Hayır"] },
    { "id": "q9m4", "tur": "uzun_metin", "etiket": "Bu atölyeden beklentiniz nedir?",
      "zorunlu": false },
    { "id": "n3x8", "tur": "kisa_metin", "etiket": "Öğrenci numarası", "zorunlu": false,
      "bicim": "ogrenci_no" },
    { "id": "b2r5", "tur": "acilir_liste", "etiket": "Bölüm", "zorunlu": false,
      "secenekler": ["Bilgisayar Mühendisliği", "Yazılım Mühendisliği"], "diger": true },
    { "id": "t6k1", "tur": "olcek", "etiket": "Atölyeden ne kadar memnun kaldınız?",
      "zorunlu": true, "en_az": 1, "en_cok": 5, "etiket_en_az": "Hiç", "etiket_en_cok": "Çok" }
  ]
}
```

### Kurallar

- Form tanımı sunucuda bir şemaya göre doğrulanır. Şemaya uymayan tanım kaydedilemez.
- Yanıt doğrulaması form tanımından **sunucu tarafında** otomatik üretilir. Tarayıcıdaki doğrulama yalnızca kolaylıktır.
- Etiketler ve seçenekler düz metindir. HTML ve bağlantı girilemez, ekranda kaçışlanarak gösterilir.
- Formda `eposta` türünde alan yoksa tekil alan olarak başka bir alan (ör. öğrenci numarası) seçilir ya da hiç seçilmez.
- **Özel nitelikli veri ve gereksiz kimlik bilgisi istenmez:** TC kimlik no, sağlık, din, etnik köken, siyasi görüş, adres ve benzerleri. Bunlar için ayrı alan türü yoktur. Biri bunları metin alanıyla sormaya çalışırsa Yönetim Kurulu'nun onay kontrol listesi yakalar (§8).
- Yanıt gelmeye başladıktan sonra var olan alanlar silinemez ve türü değiştirilemez; yalnızca yeni alan eklenebilir ve etiketler düzeltilebilir. Böylece eski yanıtların anlamı bozulmaz.

## 8. Akışlar

### Onay ilkesi

Yayına giden her şey (duyuru, form, ekip sayfası değişikliği) **Yönetim Kurulu onayından** geçer:

- Onay, Yönetim Kurulu üyesinin panele **kendi hesabıyla, 2FA ile girip** onay ekranında "Onayla"ya basmasıyla verilir. E-postadaki bir bağlantıya tıklayarak onay verilemez.
- Onaya gönderilen işler Yönetim Kurulu üyelerine **akşam özetiyle** bildirilir (her gün `OZET_SAATI`, varsayılan 18:00; K-49): kişi başına tek e-posta, yalnızca son 24 saatte bekleyen hale gelen işler varsa. Özet o anki duruma bakar: geri çekilen iş girmez, kişinin kendi gönderdiği iş kendisine bildirilmez; önceki günlerden kalanlar yalnızca sayı olarak eklenir. E-postada yalnızca tür, başlık ve panel bağlantısı bulunur, içerik yoktur.
- Tek bir Yönetim Kurulu üyesinin onayı yeterlidir.
- Yönetim Kurulu üyesi kendi hazırladığı içeriği de onaylayabilir. Bu durum işlem kaydında "kendi içeriğini onayladı" olarak görünür.
- "Düzeltme iste" denirse içerik not ile birlikte taslağa döner; hazırlayan kişi bunu akşam özetinde öğrenir (o saate kadar yeniden gönderdiyse bildirim gitmez). Not e-postaya girmez, panelde görünür.
- **Geri çekme:** Hazırlayan (veya bir Yönetim Kurulu üyesi), onay bekleyen içeriği sayfanın başındaki **Geri çek ve düzenle** ile taslağa döndürür, düzenler ve yeniden gönderir. Onay bekleyen içerik doğrudan düzenlenmez.
- **Okunan hal onaylanır:** Onay ekranı, okunan halin sürümünü (son değişiklik zamanı) taşır. Yönetim Kurulu üyesi okurken içerik geri çekilir veya değişirse onay reddedilir, sayfa güncel haliyle yeniden açılır ve "siz okurken değişti" uyarısı gösterilir.

### Duyuru

```
Editör: taslak ──▶ onaya gönder ──▶ Yönetim Kurulu: onayla (yayımla) ──▶ site yeniden derlenir (1–2 dk)
                         ▲                         │
                         └──── düzeltme iste ◀─────┘
```

- Yayımlanan duyuru Django API'den (`/api/duyurular/`) okunur. Astro sitesi bu API'yi derleme sırasında çeker.
- Yayımla veya yayından kaldır işlemi Cloudflare Pages'in **deploy hook**'unu tetikler. Art arda gelen tetiklemeler 1 dakikalık pencerede birleştirilir.

### Etkinlik kayıt formu

```
Editör: form taslağı ──▶ onaya gönder ──▶ Yönetim Kurulu: kontrol listesi + onayla ──▶ açık
   ──▶ yanıtlar ──▶ kapanış tarihi veya kontenjan dolunca otomatik kapalı
   ──▶ silinme tarihinde yanıtlar otomatik silinir ──▶ arşiv
```

**Onay kontrol listesi** (onay ekranında işaretlenir; hepsi işaretlenmeden "Onayla" düğmesi açılmaz):

- [ ] İstenen bilgiler etkinlik için gerçekten gerekli mi? Gereksiz kişisel veri isteniyor mu?
- [ ] Özel nitelikli veri (sağlık, din, TC no vb.) soruluyor mu? Soruluyorsa form onaylanmaz.
- [ ] Aydınlatma metni doğru ve güncel mi?
- [ ] Saklama süresi makul mü?
- [ ] Form sahipleri doğru kişiler mi?

**Gönderim:**

- **Aynı kişinin yeni yanıtı (K-33):** Form ayarı "aynı kişiden birden çok yanıt kabul et" varsayılan olarak açıktır; yanlış dolduran kişi formu yeniden gönderebilir ve onay sayfasında "başka bir yanıt gönder" bağlantısı bulunur. Aynı kişi tekil alanla (varsayılan: e-posta) tanınır; yanıt tablosunda yanıtları birlikte görünür ve **kontenjanda tek kişi sayılır, en son yanıtı geçerlidir**. Ayar kapatılırsa aynı değerle ikinci gönderim engellenir: "Bu e-postayla zaten kayıt olunmuş". Yanıt geldikten sonra bu ayar ve tekil alan değiştirilemez.
- Kontenjan ve kapanış kontrolü gönderim anında veritabanı kilidiyle yapılır, son yerde yarış durumu olmaz.
- **Form türü (K-30, K-35), form ayarında seçilir:**
  - **İlk gelen:** kontenjan dolana kadar gelen kayıtlar `kabul` olur. Kontenjan dolunca form kapanmaz; yeni kayıtlar `yedek` olur ve kişiye "yedek listedesiniz" denir. Form sahibi yedekten kabule alabilir.
  - **Başvuru:** kontenjandan bağımsız başvuru alınır (`basvurdu`). Kapanıştan sonra form sahibi veya Yönetim Kurulu her başvuruyu `kabul`, `yedek` veya `ret` olarak işaretler; seçimde önceki katılmama notu (§8 Katılım) görünür. Sonuç kişilere panel dışından (topluluğun kendi kanallarından) bildirilir.
  - **Anket / geri bildirim:** kontenjan, yedek liste ve seçim yoktur; son düğme "Gönder" olur. Etkinliğe bağlansa bile sitede duyurunun altında düğme çıkarmaz (ör. etkinlik sonrası memnuniyet anketi).
- **Gönderene otomatik e-posta gitmez** (kullanıcı kararı, 2026-11-29). Kişi kayıt sonrası mesajı ve bağlantıyı gönderimden sonraki pencerede görür.

**Ziyaretçinin forma ulaşması (K-34):**

- Etkinliğe bağlı form açıkken sitede etkinlik duyurusunun altında düğme çıkar: ilk gelen usulünde "Kayıt ol" (kontenjan dolunca "Yedek listeye kaydol"), başvuru usulünde "Başvur". Düğme `/api/duyurular/` içindeki `etkinlik.kayit` bilgisinden gelir.
- Her formun panelinde **Paylaş** kutusu bulunur: bağlantı (`KAYIT_ADRESI/kayit/<adres>/`, ör. `form.<alan-adi>`; K-42), kopyalama düğmesi ve karekod (PNG ekran için, SVG baskı için). Etkinliğe bağlı olmayan formlar (üyelik kaydı, anket) yalnızca bu yolla paylaşılır.
- **Kayıt sonrası:** gönderimden sonra formun mesajı ve varsa bağlantısı (ör. WhatsApp grubu) yalnızca simgeli bir kopyalama düğmesiyle gösterilir. Form tek yanıt kabul ediyorsa tarayıcı imzalı bir çerezle hatırlanır; kişi formu yeniden açarsa form yerine aynı mesaj ve bağlantı görünür. Çerez kişisel veri taşımaz (yalnızca formun ve yanıtın kimliği, imzalı).

### Ekip sayfası

Editör kişileri ekler, düzenler veya sıralar ve değişikliği onaya gönderir. Yönetim Kurulu onaylayınca site yeniden derlenir. "Yayın için yazılı onay alındı" kutusu işaretli olmayan kişi sitede görünmez. Yeni dönem başlarken önceki dönem kopyalanıp düzenlenebilir.

### Kaynaklar (K-36)

- Kaynak duyuruyla aynı onay akışından geçer: taslak → onaya gönder → Yönetim Kurulu onaylar (yayımlar). Yayındaki kaynağı yalnızca Yönetim Kurulu düzenler; düzenleme işlem kaydına düşer. Yayından kaldırılan kaynak düzenlenince taslağa döner.
- **Sıra** yalnızca yayındaki kaynaklar için anlamlıdır; yeni yayımlanan kaynak türünün sonuna eklenir. Yönetim Kurulu "Sırayı düzenle" ekranında sırayı doğrudan kaydeder. Editör aynı ekranda **sıralama isteği** gönderir; Yönetim Kurulu akşam özetinde öğrenir (yalnızca tür ve bağlantı). İstek ekranında eski ve yeni sıra yan yana görünür; Yönetim Kurulu onaylar veya not yazarak reddeder. İstek beklerken o türün yayındaki listesi veya sırası değişirse istek **geçersiz** olur ve onaylanamaz; yeniden hazırlanır.
- **Silme** duyurulardaki kurallarla (K-32): hiç yayımlanmamış kendi taslağını hazırlayan (Yönetim Kurulu her taslağı) doğrudan siler; diğerleri için silme isteği gönderilir, Başkan veya Başkan Yardımcısı karar verir.
- PDF formlardaki PDF ekleriyle aynı kurallardan geçer ve yalnızca indirme olarak sunulur; yalnızca yayındaki kaynağın PDF'i herkese açıktır.
- Sitede gösterim: `/api/kaynaklar/` yalnızca yayındaki kaynakları, sitenin şemasıyla (`id`, `sira`, `tur`, `baslik`, `alt`, `aciklama`, `baglantilar`, `bibtex`) döndürür.

### Blog (K-40)

- Yazı duyuruyla aynı onay akışından ve silme kurallarından (K-32) geçer. Metin içi görseller ve PDF'ler duyurularla aynı yere yüklenir.
- Editörde *Kod* (satır içi) ve *Kod bloğu* düğmeleri vardır; kod bloğunun dili araç çubuğundaki listeden seçilir. Kod HTML olarak kaçışlı saklanır; site derlenirken renklendirilir ve her bloğa dil adı ile *Kopyala* düğmesi eklenir. Kod çalıştırılmaz.
- Yazar adı sitede görünür; ekip sayfasındaki gibi kişinin onayıyla yazılır (KVKK). Onay ekranı bunu hatırlatır.
- Sitede gösterim: `/api/blog/` yalnızca yayındaki yazıları (`slug`, `baslik`, `ozet`, `govde`, `kapak`, `yayin_tarihi`, `yazar`, `konular`, `makale`) döndürür.

### Katılım (K-29)

Etkinlikten sonra form sahibi veya Yönetim Kurulu, yanıt tablosunda her kayıt için **katıldı** veya **katılmadı** işaretler. Kontenjanlı sonraki etkinliklerde öncelik belirlemek için, yeni bir formun yanıt tablosunda, **tekil alanı** (ör. e-posta, öğrenci numarası) daha önceki bir formda "katılmadı" işaretli bir yanıtla eşleşen kişilerin yanında "Daha önce N etkinliğe kayıt olup katılmadı" notu görünür.

- Eşleştirme yalnızca normalize edilmiş tekil değerle yapılır; tekil alanı olmayan formlarda not çıkmaz.
- Not yalnızca o formun yanıtlarını görmeye yetkili kişilere görünür; kayıt olan kişiye, herkese açık sayfaya, CSV'ye ve API'ye çıkmaz.
- Saklama süresi dolup silinen yanıtlar hesaba katılmaz.
- Not bir öneridir; kimse otomatik olarak reddedilmez. Seçimi form sahibi ve Yönetim Kurulu yapar.

### Silme (K-32)

Yanlışlıkla tek tıkla hiçbir şey silinmez:

- Editör ve Yönetim Kurulu yalnızca **hiç yayımlanmamış ve kayıt formu olmayan** kendi taslağını (Yönetim Kurulu her taslağı) doğrudan siler.
- Diğer her durumda (yayımlanmış duyuru, formu olan etkinlik) **silme isteği** gönderilir: gerekçe yazılır, Başkan ve Başkan Yardımcısı akşam özetinde öğrenir (yalnızca başlık ve bağlantı). Biri onaylar veya not yazarak reddeder; isteyene hemen e-posta gider.
- Başkan ve Başkan Yardımcısı doğrudan silebilir. Her silmede önce **onay penceresi** çıkar ve neyin silineceğini söyler ("duyuru, etkinlik ve bağlı N kayıt formu silinecek").
- **Kayıt yanıtı alınmış etkinlik silinmez, iptal edilir:** duyuru `iptal` olur ve sitede görünmez, yanıtı olan formlar kapanır, yanıtsız formlar silinir. Yanıtlar saklama süresi sonunda gece göreviyle silinir. İptal edilen duyuru düzenlenmez.
- Silme, iptal, istek ve ret işlem kaydına yazılır.

### Kişi verilerinin silinmesini isterse

Yönetim Kurulu ilgili yanıtı panelden siler. Silme işlemi işlem kaydına yazılır (kimin yanıtı olduğu değil, yalnızca yanıt kimliği). Yedeklerden de saklama süresi sonunda kendiliğinden silinir (OPERASYON.md).

### Gece görevleri

- Kapanış tarihi geçen formları kapat.
- Silinme tarihi geçen formların yanıtlarını sil, formu arşivle (saklama süresi aydınlatma metnindeki süre, şu an 10 yıl).
- Bitiş tarihi geçen rol atamalarını etkisizleştir; 14 gün içinde bitecekler için Başkan'a e-posta gönder (kotada en düşük öncelik).
- 1 yıldan eski işlem kayıtlarını sil.
- Hiçbir kayıtta geçmeyen ve 7 günden eski yüklenmiş dosyaları (editöre yüklenip metinden çıkarılan görsel, değiştirilen kapak veya fotoğraf, silinen kaydın PDF'i) `media/_silinenler/`'e taşı; orada 30 günü dolduranları kalıcı sil. Dosyaların yarısından fazlası kullanılmıyor görünürse dokunma, hata yaz. Elle bakmak için `manage.py kullanilmayan_dosyalar`; eski yedekten dönen kaydın dosyasını yerine koymak için `manage.py silinen_dosyalari_geri_al` (OPERASYON.md §9-E).
- `EPOSTA_KREDI_HATIRLATMA` günü geldiyse Teknik sorumlulara bir kez "e-posta kredisi alın" e-postası gönder (K-49).
- Canlıda Compose'taki `gece` servisi her gün `GECE_SAATI`'nde (varsayılan 03:30) çalıştırır; `GECE_IZLEME_ADRESI` verilmişse izleme servisine başarılı veya başarısız sinyali gönderir. Aynı servis akşam özetini `OZET_SAATI`'nde (varsayılan 18:00) gönderir; özetin hatası gece izlemesini etkilemez, günlüğe yazılır.

### E-posta kotası (K-49)

SMTP sağlayıcısının sınırları `.env`'den okunur (`EPOSTA_GUNLUK_SINIR`, `EPOSTA_AYLIK_SINIR`, `EPOSTA_KREDI` ve `EPOSTA_KREDI_TARIHI`); boş bırakılan sınır uygulanmaz. Sağlayıcı krediyi **alıcı başına** düşer; panel de gönderilen her e-postayı alıcı sayısı kadar günlük sayaca (`panel.EpostaSayaci`) yazar. Sınır dolmaya yaklaştıkça önce düşük öncelikliler durur:

| Öncelik | E-postalar | Gider |
|---|---|---|
| 1 Kritik | davet, şifre belirleme bağlantısı, yeni cihaz uyarısı, şifreniz değiştirildi, kredi uyarıları | sınırın %100'üne kadar |
| 2 Önemli | sorun bildirimi | %90'a kadar |
| 3 Bildirim | akşam özeti, silme kararı, sıralama isteğinin reddi | %70'e kadar |
| 4 Düşük | rol bitiş hatırlatması | %50'ye kadar |

Gönderilmeyen e-posta işlem kaydına `eposta_atlandi` olarak yazılır (konu, alıcı sayısı, öncelik, sınır; alıcı adresi yazılmaz). Kredinin %60'ı kullanılınca Teknik sorumlulara bir kez uyarı gider. Teknik sorumlu kullanımı ana ekranda görür. Ziyaretçiye (form dolduran kişiye) e-posta gitmez; kotayı yalnızca panel kullanıcıları tüketir.

## 9. Güvenlik kuralları

Bu kurallar zorunludur. Gevşetmek için önce kullanıcıya sorulur.

**Erişim**
- Panel internete açıktır; Django Admin ve SSH yalnızca VPN üzerinden erişilir.
- Tüm panel kullanıcılarında **2FA zorunlu** (`django-otp`, TOTP). 2FA kurmayan kullanıcı panelde hiçbir ekranı göremez.
- Hatalı giriş kilidi: `django-axes` (ör. 5 hatalı denemede 30 dakika).
- Yeni bir cihaz veya tarayıcıdan giriş yapıldığında kullanıcıya e-posta uyarısı gider.
- Oturum 8 saatte veya 1 saat hareketsizlikte sona erer. Çerezler `Secure`, `HttpOnly`, `SameSite=Lax`.
- Şifre en az 12 karakter, Django'nun şifre doğrulayıcıları açık (yaygın şifre listesi dahil).
- Hesaplar davetle açılır. Kendi kendine kayıt olunamaz. Davet bağlantısı tek kullanımlık ve 48 saat geçerli.
- Herkese açık "şifremi unuttum" yoktur. Şifresini unutan kişiye teknik sorumlu, Kullanıcılar ekranından e-postayla **şifre belirleme bağlantısı** gönderir (K-47): tek kullanımlık, 48 saat geçerli, yalnızca başka ve açık bir hesap için. Şifreyi yalnızca kişi belirler; teknik sorumlu şifreyi görmez veya koymaz. 2FA'ya dokunulmaz. Yeni bağlantı eskisini geçersiz kılar; şifre belirlenince kişinin açık oturumları düşer ve hatalı giriş kilidi kalkar. Bağlantı ve şifre belirleme işlem kaydına yazılır. Davet ve şifre bağlantılarının anahtarı sunucu kayıtlarında gizlenir.
- Rol atamalarının bitiş tarihi vardır; süresi dolan rol hiçbir yetki vermez.

**Yetki**
- Her görünümde yetki **nesne düzeyinde** kontrol edilir: form sahibi, URL'yi değiştirerek başka formun yanıtlarını göremez.
- **Her görünüm için yetkisiz erişim testi yazılır** (giriş yapmamış, yanlış rol, süresi dolmuş rol, başka formun sahibi). Test yoksa iş bitmiş sayılmaz.
- Onay işlemleri yalnızca POST ile, CSRF korumalı ve geçerli bir Yönetim Kurulu rolüyle yapılabilir.
- Django Admin yalnızca teknik sorumlulara açık. `Yanit` modeli Admin'e kaydedilmez veya içerik alanları gizlenir.

**Girdi ve çıktı**
- Duyuru metni editörden HTML olarak gelir ve **kaydedilmeden önce** `nh3` ile izin listesine göre temizlenir. İzin listesi: `p, br, h2, h3, strong, em, a[href], ul, ol, li, blockquote, img[src, alt], figure, figcaption`. Bağlantılar `rel="noopener noreferrer"` alır; `https:`, `mailto:` veya panelden yüklenmiş duyuru PDF'inin adresine (`/medya/duyurular/belgeler/<32 hex>.pdf`) izin verilir. **Görsel (`img`) yalnızca panelden yüklenip sunucuda yeniden kodlanmış duyuru görselinin adresini gösterebilir** (`/medya/duyurular/gorseller/<32 hex>.jpg`); dış adresli, `data:` veya başka yoldaki görsel tamamen atılır (K-37). Görselin isteğe bağlı **alt yazısı** ekranda görünür: `<figure><img alt=""><figcaption>…</figcaption></figure>` (ekran okuyucu iki kez okumasın diye `alt` boştur).
- Form etiketleri ve yanıtlar her zaman kaçışlanarak gösterilir. Hiçbir yerde `|safe` / `mark_safe` kullanılmaz (temizlenmiş duyuru gövdesi hariç).
- **CSV dışa aktarımı:** `=`, `+`, `-`, `@`, tab veya satır başı ile başlayan hücrelerin başına `'` eklenir (Excel formül enjeksiyonu). Dosya UTF-8 BOM ile ve noktalı virgülle ayrılarak yazılır ki Türkçe Excel'de doğru açılsın. Katılmama notu CSV'ye girmez. Yanıt sayfaları ve CSV tarayıcı önbelleğine alınmaz.
- Görseller (duyuru kapağı ve metin içi görselleri, ekip fotoğrafları) güvenli yükleme akışıyla gelir (ARCHITECTURE.md). Sunucuda yeniden boyutlandırılır ve EXIF bilgisi silinir. Sınırlar: en fazla 10 MB, 25 megapiksel (WebP'de 12); sunucu aynı anda tek görsel işler (K-46, `apps/gorsel.py`).
- PDF'ler (form eki, duyuru metnindeki PDF, kaynak PDF'i) içerikten doğrulanır, betik içerenler reddedilir ve yalnızca indirme olarak sunulur. Kaynak PDF'i yalnızca kaynak yayındayken herkese açıktır; duyuru metnindeki PDF, metin içi görseller gibi tahmin edilemez adresle sunulur.

**Herkese açık formlar**
- Spam koruması: gizli tuzak alan; imzalı sayfa açılış zamanı (3 saniyeden hızlı veya imzasız gönderim reddedilir); aynı IP'den aynı forma 10 dakikada en fazla 300 gönderim (`KAYIT_IP_SINIRI`, `KAYIT_IP_PENCERESI` ile ayarlanır; kampüs ve yurt ağlarında çok kişi aynı IP'yi paylaştığı için yüksektir ve yalnızca kaba saldırıya karşıdır). Sayaç Valkey'de IP'nin tuzlu özetiyle tutulur, IP veritabanına yazılmaz; sayaca ulaşılamazsa kayıt yine alınır). Bota hata gösterilmez, başarı sayfası gösterilir, hiçbir şey kaydedilmez.
- CSRF koruması açık.
- Hata mesajları başka formlar veya kişiler hakkında bilgi vermez.

**İz ve kayıt**
- `IslemKaydi`'na yazılan eylemler: giriş, başarısız giriş, yeni cihazdan giriş, davet, rol atama/kaldırma, 2FA sıfırlama, onaya gönderme, onaylama, düzeltme isteme, yayımlama/kaldırma, form açma/kapama, **yanıtları görüntüleme**, **CSV indirme**, yanıt silme.
- Loglara ve Sentry'ye kişisel veri gitmez (`send_default_pii=False`, form verisi loglanmaz).

## 10. Arayüz kuralları

- Renk, yazı tipi ve boşluklar sitenin `tokens.css` dosyasından gelir (DESIGN.md). Panel için yeni renk eklenmez. Durum bilgisi (taslak, onay bekliyor, yayında, kapalı) mevcut lacivert ve gri tonlarla, etiket (chip) biçiminde gösterilir.
- **Düzen:** Solda dar bir menü (Ana ekran, Duyurular, Formlar, Ekip, Kullanıcılar, İşlem kaydı), sağda içerik. 900px altında menü üstte açılır bir menüye dönüşür. Editörler ve Yönetim Kurulu telefondan da duyuru yazıp onay verebilmeli.
- **Form oluşturucu:** Alanlar alt alta kartlar halinde; her kartta tür, etiket, zorunlu anahtarı, yukarı/aşağı ve sil. Sona "Alan ekle". Sağda/altta formun canlı önizlemesi. Kaldırılamayan aydınlatma alanı kilit simgesiyle gösterilir.
- **Tablolar:** Satır çizgileri, kart yok (sitenin liste diliyle aynı). Dar ekranda yatay kaydırma kutusu içinde.
- **Metinler:** Düğmeler ne olacağını söyler: "Onaya gönder", "Onayla ve yayımla", "Formu kapat". Hata mesajları neyin yanlış olduğunu ve nasıl düzeltileceğini söyler.
- **Geri dönüşsüz işlemler** (yayından kaldırma, yanıt silme, formu kapatma, rol kaldırma) sayfa içinde bir onay adımı ister. Tarayıcının `confirm()` penceresi kullanılmaz.
- **Boş durumlar:** "Henüz duyuru yok. İlk duyuruyu yazmak için Yeni duyuru'ya basın." gibi yol gösterir.
- Erişilebilirlik kuralları sitedekiyle aynı: etiketli form alanları, klavye ile kullanım, görünür odak, 4.5:1 kontrast.

## 11. Teknik yapı

- **Sunucu tarafında şablonlar:** Panel ve herkese açık form sayfaları Django şablonlarıyla üretilir. Etkileşim (önizleme, alan ekleme/sıralama) için küçük JavaScript veya htmx kullanılır. Ayrı bir React/SPA uygulaması kurulmaz. Metin editörü bileşeni bu kuralın tek istisnasıdır.
- **Ortak stil:** `frontend/src/styles/tokens.css` tek kaynaktır. Backend derlenirken bu dosya backend'in statik dosyalarına kopyalanır. Panel için ek stiller `backend/panel/static/panel/panel.css` içinde, yalnızca bu değişkenleri kullanır.
- **Metin editörü:** Tiptap (K-26; kaynağı `backend/editor/`). Araç çubuğu §9'daki izin listesiyle sınırlı tutulur: kalın, italik, başlık (h2/h3), liste, alıntı, bağlantı; duyurularda görsel ve PDF (K-37), blogda kod bloğu (K-40).
- **Önizleme:** Duyurunun panel içindeki önizlemesi, sitedeki gönderi sayfasının HTML yapısını ve sınıflarını kullanan bir şablonla gösterilir. Site tasarımı değiştikçe bu şablon da güncellenir.
- **Site ile bağlantı (K-38):** Astro, derleme sırasında `DIYAK_API` ortam değişkenindeki adresin `/api/duyurular/`, `/api/ekip/`, `/api/kaynaklar/` ve `/api/blog/` uç noktalarından yayımlanmış içeriği çeker (etkinlik bilgisi duyurunun içindedir). Görseller ve PDF'ler derlemede sitenin `/medya/` klasörüne kopyalanır; site çalışırken panel sunucusuna bağlı değildir. API'ye ulaşılamazsa o bölüm dosyalardan derlenir; canlı derlemede `DIYAK_API_ZORUNLU=1` ile derleme durur. Bu uç noktalar yalnızca yayımlanmış içeriği döndürür; ekip uç noktası yalnızca yayın onayı olan kişileri ve sitede görünmesi gereken alanları içerir. Gündem gönderisindeki "Kayıt ol" düğmesi `/kayit/<slug>/` sayfasına gider.
- **Repodaki dosyalar:** `frontend/src/content/` ve `frontend/src/data/` altındaki gündem, blog, ekip ve kaynak dosyaları yalnızca yer tutucu örneklerdir; panele aktarılmadı ve aktarılmayacak (gerçek içerik ilk kez panelden girilir). Dosyalar yalnızca API olmadan derlemede kullanılır.

## 12. Uygulama sırası

Aşamaların hepsi tamamlandı (A1–A6, Kaynaklar, Blog). Bu bölüm her aşamanın kabul ölçütlerinin kaydı olarak durur; bir özellik değiştirilirken ilgili ölçüt hâlâ sağlanmalı.

**A1: Temel ve hesaplar**
- `accounts` (davet, rol atamaları ve bitiş tarihleri), 2FA zorunluluğu, giriş kilidi, yeni cihaz uyarısı, `denetim`, `ilk_yonetici` komutu, panelin iskeleti ve menüsü, Kullanıcılar ekranı.
- *Kabul:* 2FA'sız kullanıcı hiçbir panel sayfasını açamıyor. 5 hatalı girişte kilit devreye giriyor. Süresi dolmuş rol hiçbir yetki vermiyor. Yalnızca Başkan ve Başkan Yardımcısı davet ve rol atama yapabiliyor. Giriş, davet ve rol değişiklikleri işlem kaydına düşüyor. Yetkisiz erişim testleri geçiyor.

**A2: Onay altyapısı ve duyurular**
- Ortak onay akışı (onaya gönder, onayla, düzeltme iste, e-posta bildirimleri), `duyurular`, metin editörü + `nh3`, önizleme, `/api/duyurular/`, deploy hook, Astro'nun API'den beslenmesi, Markdown'dan aktarım.
- *Kabul:* Editör yayımlayamıyor, Yönetim Kurulu yayımlayabiliyor. E-postadaki bağlantı onay vermiyor, yalnızca panele götürüyor. `<script>` içeren metin temizlenerek kaydediliyor. Yayımlanan duyuru 2 dakika içinde sitede görünüyor. API taslakları döndürmüyor.

**A3: Ekip sayfası**
- `ekip` modelleri, Ekip ekranı, fotoğraf yükleme, onay akışı, `/api/ekip/`, Astro ekip sayfasının API'den beslenmesi, `ekip.json`'dan aktarım.
- *Kabul:* Yayın onayı olmayan kişi API'de ve sitede görünmüyor. Değişiklik onaylanmadan sitede görünmüyor. Fotoğrafların EXIF bilgisi siliniyor.

**A4: Etkinlikler ve formlar**
- `etkinlikler`, `formlar` (hazır alanlar, alan türleri, şema doğrulaması, onay kontrol listesi), herkese açık form sayfası, kontenjan ve kapanış, spam koruması.
- *Kabul:* Aydınlatma metni onayı kaldırılamıyor ve işaretlenmeden form gönderilemiyor. Şemaya uymayan form kaydedilemiyor. Kontenjan aşılamıyor (eşzamanlı gönderim testiyle). Tekil alanla ikinci kayıt engelleniyor. Kapanış tarihinden sonra gönderim kabul edilmiyor. Yanıt geldikten sonra alan silinemiyor.

**A5: Yanıtlar ve saklama**
- Yanıt tablosu, arama, CSV indirme (formül enjeksiyonu korumalı), tek yanıt silme, katılım işaretleme ve önceki katılmama notu, gece görevleri.
- *Kabul:* Form sahibi başka formun yanıtlarını göremiyor (test). Görüntüleme ve indirme işlem kaydına düşüyor. `=HYPERLINK(...)` içeren yanıt CSV'de etkisizleşiyor. Silinme tarihi geçen yanıtlar gece görevinde siliniyor. Katılmama notu yalnızca tekil değeri eşleşen yanıtlarda ve yalnızca yanıtları görmeye yetkili kişilere görünüyor; CSV'ye ve API'ye çıkmıyor.

**Kaynaklar (A5'ten sonra eklendi, K-36)**
- `kaynaklar` modelleri, Kaynaklar ekranı, onay akışı, sıralama ve silme istekleri, PDF, `/api/kaynaklar/`.
- *Kabul:* Editör yayımlayamıyor ve sırayı doğrudan değiştiremiyor. API taslakları ve yayında olmayan kaynağın PDF'ini vermiyor. `javascript:` veya `http:` bağlantısı kaydedilemiyor. Beklerken liste değişen sıralama isteği onaylanamıyor.

**Blog (A6'dan sonra eklendi, K-40)**
- `blog` modelleri, Blog ekranı, onay akışı, silme istekleri, kod bloklu editör, `/api/blog/`.
- *Kabul:* Editör yayımlayamıyor. Kod bloğundaki HTML kaçışlı kalıyor; izin listesi dışındaki sınıf atılıyor. Duyurularda kod bloğu yok. API taslakları ve panel içi bilgileri vermiyor.

**A6: Cilalama**
- Ana ekran özetleri, boş durumlar, telefon görünümü, erişilebilirlik kontrolü, kullanım rehberinin (`docs/PANEL-KULLANIM.md`, A1'den beri her aşamada güncellenir) panel içinde Yardım sayfası olarak gösterilmesi.
