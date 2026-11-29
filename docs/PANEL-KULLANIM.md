# DİYAK Yönetim Paneli Kullanım Rehberi

Bu rehber paneli kullanacak Yönetim Kurulu üyeleri, birim editörleri, akademik danışman ve teknik sorumlular içindir. Kod bilmeniz gerekmez.

> **Bu rehber herkese açık bir depoda durur.** İçindeki isimler ve e-postalar uydurmadır (ör. Ayşe Yılmaz, `ornek@firat.edu.tr`). Rehbere gerçek kişi adı, e-posta, şifre, davet bağlantısı, sunucu bilgisi veya gerçek verinin ekran görüntüsü eklenmez. Ayrıntı: [Bu rehberi güncellerken](#bu-rehberi-güncellerken).

Panel aşama aşama geliştiriliyor. Şu an kullanılabilen bölümler: giriş ve iki adımlı doğrulama, Duyurular (etkinlikler dahil), Formlar (oluşturma, onay, paylaşım), Ekip, Kullanıcılar, Hesabım ve İşlem kaydı. Herkese açık kayıt sayfası ve yanıtlar sırayla eklenecek; her biri eklendiğinde bu rehbere de bölümü yazılacak.

## İçindekiler

1. [Panele nereden girilir](#1-panele-nereden-girilir)
2. [Hesabınızı açmak](#2-hesabınızı-açmak)
3. [İki adımlı doğrulamayı (2FA) kurmak](#3-iki-adımlı-doğrulamayı-2fa-kurmak)
4. [Giriş yapmak](#4-giriş-yapmak)
5. [Telefonunuz kaybolursa veya değişirse](#5-telefonunuz-kaybolursa-veya-değişirse)
6. [Roller: kim ne yapabilir](#6-roller-kim-ne-yapabilir)
7. [Hesabım](#7-hesabım)
8. [Kullanıcılar (Başkan, Başkan Yardımcısı, Teknik sorumlu)](#8-kullanıcılar-başkan-başkan-yardımcısı-teknik-sorumlu)
9. [İşlem kaydı](#9-işlem-kaydı)
10. [Duyurular](#10-duyurular)
11. [Formlar](#11-formlar)
12. [Ekip sayfası](#12-ekip-sayfası)
13. [Kaynaklar](#13-kaynaklar)
14. [Yakında eklenecek bölümler](#14-yakında-eklenecek-bölümler)
15. [Sık sorulanlar](#15-sık-sorulanlar)

---

## 1. Panele nereden girilir

Adres: **`panel.<alan-adi>`** (alan adı Bilgi İşlem'den alınınca kesinleşecek). Sitenin alt bilgisinde panelin bağlantısı yoktur; adres size davetle birlikte iletilir.

Panelde kendi kendine kayıt yoktur. Hesaplar yalnızca davetle açılır.

## 2. Hesabınızı açmak

1. Size "DİYAK Panel daveti" konulu bir e-posta gelir. İçindeki bağlantı **48 saat** geçerlidir ve **tek kullanımlıktır**.
2. Bağlantıyı açın. Hangi rolle ve hangi tarihe kadar davet edildiğiniz yazar.
3. Adınızı, soyadınızı ve şifrenizi girin.
   - Şifre en az **12 karakter** olmalı. Yaygın şifreler (ör. `sifre123456789`) ve yalnızca rakamdan oluşan şifreler kabul edilmez.
   - Uzun bir cümle iyi bir şifredir: `kahvaltida-iki-simit-yedim`.
4. "Hesabı aç"a basın. Sizi iki adımlı doğrulama kurulumu karşılar (sonraki bölüm).

Bağlantının süresi dolduysa veya "Davet bağlantısı geçersiz" görüyorsanız sizi davet eden kişiden yeni bir davet isteyin. Davet bağlantısını kimseyle paylaşmayın; bağlantıyı açan kişi hesabı sizin adınıza açabilir.

## 3. İki adımlı doğrulamayı (2FA) kurmak

Panele girmek için şifrenize ek olarak telefonunuzdaki bir uygulamanın ürettiği 6 haneli kod gerekir. Şifreniz bir yerde ele geçse bile telefonunuz olmadan hesabınıza girilemez. 2FA kurulmadan panelin hiçbir sayfası açılmaz.

**Bir kez yapılır:**

1. Telefonunuza bir doğrulama uygulaması kurun. Hangisi olduğu fark etmez: Google Authenticator, Microsoft Authenticator, Aegis (Android) vb.
2. Uygulamada **"+"** veya **"Hesap ekle"**, ardından **"QR kodu tara"**yı seçin.
3. Bilgisayar ekranındaki karekodu telefonla okutun. Uygulamada **"DİYAK Panel"** adıyla bir hesap belirir.
   - Kamera okumuyorsa sayfadaki **"Karekod okutamıyorum"**a basın. Uygulamada "Kurulum anahtarı gir" seçeneğiyle oradaki anahtarı yazın; tür olarak **zaman tabanlı** seçili olsun.
4. Uygulamada görünen 6 haneli kodu sayfaya yazıp **"Doğrula ve devam et"**e basın.

**Bilmeniz gerekenler:**

- Uygulama **her 30 saniyede yeni bir kod gösterir ve bunu hep yapar**; giriş yapsanız da yapmasanız da. Panel telefonunuza bir şey göndermez: kod telefonun saatinden hesaplanır, internet bile gerekmez. Kodu yalnızca giriş sırasında, panel sorduğunda yazarsınız.
- Bir kod yalnızca bir kez kullanılabilir.
- Kod "hatalı" çıkıyorsa telefonun saatinin **otomatik** ayarlı olduğundan emin olun.
- Karekodun ekran görüntüsünü almayın ve kimseyle paylaşmayın: karekodu okutan herkes sizin kodlarınızı üretebilir.

## 4. Giriş yapmak

1. `panel.<alan-adi>/giris/` adresinde e-postanızı ve şifrenizi girin.
2. Telefonunuzdaki uygulamada "DİYAK Panel" hesabının o anki kodunu yazın.

**Güvenlik kuralları:**

| Durum | Ne olur |
| --- | --- |
| Aynı e-postayla art arda **5 kez hatalı şifre** | Giriş **30 dakika** kapanır. Süre dolunca yeniden deneyin ya da teknik sorumludan kilidi açmasını isteyin |
| **1 saat** hiçbir şey yapmazsanız | Oturum kapanır, yeniden giriş yaparsınız |
| Girişten **8 saat** sonra | Oturum her durumda kapanır |
| İlk kez kullandığınız bir tarayıcı veya cihazdan giriş | E-postanıza "yeni cihazdan giriş" uyarısı gelir |
| Şifreniz değiştirildiğinde | E-postanıza bilgilendirme gelir |

Uyarı e-postası size ait olmayan bir girişi bildiriyorsa hemen şifrenizi değiştirin (Hesabım → Şifremi değiştir) ve teknik sorumluya haber verin.

Ortak kullanılan bilgisayarlarda işiniz bitince menünün altındaki **"Çıkış yap"**a basın.

## 5. Telefonunuz kaybolursa veya değişirse

**Teknik sorumluya yazın.** Teknik sorumlu, kimliğinizden emin olduktan sonra (yüz yüze ya da bildiği bir telefon numarasından) 2FA'nızı sıfırlar. Sonraki girişinizde şifrenizden sonra yeni bir karekod gelir; [3. bölümdeki](#3-iki-adımlı-doğrulamayı-2fa-kurmak) adımları yeni telefonunuzla tekrarlarsınız.

- Teknik sorumlu sizin şifrenizi öğrenmez ve bilmesine gerek yoktur. Kimse sizden şifrenizi veya doğrulama kodunuzu istemez; isteyen olursa bu bir dolandırıcılık girişimidir.
- Şifrenizi unuttuysanız da teknik sorumluya yazın.
- Eski telefonunuz hâlâ elinizdeyse, sıfırlamadan sonra uygulamadaki eski "DİYAK Panel" hesabını silebilirsiniz.

## 6. Roller: kim ne yapabilir

Her rolün bir **bitiş tarihi** vardır, genellikle dönem sonu (bir sonraki Olağan Genel Kurul). Tarih geçince rol kendiliğinden düşer ve hiçbir yetki vermez. Yeni dönemde roller yeniden atanır. Bir kişinin birden çok rolü olabilir.

| Rol | Kimdir | Panelde ne yapar |
| --- | --- | --- |
| **Yönetim Kurulu** | Seçilmiş Yönetim Kurulu üyeleri | Yayına giden her şeyi onaylar; işlem kaydını görür. **Başkan** ve **Başkan Yardımcısı** ayrıca kişi davet eder, rol atar ve kaldırır, silme isteklerine karar verir |
| **Editör** | Birim üyeleri (iletişim, medya, etkinlik, proje) | Duyuru, form, ekip sayfası ve kaynak taslağı hazırlar ve onaya gönderir* |
| **Danışman** | Akademik danışman | Her şeyi görüntüler, işlem kaydını izler, değiştirmez |
| **Teknik sorumlu** | 1–2 kişi | Hesap bakımı: 2FA sıfırlama, giriş kilidi açma, teknik sorumlu daveti. İçeriklere ve form yanıtlarına erişmez |



**Kimse kendi rolünü değiştiremez.** Başkan kendine rol veremez, kendi rolünü uzatamaz veya kaldıramaz; bunu Başkan Yardımcısı yapar (ya da tersi). Kimse kendi hesabını kapatamaz.

Menüde yalnızca açabildiğiniz ekranlar görünür.

## 7. Hesabım

Herkes görür. Burada:

- Rolleriniz ve bitiş tarihleri,
- 2FA cihazınız (ne zaman eklendiği, en son ne zaman kullanıldığı),
- Son giriş olaylarınız: başarılı girişler, hatalı denemeler, yeni cihazdan girişler, şifre değişiklikleri.

Tanımadığınız bir giriş veya hatalı deneme görürseniz şifrenizi değiştirin ve teknik sorumluya haber verin.

**Şifre değiştirmek:** Hesabım → **Şifremi değiştir**. Mevcut şifrenizi ve yeni şifrenizi iki kez girin. Şifre değişince diğer cihaz ve tarayıcılardaki oturumlarınız kapanır; e-postanıza bilgilendirme gider.

## 8. Kullanıcılar (Başkan, Başkan Yardımcısı, Teknik sorumlu)

Menüde **Kullanıcılar** yalnızca bu kişilere görünür. Ekranda üç liste vardır:

- **14 gün içinde bitecek roller:** dönem sonu yaklaşınca kimlerin yetkisinin düşeceğini gösterir. Ayrıca rol bitişinden 14 ve 3 gün önce Başkan ve Başkan Yardımcısı'na hatırlatma e-postası gider.
- **Hesaplar:** herkes ve etkin rolleri. Kapatılmış hesaplar "Kapalı" etiketiyle görünür.
- **Bekleyen davetler:** henüz kabul edilmemiş, süresi dolmamış davetler.

### Kişi davet etmek

1. **Kişi davet et**e basın.
2. E-postayı yazın (mümkünse üniversite e-postası). Örnek: Ayşe Yılmaz, `ornek@firat.edu.tr`.
3. Rolü seçin. Listede yalnızca sizin atayabildiğiniz roller vardır: Başkan ve Başkan Yardımcısı Yönetim Kurulu, editör ve danışman atar; teknik sorumlu yalnızca teknik sorumlu atar.
4. **Görev adı** isteğe bağlıdır (ör. "İletişim Birimi", "Sayman"). Dikkat: Yönetim Kurulu rolünde **"Başkan"** veya **"Başkan Yardımcısı"** görev adı, kişiye davet ve rol atama yetkisi verir.
5. **Rolün bitişi** olarak dönem sonunu seçin. Varsayılan olarak sizin rolünüzün bitişi gelir.
6. **Daveti gönder**e basın. Kişiye 48 saat geçerli bağlantı gider.

Daveti yanlış e-postaya gönderdiyseniz doğru e-postaya yeniden gönderin; aynı e-postaya yeni davet gönderilirse eskisi geçersiz olur. Zaten hesabı olan birine davet gönderilmez; ona rolü kişi sayfasından atayın.

### Rol atamak ve kaldırmak

Listede kişinin adına basın.

- **Rol ata:** rolü, görev adını ve bitiş tarihini girip **Rolü ata**ya basın.
- **Rolü kaldır:** rol satırındaki **Kaldır**a basın; açılan sayfada ne olacağı yazar, **Rolü kaldır** ile onaylayın. Yetkiler hemen kalkar.
- Bir kişinin görevi sürüyorsa ama rolü bitiyorsa, yeni bitiş tarihiyle rolü yeniden atayın.

### Hesabı kapatmak

Topluluktan ayrılan veya panele artık girmemesi gereken kişi için: kişi sayfası → **Hesabı kapat** → onay. Kişinin açık oturumları hemen sona erer. Kapatılan hesap panelden yeniden açılamaz; gerekirse teknik sorumlu açar.

### Yalnızca teknik sorumlu için

- **2FA'yı sıfırla:** telefonunu kaybeden kişi için ([5. bölüm](#5-telefonunuz-kaybolursa-veya-değişirse)). **Önce kişinin kimliğinden emin olun.** Kendi 2FA'nızı sıfırlayamazsınız; bunu diğer teknik sorumlu yapar.
- **Giriş kilidini aç:** art arda hatalı şifre nedeniyle kilitlenen hesap için. Kişi sayfasında "Giriş kilidi: Kilitli" yazıyorsa düğme görünür.

Bu işlemlerin hepsi işlem kaydına yazılır.

## 9. İşlem kaydı

Yönetim Kurulu, Danışman ve Teknik sorumlu görür. Kim, neyi, ne zaman yaptı: girişler, hatalı denemeler, davetler, rol atama ve kaldırmalar, hesap kapatmalar, 2FA sıfırlamaları, şifre değişiklikleri. Duyurularda ve ekip sayfasında onaya gönderme, onaylama, düzeltme isteme, yayımlama ve yayından kaldırma da buraya düşer. İleride yanıt görüntüleme ve indirmeleri de eklenecek.

- Eyleme ve kişiye göre filtreleyebilirsiniz.
- Kayıtlar değiştirilemez ve silinemez; 1 yıl sonra kendiliğinden silinir.
- Kayıtta kişisel veri (form yanıtı, IP adresi) tutulmaz.

## 10. Duyurular

Duyurular sitenin **Gündem** bölümünde yayımlanan gönderilerdir. Editörler ve Yönetim Kurulu yazar; Danışman okur ama değiştirmez. Yayına çıkan her duyuruyu bir Yönetim Kurulu üyesi onaylar.

```
Taslak ──▶ Onaya gönder ──▶ Yönetim Kurulu: Onayla ve yayımla ──▶ Sitede
              ▲                        │
              └──── Düzeltme iste ◀────┘
```

### Duyuru yazmak (Editör, Yönetim Kurulu)

1. Menüden **Duyurular** → **Yeni duyuru**.
2. **Başlık** (en fazla 140 karakter) ve **etiketi** seçin: Etkinlik, Duyuru, Çağrı veya Yayın.
3. Etiket **Etkinlik** ise altta **Etkinlik bilgisi** bölümü açılır. Etkinlikler ayrı bir ekranda değil, burada yazılır:
   - **Biçim:** Yüz yüze veya Çevrim içi.
   - **Başlangıç** tarihi ve saati, isterseniz **Bitiş**.
   - **Yer:** yüz yüzeyse salon veya adres, çevrim içiyse platform adı (ör. Google Meet).
   - **Harita bağlantısı** (yalnızca yüz yüze, isteğe bağlı): Google Haritalar'da yeri bulun, **Paylaş**a basın, **Bağlantıyı kopyala** deyin ve alana yapıştırın. Yalnızca Google Haritalar adresleri kabul edilir (`https://maps.app.goo.gl/…` veya `https://www.google.com/maps/…`).

   Bu bilgiler sitede gönderinin altında gri bir kutuda görünür; harita bağlantısı varsa yer adına tıklayan ziyaretçi Google Haritalar'da açar. Etkinliğin adı duyurunun başlığıdır.
4. **Özet**: gündem listesinde başlığın altında görünen bir iki cümle (en fazla 300 karakter). Taslakta boş bırakabilirsiniz; onaya göndermek için gerekir.
   - **Kapak görseli** (isteğe bağlı): JPEG, PNG veya WebP, en fazla 10 MB. Sunucu görseli küçültür ve fotoğraftaki konum gibi gizli bilgileri (EXIF) siler. İsterseniz **Kapak görselinin alt yazısı**nı yazın (ör. “Atölyede bilgisayar başında çalışan öğrenciler”); görselin altında görünür. Kapak yüklüyse küçük hali görünür; **Kapak görselini değiştir**den yalnızca değiştirmek istediğinizde yeni dosya seçin (“Dosya seçilmedi” yazısı yüklü görselin olmadığı anlamına gelmez). Kapağı değiştirmek için yeni dosya seçin, kaldırmak için **Kapak görselini kaldır**ı işaretleyip kaydedin.
5. **Metin**: araç çubuğuyla biçimlendirin. Kalın, italik, başlık, alt başlık, madde ve numaralı liste, alıntı ve bağlantı kullanılabilir.
   - **İç içe liste:** Bir liste maddesindeyken **İçeri al** (ya da klavyede Tab) o maddeyi bir üsttekinin altına alır; **Dışarı al** (Shift+Tab) geri çıkarır. Alt maddelerin türünü değiştirmek için imleç alt maddedeyken **Madde listesi** veya **Numaralı liste**ye basın; örneğin numaralı maddelerin altında madde işaretli bir alt liste olur.
   - **Görsel:** imleci görselin gireceği yere getirip **Görsel**e basın, dosyayı seçin, isterseniz görselin altında görünecek **alt yazıyı** yazın; **Görseli ekle**. Alt yazıyı sonradan değiştirmek veya görseli kaldırmak için görsele tıklayıp yine **Görsel**e basın. Görseller yalnızca bu düğmeyle eklenir; başka bir yerden yapıştırılan görseller alınmaz.
   - **PDF:** imleci PDF bağlantısının gireceği yere getirip **PDF**e basın, dosyayı seçin ve görünecek adı yazın (ör. “Etkinlik programı (PDF)”; boş bırakırsanız dosya adından önerilir); **PDF ekle**. PDF metinde bu adla bir bağlantı olur; ziyaretçi tıklayınca indirir. Yalnızca PDF, en fazla 10 MB. Bağlantıyı kaldırmak için metnini silin.
   - **Bağlantı:** **Bağlantı**ya basın. **Görünecek metin**i ve adresi yazıp **Bağlantıyı ekle**ye basın. Önce metni seçerseniz görünecek metin kendiliğinden dolar. Var olan bağlantıyı değiştirmek veya kaldırmak için imleci bağlantının üzerine getirip **Bağlantı**ya basın. Adres `https://` veya `mailto:` ile başlamalıdır.
6. Sayfanın altındaki **Önizleme** siz yazdıkça güncellenir ve duyurunun sitede nasıl görüneceğini gösterir. **Tam sayfa önizleme** son kaydedilen hali yeni sekmede gösterir; düzenlediğiniz sayfa açık kalır.
7. **Kaydet**: taslak olarak saklar, istediğiniz zaman dönüp devam edersiniz. **Onaya gönder**: Yönetim Kurulu'na iletir; Yönetim Kurulu üyelerine "onay bekleyen 1 duyuru var" e-postası gider.

Başka bir yerden (Word, e-posta) yapıştırdığınız metindeki renk, yazı tipi, görsel gibi biçimler atılır; yalnızca yukarıdaki biçimler kalır.

**Onay beklerken** duyuru düzenlenemez. Yanlışlıkla gönderdiyseniz veya bir şeyi değiştirmek isterseniz duyuruyu açıp en üstteki **Geri çek ve düzenle**ye basın; duyuru taslağa döner, düzeltip yeniden onaya gönderirsiniz. Bu sırada sayfayı okuyan bir Yönetim Kurulu üyesi eski hali onaylayamaz; panel ona içeriğin değiştiğini söyler ve güncel hali gösterir.

**Düzeltme istenirse** e-postanıza bildirim gelir. Duyuruyu açtığınızda Yönetim Kurulu'nun notu en üstte görünür; düzeltip yeniden **Onaya gönder**e basın. Ana ekrandaki **Taslaklarım** listesinde bu duyurular "Düzeltme istendi" etiketiyle görünür.

### Silmek

Yanlışlıkla bir şey silinmesin diye silme her zaman bir onay penceresiyle yapılır; pencere neyin silineceğini yazar ("Duyuru, etkinlik ve bağlı 1 kayıt formu kalıcı olarak silinecek"). **Vazgeç** hiçbir şeyi değiştirmez.

- **Kendi taslağınız** hiç yayımlanmadıysa ve kayıt formu yoksa: duyuruyu açın → **Sil** → pencerede **Evet, sil**. Yönetim Kurulu üyeleri her taslağı bu şekilde silebilir.
- **Yayımlanmış bir duyuru veya kayıt formu olan bir etkinlik:** duyuruyu açın → **Silme isteği gönder** → nedenini yazın. Başkan ve Başkan Yardımcısı'na e-posta gider. Karar verilince size de e-posta gelir.
- **Başkan ve Başkan Yardımcısı:** Ana ekranda **Onay bekleyenler** altında silme isteklerini görürsünüz. Duyuruyu açın, gerekçeyi okuyun; **Onayla ve sil** (pencere açılır) ya da isterseniz not yazıp **İsteği reddet**. İstek olmadan da her duyuruyu **Sil** ile silebilirsiniz.
- **Kayıt yanıtı gelmiş bir etkinlik silinmez, iptal edilir.** Duyuru sitede görünmez ve "İptal edildi" olarak işaretlenir, kayıt formu kapanır, yanıtlar saklama süresi sonunda kendiliğinden silinir. Pencerede düğme bu durumda **Etkinliği iptal et** yazar.

Silme, iptal ve istekler işlem kaydına yazılır.

### Onaylamak (Yönetim Kurulu)

1. Ana ekranın en üstündeki **Onay bekleyenler** listesinden duyuruyu açın (ya da e-postadaki bağlantıdan; e-postadaki bağlantı yalnızca paneli açar, onay vermez).
2. Duyuruyu sitede görüneceği haliyle okuyun.
3. Uygunsa **Onayla ve yayımla**. Değilse kutuya neyin düzeltilmesi gerektiğini yazıp **Düzeltme iste**; duyuru notla birlikte hazırlayana döner.

Tek bir Yönetim Kurulu üyesinin onayı yeterlidir. Kendi yazdığınız duyuruyu düzenleme ekranındaki **Onayla ve yayımla** ile doğrudan yayımlayabilirsiniz; işlem kaydında "kendi içeriğini onayladı" olarak görünür.

### Yayındaki duyuru

- **Değiştirmek:** Yayındaki duyuruyu yalnızca Yönetim Kurulu üyeleri düzenleyebilir; kaydettiğiniz değişiklik onay beklemeden sitede görünür ve işlem kaydına yazılır. Editörler yayındaki duyuruyu değiştiremez; değişiklik gerekiyorsa Yönetim Kurulu'na yazın.
- **Yayından kaldırmak** (Yönetim Kurulu): duyuruyu açın → **Yayından kaldır** → onay. Duyuru sitedeki gündemden kalkar. Kaldırılan duyuru düzenlenip yeniden onaya gönderilebilir.

> Not: Panel şu an sitenin kendisine bağlı değil. Onaylanan duyurular panelde "Yayında" görünür; sitenin gündemi bu duyurulardan beslenmeye ileride geçecek. O zamana kadar sitedeki gündem eski yöntemle güncellenir.

### Etkinlikleri bulmak

**Duyurular** listesinde etkinlik duyurularının tarihi ayrı sütunda görünür. **Etkinlik zamanı** süzgeciyle yalnızca yaklaşan (en yakını üstte) veya geçmiş etkinlikleri listeleyebilirsiniz.

Yayındaki bir etkinliğin tarihini ve yerini, duyurunun kendisi gibi, yalnızca Yönetim Kurulu değiştirebilir; değişiklik işlem kaydına yazılır. Editörseniz Yönetim Kurulu'na yazın.

## 11. Formlar

Formlar etkinlik kaydı, seçimli program başvurusu, üyelik kaydı veya anket için kullanılır. Hepsi aynı form oluşturucuyla hazırlanır; farkı ayarlardadır. Editörler ve Yönetim Kurulu hazırlar, Yönetim Kurulu onaylayınca form açılır. Danışman görür, değiştirmez.

```
Taslak ──▶ Onaya gönder ──▶ Yönetim Kurulu: kontrol listesi + Onayla ──▶ Açık ──▶ Kapanış ──▶ Kapalı
              ▲                        │
              └──── Düzeltme iste ◀────┘
```

Form üç adımda hazırlanır:

1. **Form ve sorular:** başlık, açıklama, sorular, PDF belgeleri. Bitince **Devam: Ayarlar →**.
2. **Ayarlar ve onay:** tür, tarihler, kayıt sonrası mesaj, kişisel veri, sahipler. Sonunda **Taslak olarak kaydet** (sonra devam etmek için) veya **Onaya gönder**. İki adımdaki her şey birlikte kaydedilir; **← Önceki** ile geri dönüp düzeltebilirsiniz.
3. **Paylaşım:** bağlantı, karekod, formu kapatma. Form bir kez kaydedildikten sonra görünür.

İlk iki adımda sağda önizleme durur. Kaydetmeden paneldeki başka bir sayfaya geçmeye çalışırsanız "Kaydedilmemiş değişiklikler var" penceresi çıkar (**Sayfada kal** / **Kaydetmeden çık**). Sekmeyi kapatır veya sayfayı yenilerseniz aynı uyarıyı tarayıcının kendisi gösterir. Duyuru yazarken de aynısı geçerli.

Onaya gönderdiğiniz bir formu değiştirmek isterseniz formu açıp en üstteki **Geri çek ve düzenle**ye basın; form taslağa döner.

### Form açmak

- **Etkinlik kaydı için:** etkinlik duyurusunu açın → **Kayıt formu** bölümünde **Kayıt formu ekle**. Form o etkinliğe bağlı açılır; başlık ve kapanış (etkinliğin başlangıcı) hazır gelir.
- **Diğer formlar için** (üyelik kaydı, anket, gönüllü çağrısı): menüden **Formlar** → **Yeni form**. "Bağlı etkinlik"i boş bırakın.

### Sorular

Form Ad, Soyad, E-posta, Bölüm ve Sınıf sorularıyla hazır açılır; hepsini silebilirsiniz.

- **Soru ekle:** altta türü seçip **Soru ekle**ye basın. Türler:
  - kısa metin (isterseniz öğrenci numarası veya telefon biçimi denetlenir)
  - uzun metin, e-posta
  - tek seçim, açılır liste, çoklu seçim (seçenekleri her satıra bir tane yazın; isterseniz sona "Diğer: ___" eklenir)
  - tarih veya tarih-saat
  - ölçek (başı 0 veya 1, sonu 2–10; uçlara "Hiç" / "Çok" gibi etiket yazılabilir). Formda kaydırıcı olarak görünür; kişi kaydırarak veya ok tuşlarıyla seçer. Önizlemede deneyebilirsiniz
  - onay kutusu (isterseniz bir PDF bağlayın: sorunun içinden doğrudan yükleyebilir ya da Belgeler'e eklediğiniz bir PDF'i seçebilirsiniz; formda "Etkinlik kurallarını okudum, kabul ediyorum (Kurallar, PDF)" görünür)
- **Sıra:** her sorunun üstündeki **Yukarı** / **Aşağı** düğmeleriyle. **Sil** soruyu kaldırır.
- **Görsel:** her soruya bir görsel eklenebilir (JPEG, PNG, WebP; konum gibi gizli bilgiler silinir).
- Soru ve seçeneklere HTML veya bağlantı yazılamaz.
- Formun sonunda "Aydınlatma metnini okudum ve anladım" kutusu her zaman bulunur; kaldırılamaz.

Sağdaki **Önizleme** siz yazdıkça formun ziyaretçiye nasıl görüneceğini gösterir. Önizlemedeki PDF bağlantısına tıklayarak belgeyi indirebilir, "Aydınlatma metnini" bağlantısıyla üniversitenin metnini ve resmî kaynağını açabilirsiniz.

### Ayarlar

- **Form türü** (son düğmenin yazısını da belirler):
  - *Kayıt:* son düğme **Kayıt ol**. Kontenjan dolunca yeni kayıtlar yedek listeye düşer. Etkinlik kaydı ve üyelik kaydı için.
  - *Başvuru:* son düğme **Başvur**. Herkes başvurur, kapanıştan sonra seçim yapılır. Seçimli programlar (kamp, hackathon) için.
  - *Anket / geri bildirim:* son düğme **Gönder**. Kontenjan yoktur; etkinliğe bağlasanız bile sitede duyurunun altında düğme çıkmaz. Etkinlik sonrası memnuniyet formu için bunu seçin.
- **Kontenjan:** Kayıt ve Başvuru türünde; boşsa sınırsız.
- **Açılış ve kapanış** isteğe bağlıdır. Açılış boşsa form onaylanınca açılır. Kapanış boşsa form siz kapatana kadar açık kalır (üyelik kaydı gibi); bu durumda her yanıt, gönderildiği günden saklama süresi kadar sonra silinir.
- **Aynı kişiden birden çok yanıt kabul et** (açık gelir): yanlış dolduran kişi yeniden gönderebilir; kontenjanda kişi tek sayılır, en son yanıtı geçerlidir. Üyelik kaydı gibi bir kez doldurulacak formlarda kapatın.
- **Aynı kişiyi tanıyan alan:** genellikle E-posta; üyelik kaydında öğrenci numarası sorusu daha iyidir.
- **Kayıt sonrası mesaj ve bağlantı:** gönderimden sonra görünür, ör. "Üyelik kaydınızı yaptınız!" ve WhatsApp grubunun bağlantısı. Bağlantının yanında kopyalama simgesi olur. Form tek yanıt alıyorsa kişi formu yeniden açtığında da bu mesajı ve bağlantıyı görür.
- **Aydınlatma metni** ve **saklama süresi** (boşsa 10 yıl). Formun sonundaki "Aydınlatma metnini okudum ve anladım" kutusu zorunludur; ziyaretçi metnin tamamını ve üniversitedeki resmî kaynağını açabilir.
- **Açık rıza sor:** aydınlatma metninin kapsamadığı bir izin için (ör. fotoğrafların sosyal medyada paylaşılması). Kutunun yanındaki cümleyi siz yazarsınız. Kutu **isteğe bağlıdır**: işaretlemeyen kişi de formu gönderebilir; kimin izin verdiği yanıtlarda görünür. Rıza, katılımın şartı yapılamaz.
- **Form sahipleri:** yanıtları görecek ve formu erken kapatabilecek kişiler. Siz hazır seçili gelirsiniz.
- **Kapak görseli** ve **PDF ekleri** (ör. katılım koşulları; yalnızca düz PDF, en fazla 10 MB, en fazla 5 ek). PDF'ler **Form ve sorular** sekmesindeki **Belgeler** bölümünden veya onay kutusu sorusunun içinden eklenir; sayfa yenilenmez. Form hiç kaydedilmemişse önce bir kez **Kaydet**'e basın. Bir onay kutusu sorusuna bağlanan PDF o sorunun yanında, bağlanmayanlar formun başında indirme bağlantısı olarak görünür.

**Taslak olarak kaydet** formu saklar ve aynı adımda bırakır; **Onaya gönder** Yönetim Kurulu'na iletir. Açık bir formu düzenleyen Yönetim Kurulu üyesi bu adımda **Değişiklikleri kaydet** düğmesini görür.

### Onaylamak (Yönetim Kurulu)

Ana ekrandaki **Onay bekleyenler**den ya da Formlar listesinden formu açın. Formun ayarları ve ziyaretçinin göreceği hali görünür. **Kontrol listesindeki beş maddenin hepsini** işaretlemeden form onaylanmaz:

1. İstenen bilgiler gerçekten gerekli; gereksiz kişisel veri istenmiyor.
2. Özel nitelikli veri (sağlık, din, TC kimlik no vb.) sorulmuyor.
3. Aydınlatma metni doğru ve güncel.
4. Saklama süresi makul.
5. Form sahipleri doğru kişiler; kayıt sonrası bağlantı (varsa) doğru adres.

Uygun değilse not yazıp **Düzeltme iste**yin.

### Paylaşmak

Formun sayfasının altındaki **Paylaş** kutusunda:

- Formun bağlantısı ve yanında kopyalama simgesi
- **Karekod (PNG)** ekran ve sosyal medya için, **Karekod (SVG)** afiş ve baskı için

Bağlantı form onaylanmadan da görünür ve değişmez; afişi önceden hazırlayabilirsiniz. Bağlantı form açılınca çalışır. Etkinliğe bağlı form açıkken sitede duyurunun altında **Kayıt ol** (başvuru usulünde **Başvur**) düğmesi de çıkar.

### Ziyaretçi formu nasıl görür

Paylaşım bağlantısı, karekod veya sitedeki "Kayıt ol" düğmesi formun doldurulan sayfasını açar. Sayfa sitenin görünümündedir, giriş gerektirmez, telefonda da çalışır.

- Zorunlu sorular yıldızla işaretlidir. Eksik veya hatalı alan varsa form gönderilmez, en üstte uyarı çıkar ve hatalı alanların altında ne yapılması gerektiği yazar; girilenler kaybolmaz.
- Ölçek soruları kaydırıcıyla, PDF'ler tıklanınca indirilerek, aydınlatma metni açılır kutuda gösterilir.
- Gönderince **kayıt sonrası mesaj** ve varsa **bağlantı** (yanında kopyalama simgesi) bir pencerede görünür. Kontenjan dolduysa kişiye yedek listede olduğu söylenir.
- Kişiye otomatik e-posta gönderilmez. Kayıt sonrası mesajı ve bağlantıyı gönderimden hemen sonra açılan pencerede görür; WhatsApp bağlantısı gibi önemli bir şey varsa oraya yazın.
- Form tek yanıt kabul ediyorsa aynı tarayıcıdan yeniden gelen kişi formu değil, aynı pencereyi görür; başka bir cihazdan aynı e-postayla yeniden gönderirse "Bu e-posta ile zaten kayıt olunmuş" uyarısı alır.
- Form kapalıysa "Kayıtlar kapandı", henüz açılmadıysa açılış tarihi gösterilir.

### Açık form

- **Değiştirmek:** açık formu yalnızca Yönetim Kurulu düzenleyebilir; değişiklik işlem kaydına yazılır. Yanıt geldikten sonra var olan sorular silinemez ve türü değiştirilemez; yeni soru eklenebilir, yazımlar düzeltilebilir.
- **Erken kapatmak:** form sahibi veya Yönetim Kurulu **Formu şimdi kapat**a basar; pencerede onaylar.
- **Silmek:** yalnızca hiç onaylanmamış taslak silinir. Açılmış form kapatılır, silinmez.

### Aydınlatma metinleri

**Formlar** ekranındaki **Aydınlatma metinleri** düğmesi sürümleri listeler. Ziyaretçi formu gönderirken formun kullandığı sürümü onaylar ve yanıt o sürümle birlikte saklanır.

- **Yeni sürüm** (Yönetim Kurulu): yürürlükteki metnin kopyasıyla açılır; değişen yerleri düzeltip yürürlük tarihini ve saklama süresini girin. Yeni formlarda bugün yürürlükte olan en yeni sürüm seçili gelir; var olan formlar kendi sürümünde kalır.
- Yanıt almış bir sürüm değiştirilemez, yeni sürüm açılır. Saklama süresi, o sürümü kullanan formların saklama süresinden kısa olamaz.
- Hiçbir formun kullanmadığı sürüm silinebilir.

### Ana ekranda açık formlar

Ana ekrandaki **Açık formlar** tablosu yanıt alan her formu gösterir: **Yanıt** sayısı, **Kontenjan** (kabul edilen kişiler / kontenjan ve yüzdesi), **Son 7 gün** (bu sürede gelen yanıtlar) ve kapanış. Yanıt sayısına basınca, yanıtları görme yetkiniz varsa yanıt tablosu açılır.

### Yanıtlar

Formun sayfasındaki **Yanıtlar (N)** düğmesi ya da Formlar listesindeki yanıt sayısı yanıt tablosunu açar. Görebilenler: formun sahipleri, Yönetim Kurulu ve Danışman (yalnızca görür). Başka formların sahipleri ve teknik sorumlu göremez. Tabloyu her açışınız işlem kaydına yazılır.

- Üstte yanıtların hangi tarihte otomatik silineceği ve sayılar (yanıt, kişi, kabul, yedek…) yazar.
- Uzun sorular ve cevaplar tabloda kısaltılır; çok soru varsa tablo yana kayar, solda yanıt numarası sabit kalır. **Bir soru başlığına tıklayınca** sorunun tamamı, **bir cevaba tıklayınca** soru ve cevabın tamamı tablonun hemen üstünde iki kutuda görünür (klavyede hücreye gelip Enter). Esc veya × kapatır.
- **Ara** kutusu bütün cevaplarda arar; **Durum** süzgeci kabul / yedek / ret listelerini ayırır.
- **Durum** (form sahibi ve Yönetim Kurulu): Kayıt formunda kişiyi yedekten kabule alabilir ya da reddedebilirsiniz. Başvuru formunda kapanıştan sonra her başvuruyu kabul, yedek veya ret olarak işaretleyin. Ankette durum yoktur.
- **Katılım** (etkinliğe bağlı formlarda): Etkinlikten sonra her kişi için katıldı / katılmadı seçin. "Katılmadı" işaretlenen kişi sonraki bir formda aynı e-postayla (veya formun tanıdığı alanla) kayıt olursa, o formun tablosunda adının yanında **"Daha önce N etkinliğe kayıt olup katılmadı"** notu çıkar. Not yalnızca tabloyu görebilenlere görünür; kişiye, CSV'ye ve siteye çıkmaz. Kimse otomatik reddedilmez, karar sizindir.
- Seçimleri yaptıktan sonra **Değişiklikleri kaydet**. Kaydetmeden çıkarsanız uyarı alırsınız.
- Aynı kişi formu birden çok kez gönderdiyse eski yanıtları "eski yanıt" etiketiyle soluk görünür; geçerli olan en son yanıttır.
- **CSV indir** (form sahibi ve Yönetim Kurulu): Excel'de Türkçe karakterlerle açılır. İndirme işlem kaydına yazılır. Dosyayı işiniz bitince silin; kimseyle paylaşmayın.
- **Sil** (yalnızca Yönetim Kurulu): Kişi verilerinin silinmesini istediğinde o yanıtı siler. Onay penceresi çıkar; silme işlem kaydına yanıt numarasıyla yazılır, kişinin adı yazılmaz.

Yanıtlar saklama süresi dolunca her gece otomatik silinir ve form arşive geçer. Kapanış tarihi geçen formlar da her gece kendiliğinden kapanır.

## 12. Ekip sayfası

Sitedeki **Ekip** sayfası panelden yönetilir. Editörler ve Yönetim Kurulu düzenler, Danışman görür, Yönetim Kurulu onaylar.

**En önemli kural:** Ekip ekranında yaptığınız her değişiklik (kişi ekleme, silme, fotoğraf, sıra) **onaya gönderilip Yönetim Kurulu onaylayana kadar sitede görünmez.** Rahatça düzenleyebilirsiniz; site, en son onaylanan haliyle kalır.

### Dönem

Ekip sayfası dönem dönem tutulur (ör. 2026–2027). Yeni dönem başlarken **Ekip** → **Yeni dönem**:
- **Önceki dönemi kopyala:** gruplar ve kişiler kopyalanır; ayrılanları silin, yenileri ekleyin.
- **Sitedeki bölümlerle boş başlat:** Akademik Danışman, Yönetim ve dört birim boş olarak açılır (ilk kurulum için).

Önceki dönemin kayıtları silinmez ama panelde yalnızca aktif dönem düzenlenir.

### Kişi eklemek ve düzenlemek

1. İlgili grubun yanındaki **Kişi ekle**ye basın (ya da kişinin adına basarak düzenleyin).
2. **Ad soyad**, **görev** (ör. Başkan, Birim Sorumlusu, Üye) ve isterseniz **e-posta**. Akademik danışman için **fakülte / bölüm**.
3. **Fotoğraf** (isteğe bağlı): JPEG, PNG veya WebP, en fazla 10 MB. Panel fotoğrafı ortadan kare kırpar, küçültür ve telefonun eklediği konum ve cihaz bilgilerini siler. Fotoğraf yoksa sitede gri bir yer tutucu görünür.
4. **Bağlantılar** (isteğe bağlı): ORCID, LinkedIn, GitHub, Google Scholar, Scopus, DergiPark, Web of Science, YÖK Akademik, kişisel sayfa. Adresler `https://` ile başlamalı.
5. **Kişinin yayın için yazılı onayı alındı:** Kişinin adı, fotoğrafı, e-postası ve bağlantılarının sitede yayımlanmasına **yazılı** onay verdiyse işaretleyin. **İşaretli değilse kişi sitede görünmez** (KVKK). Yazılı onay belgesini topluluk dosyasında saklayın.
6. **Kaydet**.

Gruplardaki ve gruplar arasındaki sırayı **Yukarı** / **Aşağı** ile değiştirin. Sitede aynı sırayla görünür. Grup eklemek, adını değiştirmek veya silmek için **Grup ekle** ve **Grubu düzenle**.

**Önizleme** düğmesi, şu anki halin onaylanırsa sitede nasıl görüneceğini gösterir (yalnızca yayın onayı olan kişilerle).

### Onaya göndermek

Ekip ekranının altındaki **Onaya gönder** bölümüne değişikliği bir cümleyle özetleyin (ör. "İletişim Birimi'ne iki yeni üye eklendi.") ve gönderin. O anki hal dondurulur; gönderdikten sonra yaptığınız düzenlemeler bu onaya dahil olmaz, bir sonrakinde gönderilir. Yönetim Kurulu'na e-posta gider.

Aynı anda tek bir onay bekleyen ekip değişikliği olabilir. Yeni bir şey eklemek isterseniz onay bekleyen değişikliği açıp **Geri çek**in, sonra yeniden gönderin.

### Onaylamak (Yönetim Kurulu)

Ana ekrandaki **Onay bekleyenler**de ekip değişikliğini açın. Ekranda:
- **Sitedeki halden farkı:** hangi gruba kim eklendi, kim çıktı, kimin bilgisi değişti.
- **Sitede görünecek hal:** kartlar, fotoğraflar, bağlantılar.

Kişilerin bilgilerini ve fotoğraflarını kontrol edip **Onayla ve yayımla**ya basın ya da notla **Düzeltme iste**yin. Onaylanan hal hemen sitedeki ekip sayfasının kaynağı olur.

## 13. Kaynaklar

Sitedeki **Yayınlar ve açık kaynaklar** sayfasının (`/kaynaklar`) içeriği. Menüde **Kaynaklar**. Liste üç bölümdür: Yayınlar, Veri kümeleri, Araçlar. Yayındakiler sitedeki sırayla görünür.

### Kaynak eklemek (Editör, Yönetim Kurulu)

**Yeni kaynak**a basın:
- **Tür:** Yayın, Veri kümesi veya Araç. Sitede hangi başlığın altında duracağını belirler.
- **Başlık:** makalenin, veri kümesinin veya aracın adı.
- **Bilgi satırı:** sitede başlığın altındaki gri satır. Bölümleri “ · ” ile ayırın. Yayın için ör. “Ayşe Yılmaz, Mehmet Demir · [Konferans], 2026”; veri kümesi için “Kısa açıklama · Boyut · Lisans”.
- **Açıklama:** isteğe bağlı, birkaç cümlelik özet (makalenin sorusu ve sonucu, aracın ne işe yaradığı). Yalnızca Kaynaklar sayfasında görünür, ana sayfada görünmez. Paragrafları boş satırla ayırın.
- **Bağlantılar:** en fazla 6; her birinin adı (GitHub, Hugging Face, Kod…) ve `https://` ile başlayan adresi. Yeni satır için **Bağlantı ekle**.
- **PDF:** isteğe bağlı (makale, poster). Yalnızca PDF, en fazla 10 MB. Sitede bağlantıların başında, verdiğiniz adla (varsayılan “PDF”) indirme bağlantısı olur.
- **BibTeX:** isteğe bağlı. Kaydı Google Scholar, ACL Anthology vb. yerden olduğu gibi yapıştırın. Sitede açılır kutuda ve **Kopyala** düğmesiyle görünür.

Sağdaki **önizleme** sitedeki satırı gösterir. **Kaydet** taslak olarak saklar; **Onaya gönder** Yönetim Kurulu'na bildirir.

### Onaylamak (Yönetim Kurulu)

Ana ekrandaki **Onay bekleyenler**den kaynağı açın. Önizlemenin altındaki **Bağlantı adresleri**ni kontrol edin (doğru yere gidiyor mu?), sonra **Onayla ve yayımla**ya basın ya da notla **Düzeltme iste**yin. Yeni yayımlanan kaynak türünün **sonuna** eklenir.

Yayındaki kaynağı yalnızca Yönetim Kurulu düzenler; değişiklik onaysız yayına çıkar ve işlem kaydına yazılır. **Yayından kaldır** kaynağı siteden kaldırır; düzenleyip yeniden onaya gönderebilirsiniz.

### Sıralamak

Bir türde en az iki yayındaki kaynak varsa listede **Sırayı düzenle** çıkar. Satırı soldaki tutamaktan (⋮⋮) tutup yukarı veya aşağı sürükleyin. Klavyeyle: Tab ile tutamağa gelin, ↑ ↓ ile taşıyın (Home en üste, End en alta). JavaScript kapalıysa her satıra sitedeki yerini yazın; her numara bir kez kullanılır.
- **Yönetim Kurulu** **Sırayı kaydet**e basar; sıra hemen geçerli olur.
- **Editör** **Onaya gönder**e basar; bu bir **sıralama isteği**dir. Yönetim Kurulu istekte eski ve yeni sırayı yan yana görür, onaylar veya notla reddeder.
- İstek beklerken o türe kaynak eklenir, kaldırılır veya sıra başka biri tarafından kaydedilirse istek **geçersiz** olur. Sırayı güncel listeye göre yeniden hazırlayın.
- Bir tür için aynı anda tek bir istek bekleyebilir.

### Silmek

Duyurulardaki kurallarla aynı:
- Hiç yayımlanmamış taslağınızı **Sil** ile silersiniz (Yönetim Kurulu her taslağı siler).
- Yayımlanmış bir kaynak için **Silme isteği gönder**; gerekçe yazın. Başkan veya Başkan Yardımcısı onaylar ya da reddeder. Yalnızca siteden kalkması yetiyorsa Yönetim Kurulu'ndan **Yayından kaldır**ı isteyin.

> Kaynaklar sitede, site paneldeki içeriği okumaya başladığında görünecek (geliştiriliyor). O zamana kadar onaylanan kaynaklar panelde hazır bekler.

### Sorun bildir

Bir şey çalışmıyorsa sol menünün altındaki **Sorun bildir**e basın, ne yapmaya çalıştığınızı ve ne olduğunu yazın. Hangi sayfada olduğunuz, adınız ve saat kendiliğinden eklenir; bildirim teknik sorumlulara e-postayla gider. Form yanıtlarından veya kişilerden bilgi yapıştırmayın; “#3 numaralı yanıt” gibi tarif etmeniz yeter.

## 14. Yakında eklenecek bölümler

Bu ekranlar eklendikçe rehbere adım adım bölümleri yazılacak:

| Bölüm | Kimler | Ne yapılacak |
| --- | --- | --- |
| **Yanıtlar** | Form sahibi, Yönetim Kurulu, Danışman | Yanıtları görme, CSV indirme, tek yanıt silme |

Ortak kural: yayına giden her şey (duyuru, form, ekip değişikliği, kaynak ve kaynak sırası) bir Yönetim Kurulu üyesinin panelde **Onayla**ya basmasıyla yayımlanır. E-postadaki bir bağlantıya tıklamak onay vermez.

## 15. Sık sorulanlar

**Doğrulama uygulaması sürekli kod üretiyor, bir sorun mu var?**
Hayır. Uygulama her 30 saniyede yeni kod gösterir; panel yalnızca giriş sırasında sorar ([3. bölüm](#3-iki-adımlı-doğrulamayı-2fa-kurmak)).

**Menüde Duyurular yok.**
Duyurular Editör, Yönetim Kurulu ve Danışman rollerine açıktır. Teknik sorumlu içerik görmez. Rolünüzü Hesabım'da kontrol edin.

**Onayladığım duyuru veya ekip değişikliği sitede görünmüyor.**
Panel henüz siteye bağlanmadı ([10. bölümdeki not](#yayındaki-duyuru)).

**Eklediğim kişi önizlemede yok.**
"Kişinin yayın için yazılı onayı alındı" kutusu işaretli değil. Yazılı onay olmadan kişi sitede gösterilmez.

**Bir sayfada "403" veya "yetkiniz yok" görüyorum.**
O ekran rolünüze açık değil ya da rolünüzün süresi dolmuş. Hesabım'da rollerinizi ve bitiş tarihlerini kontrol edin; gerekiyorsa Başkan veya Başkan Yardımcısı'na yazın.

**"Oturumunuzun süresi doldu" yazdı.**
1 saat hareketsiz kaldınız veya girişinizin üzerinden 8 saat geçti. Yeniden giriş yapın.

**Davet e-postası gelmedi.**
Gereksiz (spam) klasörüne bakın. Yoksa davet edenden e-postayı kontrol etmesini ve daveti yeniden göndermesini isteyin.

---

## Bu rehberi güncellerken

Bu dosya herkese açık bir depodadır. Rehbere yazılabilecekler: panele giriş, 2FA, telefon kaybolunca ne yapılacağı, ekranların adım adım kullanımı, rollerin yetkileri ve panel adresi (`panel.<alan-adi>`; alt alan adları sertifika kayıtlarından zaten görülebilir).

**Asla yazılmayacaklar:**

- Şifreler, davet bağlantıları, 2FA karekodları veya kurtarma kodları
- Sunucunun IP adresi, SSH kullanıcı adları, VPN yapılandırması ve anahtarları
- Yedek anahtarlarının kimde olduğu, yedeklerin kimlerin bilgisayarına çekildiği
- Gerçek kişilerin isimleri ve e-postaları (örnekte "Ayşe Yılmaz, `ornek@firat.edu.tr`" gibi uydurma bilgi kullanın)
- Gerçek veri içeren ekran görüntüleri (yanıt tablosu, gerçek kullanıcı listesi). Ekran görüntüleri deneme ortamında sahte veriyle alınır.

Git geçmişine bir kez giren bilgi, dosyadan silinse bile geçmişte kalır. Gizli kalması gereken operasyon bilgileri ayrı bir private depoda (ör. `diyak-ops`) veya parola yöneticisinde, yalnızca teknik sorumluların ve Başkan'ın erişebileceği yerde tutulur.

Kullanıcıya yönelik kısa anlatımlar panelin içindeki **Yardım** sayfasındadır (`backend/apps/panel/templates/panel/yardim/`). Ekran değişince Yardım'daki görüntüler sahte veriyle yeniden üretilir:

```bash
python3 araclar/yardim_goruntuleri.py            # tümü; yalnızca biri için adını yazın, ör. form-adim1
```

Betik aynı PostgreSQL'de ayrı bir `diyak_yardim` veritabanı açar, panelin bir kopyasını 8001 portunda sahte kişilerle (`yardim_ornek_verisi` komutu) çalıştırır ve görüntüleri `backend/apps/panel/static/panel/yardim/` altına yazar. Yerel geliştirme verisine dokunmaz. Firefox gerekir.
