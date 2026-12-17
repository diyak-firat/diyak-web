# DİYAK Yönetim Paneli Rehberi

Bu belge panele giriş, hesap güvenliği, roller, teknik sorumlunun işleri ve kişisel veri kurallarını anlatır. **Ekranların adım adım kullanımı panelin içindeki Yardım bölümündedir:** menüde **Yardım**; her ekranın başlığında ayrıca **“Bu ekran nasıl kullanılır?”** bağlantısı vardır.

> **Bu rehber herkese açık bir depoda durur.** İçindeki isimler ve e-postalar uydurmadır (ör. Ayşe Yılmaz, `ornek@firat.edu.tr`). Rehbere gerçek kişi adı, e-posta, şifre, davet bağlantısı, sunucu bilgisi veya gerçek verinin ekran görüntüsü eklenmez. Ayrıntı: [Bu rehberi güncellerken](#bu-rehberi-güncellerken).

## İçindekiler

1. [Panele nereden girilir](#1-panele-nereden-girilir)
2. [Hesabınızı açmak](#2-hesabınızı-açmak)
3. [İki adımlı doğrulamayı (2FA) kurmak](#3-iki-adımlı-doğrulamayı-2fa-kurmak)
4. [Giriş yapmak](#4-giriş-yapmak)
5. [Telefonunuz kaybolursa veya değişirse](#5-telefonunuz-kaybolursa-veya-değişirse)
6. [Roller: kim ne yapabilir](#6-roller-kim-ne-yapabilir)
7. [Hesabım](#7-hesabım)
8. [Kullanıcılar ve teknik sorumlunun işleri](#8-kullanıcılar-ve-teknik-sorumlunun-işleri)
9. [İşlem kaydı](#9-işlem-kaydı)
10. [Kişisel veri (KVKK) kuralları](#10-kişisel-veri-kvkk-kuralları)
11. [Paneldeki ekranlar ve Yardım](#11-paneldeki-ekranlar-ve-yardım)
12. [Sık sorulanlar](#12-sık-sorulanlar)

---

## 1. Panele nereden girilir

Adres: **`panel.diyak.org.tr`**. Sitenin alt bilgisinde panelin bağlantısı yoktur; adres size davetle birlikte iletilir.

Panelde kendi kendine kayıt yoktur. Hesaplar yalnızca davetle açılır.

## 2. Hesabınızı açmak

1. Size "DİYAK Panel daveti" konulu bir e-posta gelir. İçindeki bağlantı **48 saat** geçerlidir ve **tek kullanımlıktır**.
2. Bağlantıyı açın. Hangi rolle ve hangi tarihe kadar davet edildiğiniz yazar.
3. Adınızı, soyadınızı ve şifrenizi girin.
   - Şifre en az **12 karakter** olmalı. Yaygın şifreler (ör. `sifre123456789`) ve yalnızca rakamdan oluşan şifreler kabul edilmez.
   - Uzun bir cümle iyi bir şifredir: `kahvaltida-iki-simit-yedim`.
4. "Hesabı aç"a basın. Sizi iki adımlı doğrulama kurulumu karşılar (sonraki bölüm).

Şifrenizi belirledikten hemen sonra "Davet bağlantısı geçersiz" görürseniz hesabınız büyük ihtimalle açılmıştır (form iki kez gönderilmiş olabilir): giriş sayfasından e-postanız ve şifrenizle girin, iki adımlı doğrulama kurulumu oradan devam eder. Henüz şifre belirlemediyseniz ve bağlantının süresi dolduysa sizi davet eden kişiden yeni bir davet isteyin. Davet bağlantısını kimseyle paylaşmayın; bağlantıyı açan kişi hesabı sizin adınıza açabilir.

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
- **Şifrenizi unuttuysanız** teknik sorumluya yazın. Teknik sorumlu e-postanıza 48 saat geçerli, tek kullanımlık bir **şifre belirleme bağlantısı** gönderir. Bağlantıyı açın, yeni şifrenizi iki kez yazın, ardından giriş sayfasından yeni şifrenizle girin. İki adımlı doğrulama değişmez: girişte yine telefonunuzdaki kodu yazarsınız. Hatalı denemeler yüzünden giriş kilitlendiyse şifreyi belirleyince kilit de kalkar. Bağlantıyı kimseyle paylaşmayın.
- Eski telefonunuz hâlâ elinizdeyse, sıfırlamadan sonra uygulamadaki eski "DİYAK Panel" hesabını silebilirsiniz.

## 6. Roller: kim ne yapabilir

Her rolün bir **bitiş tarihi** vardır, genellikle dönem sonu (bir sonraki Olağan Genel Kurul). Tarih geçince rol kendiliğinden düşer ve hiçbir yetki vermez. Yeni dönemde roller yeniden atanır. Bir kişinin birden çok rolü olabilir.

| Rol | Kimdir | Panelde ne yapar |
| --- | --- | --- |
| **Yönetim Kurulu** | Seçilmiş Yönetim Kurulu üyeleri | Yayına giden her şeyi onaylar; işlem kaydını görür. **Başkan** ve **Başkan Yardımcısı** ayrıca kişi davet eder, rol atar ve kaldırır, silme isteklerine karar verir |
| **Editör** | Birim üyeleri (iletişim, medya, etkinlik, proje) | Duyuru, form, ekip sayfası ve kaynak taslağı hazırlar ve onaya gönderir* |
| **Danışman** | Akademik danışman | Her şeyi görüntüler, işlem kaydını izler, değiştirmez |
| **Teknik sorumlu** | 1–2 kişi | Hesap bakımı: 2FA sıfırlama, giriş kilidi açma; ilk Başkan'ı ve başka teknik sorumluları davet etme. Sorun bildirimlerini alır. İçeriklere ve form yanıtlarına erişmez |

**Kimse kendi rolünü değiştiremez.** Başkan kendine rol veremez, kendi rolünü uzatamaz veya kaldıramaz; bunu Başkan Yardımcısı yapar (ya da tersi). Kimse kendi hesabını kapatamaz.

Menüde yalnızca açabildiğiniz ekranlar görünür.

## 7. Hesabım

Herkes görür. Burada:

- Rolleriniz ve bitiş tarihleri,
- 2FA cihazınız (ne zaman eklendiği, en son ne zaman kullanıldığı),
- Son giriş olaylarınız: başarılı girişler, hatalı denemeler, yeni cihazdan girişler, şifre değişiklikleri.

Tanımadığınız bir giriş veya hatalı deneme görürseniz şifrenizi değiştirin ve teknik sorumluya haber verin.

**Şifre değiştirmek:** Hesabım → **Şifremi değiştir**. Mevcut şifrenizi ve yeni şifrenizi iki kez girin. Şifre değişince diğer cihaz ve tarayıcılardaki oturumlarınız kapanır; e-postanıza bilgilendirme gider.

## 8. Kullanıcılar ve teknik sorumlunun işleri

Menüde **Kullanıcılar** yalnızca bu kişilere görünür. Ekranda üç liste vardır:

- **14 gün içinde bitecek roller:** dönem sonu yaklaşınca kimlerin yetkisinin düşeceğini gösterir. Ayrıca rol bitişinden 14 ve 3 gün önce Başkan ve Başkan Yardımcısı'na hatırlatma e-postası gider.
- **Hesaplar:** herkes ve etkin rolleri. Kapatılmış hesaplar "Kapalı" etiketiyle görünür.
- **Bekleyen davetler:** henüz kabul edilmemiş, süresi dolmamış davetler.

Kişi davet etme, rol atama ve kaldırma adımları panelde: **Yardım → Davet ve rol verme**. Unutulmaması gerekenler:

- Davet bağlantısı 48 saat geçerli ve tek kullanımlıktır; aynı e-postaya yeni davet gönderilirse eskisi geçersiz olur.
- Yönetim Kurulu rolünde **“Başkan”** veya **“Başkan Yardımcısı”** görev adı, kişiye davet ve rol atama yetkisi verir.
- Rolün bitişi genellikle dönem sonudur; görevi süren kişinin rolü yeni bitiş tarihiyle yeniden atanır.
- **İlk Başkan hesabı** panelden değil, teknik sorumlunun çalıştırdığı `manage.py ilk_yonetici` komutuyla açılır ([backend/README.md](../backend/README.md)).

### Hesabı kapatmak

Topluluktan ayrılan veya panele artık girmemesi gereken kişi için: kişi sayfası → **Hesabı kapat** → onay. Kişinin açık oturumları hemen sona erer. Kapatılan hesap panelden yeniden açılamaz; gerekirse teknik sorumlu açar.

### Yalnızca teknik sorumlu için

- **2FA'yı sıfırla:** telefonunu kaybeden kişi için ([5. bölüm](#5-telefonunuz-kaybolursa-veya-değişirse)). **Önce kişinin kimliğinden emin olun.** Kendi 2FA'nızı sıfırlayamazsınız; bunu diğer teknik sorumlu yapar.
- **Giriş kilidini aç:** art arda hatalı şifre nedeniyle kilitlenen hesap için. Kişi sayfasında "Giriş kilidi: Kilitli" yazıyorsa düğme görünür. Kişi şifresini hatırlıyorsa bu yeter.
- **Şifre belirleme bağlantısı gönder:** şifresini unutan kişi için ([5. bölüm](#5-telefonunuz-kaybolursa-veya-değişirse)). Kişi sayfası → düğme → onay. Kişinin e-postasına 48 saat geçerli, tek kullanımlık bir bağlantı gider; yeni şifreyi kişi kendisi belirler, siz görmezsiniz. Yalnızca kişi unuttuğunu size kendisi söylediyse gönderin. Yeniden gönderirseniz eski bağlantı geçersiz olur. Kendi hesabınız için gönderemezsiniz; Hesabım → Şifremi değiştir'i kullanın ya da diğer teknik sorumludan isteyin.
- **E-posta kotası:** ana ekranınızda panelin bugün, bu ay ve kredi döneminde kaç e-posta gönderdiği görünür. Sınıra yaklaşınca önce rol hatırlatmaları, sonra akşam özeti ve diğer bildirimler, en son sorun bildirimleri durur; davet, şifre belirleme ve güvenlik uyarıları sınır dolana kadar gider. Gönderilmeyenler İşlem kaydında "Kota nedeniyle gönderilmeyen e-posta" olarak görünür. Kredi azalınca ve kredinin süresi dolmadan önce size e-posta gelir; kredi alındıktan sonra yapılacaklar OPERASYON.md §10'da.
- **Sorun bildirimleri:** panelin her sayfasındaki **Sorun bildir** e-postayla etkin teknik sorumlulara gelir. E-postada sayfa yolu, kişi, saat ve tarayıcı bulunur. Bildirimde kişisel veri varsa sorunu çözdükten sonra e-postayı silin.

Bu işlemlerin hepsi işlem kaydına yazılır.

## 9. İşlem kaydı

Yönetim Kurulu, Danışman ve Teknik sorumlu görür. Kim, neyi, ne zaman yaptı:

- **Hesap olayları:** girişler, hatalı denemeler, yeni cihazdan girişler, davetler, rol atama ve kaldırmalar, hesap kapatmalar, 2FA sıfırlamaları, şifre belirleme bağlantıları, şifre değişiklikleri.
- **İçerik olayları:** onaya gönderme, onaylama, düzeltme isteme, yayımlama ve yayından kaldırma, silme ve silme istekleri, sıralama.
- **Form ve veri olayları:** formu açma ve kapama, yanıtları görüntüleme ve CSV indirme, yanıt silme, aydınlatma metni değişiklikleri, sorun bildirimleri (metni değil, yalnızca olayı).

Eyleme ve kişiye göre filtreleyebilirsiniz. Kayıtlar değiştirilemez ve silinemez; 1 yıl sonra kendiliğinden silinir. Kayıtta kişisel veri (form yanıtı, IP adresi) tutulmaz.

## 10. Kişisel veri (KVKK) kuralları

- **Form yanıtları kişisel veridir.** Yalnızca formun sahipleri, Yönetim Kurulu ve Danışman görür; başka formların sahipleri ve teknik sorumlu göremez. Yanıt tablosunun ekran görüntüsünü almayın. CSV dosyasını işiniz bitince silin ve kimseyle paylaşmayın. Görüntüleme ve indirme işlem kaydına yazılır.
- **Az veri isteyin.** Formda yalnızca aydınlatma metni onayı zorunludur; gereksiz soruları silin. Özel nitelikli veri (sağlık, din, TC kimlik numarası vb.) sorulmaz. Yönetim Kurulu formu onaylarken bunu kontrol listesiyle denetler.
- **Aydınlatma metni:** ziyaretçi formu gönderirken formun kullandığı sürümü onaylar ve yanıt o sürümle saklanır. Yanıt almış sürüm değiştirilemez, yeni sürüm açılır (Yönetim Kurulu; Formlar → Aydınlatma metinleri).
- **Açık rıza** (ör. fotoğrafların paylaşılması) her zaman isteğe bağlıdır; katılımın şartı yapılamaz.
- **Saklama süresi:** her yanıt, aydınlatma metnindeki süre dolunca her gece kendiliğinden silinir; tarih yanıt tablosunun üstünde yazar.
- **Kişi verilerinin silinmesini isterse** Yönetim Kurulu o yanıtı yanıt tablosundan siler; işlem kaydına kişinin adı değil, yanıt numarası yazılır. Yedeklerden de saklama süresi sonunda silinir ([OPERASYON.md](OPERASYON.md)).
- **Ekip sayfası:** kişinin fotoğrafı, e-postası ve bağlantıları ancak yazılı yayın onayıyla yayımlanır; onay tarihi girilmeyen kişi sitede görünmez.
- **Sorun bildir** ve e-postalarda form yanıtlarından veya kişilerden bilgi paylaşmayın; “#3 numaralı yanıt” gibi tarif edin.

## 11. Paneldeki ekranlar ve Yardım

| Ekran | Kimler | Panelde Yardım |
| --- | --- | --- |
| **Ana ekran** | Herkes | Onay bekleyenler, açık formlar, taslaklarım |
| **Duyurular** (etkinlikler dahil) | Editör, Yönetim Kurulu, Danışman (görür) | Etkinlik duyurusu ve kayıt formu; Onaya gönderme, geri çekme, düzeltme; Silme isteği ve iptal |
| **Formlar** ve **yanıtlar** | Editör, Yönetim Kurulu, Danışman (görür) | Form oluşturma; Yanıtları değerlendirme; Onaylama ve kontrol listesi |
| **Ekip** | Editör, Yönetim Kurulu | Ekip sayfası ve yeni dönem |
| **Kaynaklar** | Editör, Yönetim Kurulu, Danışman (görür) | Kaynak ekleme ve sıralama |
| **Kullanıcılar** | Başkan, Başkan Yardımcısı, Teknik sorumlu | Davet ve rol verme |
| **İşlem kaydı**, **Hesabım** | yukarıdaki bölümler | bu belge |

Ortak kural: yayına giden her şey (duyuru, form, ekip değişikliği, kaynak ve kaynak sırası) bir Yönetim Kurulu üyesinin panelde **Onayla**ya basmasıyla yayımlanır. E-postadaki bir bağlantıya tıklamak onay vermez. Onay bekleyen işler, silme ve düzeltme istekleri e-postayla anında değil, her akşam 18.00'de kişi başına tek bir özetle bildirilir; ana ekranda ise hemen görünür. Onaylanan içerik site yeniden derlendiğinde sitede görünür.

## 12. Sık sorulanlar

**Doğrulama uygulaması sürekli kod üretiyor, bir sorun mu var?**
Hayır. Uygulama her 30 saniyede yeni kod gösterir; panel yalnızca giriş sırasında sorar ([3. bölüm](#3-iki-adımlı-doğrulamayı-2fa-kurmak)).

**Menüde Duyurular yok.**
Duyurular Editör, Yönetim Kurulu ve Danışman rollerine açıktır. Teknik sorumlu içerik görmez. Rolünüzü Hesabım'da kontrol edin.

**Onayladığım içerik sitede görünmüyor.**
Site panelin içeriğini derlenirken okur; onaydan sonra site yeniden derlenince görünür. Uzun süre görünmüyorsa **Sorun bildir**.

**Eklediğim kişi sitede yok.**
Kişinin yazılı yayın onayı tarihi girilmemiş ya da ekip değişikliği henüz onaylanmamış.

**Bir sayfada "403" veya "yetkiniz yok" görüyorum.**
O ekran rolünüze açık değil ya da rolünüzün süresi dolmuş. Hesabım'da rollerinizi ve bitiş tarihlerini kontrol edin; gerekiyorsa Başkan veya Başkan Yardımcısı'na yazın.

**"Oturumunuzun süresi doldu" yazdı.**
1 saat hareketsiz kaldınız veya girişinizin üzerinden 8 saat geçti. Yeniden giriş yapın.

**Davet e-postası gelmedi.**
Gereksiz (spam) klasörüne bakın. Yoksa davet edenden e-postayı kontrol etmesini ve daveti yeniden göndermesini isteyin.

**Panel bir şeyi beklediğim gibi yapmıyor.**
Sol menünün altındaki **Sorun bildir** ile teknik sorumluya yazın.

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
