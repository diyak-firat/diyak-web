# Operasyon Rehberi: Veritabanı, Yedekleme ve Kurtarma

Bu rehber panelin çalıştığı sunucu için geçerlidir. Form yanıtları (etkinlik kayıtları, üyelik kayıtları, başvurular) topluluğun en önemli verisidir; kaybolması ya da sızması kabul edilemez. Bu belge o verinin nasıl korunacağını adım adım anlatır.

> **Yer tutucular repoda doldurulmaz.** Bu belge herkese açık bir repodadır. `diyak-sunucu.example`, kullanıcı adları ve yollar gibi yer tutucuları sunucudaki ve kendi bilgisayarınızdaki kopyada doldurun. Sunucu adresi, SSH kullanıcıları, VPN ayarları ve yedek anahtarlarının kimde olduğu gibi bilgiler ayrı bir private repoda (ör. `diyak-ops`) veya parola yöneticisinde tutulur. Git geçmişine bir kez giren bilgi silinse bile geçmişte kalır.

> **Agent'lar için:** Bu belgedeki komutları sunucuda sen çalıştırmazsın. Sunucuya bağlanmak, erişim bilgisi istemek veya yedek dosyası açmak yasaktır. Migration içeren işlerde kuralların AGENTS.md dosyasındadır.

## İçindekiler

1. [Genel bakış](#1-genel-bakış)
2. [Sunucudaki yerleşim](#2-sunucudaki-yerleşim)
3. [PostgreSQL kurulumu](#3-postgresql-kurulumu)
4. [Yedek anahtarları](#4-yedek-anahtarları)
5. [Otomatik yedekleme](#5-otomatik-yedekleme)
6. [Elle yedek ve yayın adımları](#6-elle-yedek-ve-yayın-adımları)
7. [Yedeği geliştiricinin bilgisayarına çekmek](#7-yedeği-geliştiricinin-bilgisayarına-çekmek)
8. [Geri yükleme provası (ayda bir)](#8-geri-yükleme-provası-ayda-bir)
9. [Arıza anında](#9-arıza-anında)
10. [İzleme ve bakım](#10-izleme-ve-bakım)
11. [Kontrol listesi](#11-kontrol-listesi)
12. [Deneme ortamı ve canlıya ilk geçiş](#12-deneme-ortamı-ve-canlıya-ilk-geçiş)

---

## 1. Genel bakış

PostgreSQL'i yönetilen bir hizmette değil, kendi VPS'imizde Docker içinde çalıştırıyoruz (karar: [DECISIONS.md K-13](DECISIONS.md)). Bu yüzden yönetilen hizmetlerin bizim yerimize yaptığı işleri kendimiz yaparız:

| İş | Nasıl |
| --- | --- |
| Yedek almak | Saatlik, günlük ve aylık otomatik yedek + her yayın öncesi elle yedek |
| Yedeği korumak | `age` ile şifreleme, sunucu dışına kopya, geliştirici bilgisayarına ek kopya |
| Yedeğin çalıştığından emin olmak | Ayda bir geri yükleme provası |
| Yedek alınamazsa haberdar olmak | healthchecks.io benzeri izleme servisi |
| Veritabanını korumak | İnternete kapalı port, güçlü şifre, SSH anahtarıyla giriş |

**3-2-1 kuralı:** Verinin 3 kopyası, 2 farklı yerde, 1'i sunucunun dışında:

```
1. Canlı veritabanı                   (VPS)
2. Şifreli yedekler                   (VPS, /yedek)                     ← hızlı geri dönüş
3. Şifreli yedeklerin kopyası         (geliştirici bilgisayarları)      ← sunucu giderse
4. Kalıcı uzak depo                   (üniversite depolama alanı vb.)   ← ileride
```

**Başlangıç dönemi:** Kalıcı bir uzak depo kurulana kadar sunucu dışındaki kopya, yedeklerin en az bir, mümkünse **iki** geliştiricinin bilgisayarına her gün çekilmesidir (bölüm 7, karar K-19). Uzak depo kurulunca 3. madde ek kopya olarak devam eder.

KVKK nedeniyle **tüm kopyalar yurt içinde** durur.

**Ne kadar veri kaybedebiliriz?** Saatlik yedek alındığı için en kötü durumda son bir saatin verisi. Yayın öncesi elle yedek alındığı için hatalı bir yayında kayıp sıfıra yakındır.

## 2. Sunucudaki yerleşim

```
/opt/diyak/                 Repo, docker-compose.yml ve Caddyfile
/opt/diyak/.env             Alan adları, COMPOSE_PROFILES=canli, SMTP vb. (repoya girmez; .env.example)
/opt/diyak/secrets/         db_password.txt, django_secret_key.txt (repoya girmez; root ve web konteyneri okur)
/opt/diyak/ops/
  ├── yedekle.sh            Yedek betiği (bölüm 5; repoda, git ile gelir)
  ├── yayinla.sh            Yayın betiği (bölüm 6; repoda, git ile gelir)
  ├── yedek.env             Uzak depo adı, izleme adresleri
  └── alicilar.txt          Yedeği açabilecek kişilerin AÇIK anahtarları
/yedek/                     Şifreli yedekler (root:yedek, 750)
```

İlk kurulumda yedek klasörü ve grubu oluşturulur:

```bash
sudo groupadd -f yedek
sudo mkdir -p /yedek /opt/diyak/ops
sudo chown root:yedek /yedek && sudo chmod 750 /yedek
sudo apt install age rclone rsync   # Debian/Ubuntu
```

**Swap (2 GB RAM'li sunucuda zorunlu):** Bellek beklenmedik biçimde dolarsa Linux rastgele bir işlemi, belki veritabanını kapatır. Swap varken sistem bunun yerine birkaç saniye yavaşlar. Ölçülen kullanım: bütün servisler yük altında yaklaşık 330 MB, yayın derlemesi +250 MB, tek görsel işleme en fazla ~215 MB (K-46); swap yalnızca beklenmeyen durum için.

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
echo 'vm.swappiness=10' | sudo tee /etc/sysctl.d/90-diyak.conf && sudo sysctl --system   # swap'e ancak gerekince düş
free -h                                                                                   # Swap satırı 2,0Gi
```

**Docker kayıtları** `docker-compose.yml` içinde servis başına 3 × 10 MB ile sınırlıdır (`x-kayit`); ayrıca ayar gerekmez. Sınırsız olsa gunicorn'un istek satırları diski aylar içinde doldururdu.

### Teknik erişim: VPN (WireGuard)

SSH ve Django Admin yalnızca VPN'den açılır; güvenlik duvarında dışarıya yalnızca 80, 443 ve 51820/udp açıktır. Sunucu VPN'de `10.8.0.1`, her kişi kendi adresini alır (`10.8.0.2`, `10.8.0.3` …). Yalnızca `10.8.0.0/24` tünelden geçer; kişinin diğer internet trafiği etkilenmez. Hangi adresin ve açık anahtarın kime ait olduğu parola yöneticisinde veya `diyak-ops`'ta tutulur, repoya yazılmaz.

VPN ile sunucu hesabı ayrıdır. Yalnızca VPN'i olan kişi Admin'e ulaşır (Admin ayrıca panel hesabı ve 2FA ister) ama sunucuya giremez. SSH için sunucuda ayrıca kendi kullanıcısı ve SSH anahtarı gerekir.

**Kişi ekleme**

1. Kişi kendi bilgisayarında WireGuard'ı kurar (Linux'ta `wireguard-tools`; Windows ve macOS'ta resmî uygulama) ve anahtar çiftini kendisi üretir. Gizli anahtar bilgisayarından çıkmaz; teknik sorumluya yalnızca açık anahtarını gönderir.

   ```bash
   (umask 077; wg genkey > istemci.key); wg pubkey < istemci.key   # çıkan satır açık anahtardır
   ```

2. Teknik sorumlu, VPN'e bağlıyken sunucuda kişiyi ekler. Tünel yeniden başlatılmaz, açık oturumlar kopmaz:

   ```bash
   sudo wg set wg0 peer <acik-anahtar> allowed-ips 10.8.0.<n>/32
   printf '\n[Peer]\n# <kisi>\nPublicKey = <acik-anahtar>\nAllowedIPs = 10.8.0.<n>/32\n' | sudo tee -a /etc/wireguard/wg0.conf >/dev/null
   sudo wg show wg0 peers   # yeni anahtar listede
   ```

3. Kişiye sunucunun açık anahtarı (`sudo cat /etc/wireguard/sunucu.pub`) ve adresi güvenli bir yoldan iletilir. Kişinin tünel ayarı:

   ```ini
   [Interface]
   Address = 10.8.0.<n>/32
   PrivateKey = <kendi gizli anahtari>

   [Peer]
   PublicKey = <sunucunun acik anahtari>
   Endpoint = <sunucu-adresi>:51820
   AllowedIPs = 10.8.0.0/24
   PersistentKeepalive = 25
   ```

   Linux'ta NetworkManager'a eklemek için: `nmcli connection import type wireguard file diyak.conf`, açmak için `nmcli connection up diyak`. Deneme: `ping 10.8.0.1`.

4. SSH erişimi de gerekiyorsa sunucuda kişiye ayrı bir kullanıcı açılır ve açık SSH anahtarı `~/.ssh/authorized_keys` dosyasına eklenir; `sudo` yetkisi yalnızca teknik sorumlulara verilir. SSH'nin ilk bağlantısında sunucunun parmak izi, teknik sorumlunun ilettiğiyle karşılaştırılır (`sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`).

**Django Admin'e VPN'den girmek:** Caddy Admin'i yalnızca `YONETIM_AGI` (`10.8.0.0/24`) adreslerinden gelen isteğe açar. Panel adresi normalde sunucunun herkese açık adresine çözülür; bu yüzden Admin'e girecek kişi kendi bilgisayarında panel adresini VPN adresine yönlendirir (`/etc/hosts`): `10.8.0.1 panel.<alan-adi>`. Bu satır varken panele yalnızca VPN açıkken ulaşılır.

**Kişi çıkarma** (görev devri, ayrılma, kaybolan bilgisayar):

```bash
sudo wg set wg0 peer <acik-anahtar> remove
sudo nano /etc/wireguard/wg0.conf   # kişinin [Peer] bölümünü sil; silinmezse sunucu yeniden başlayınca geri gelir
sudo deluser --remove-home <kullanici>   # sunucu hesabı varsa
```

**VPN bozulursa:** sağlayıcının web konsolundan sunucu kullanıcısının parolasıyla girilir (parola, parola yöneticisinde). `sudo systemctl status wg-quick@wg0` ve `sudo wg show` ile bakılır.

## 3. PostgreSQL kurulumu

```yaml
# docker-compose.yml (veritabanı kısmı)
services:
  db:
    image: postgres:17
    restart: unless-stopped
    environment:
      POSTGRES_DB: diyak
      POSTGRES_USER: diyak
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - pgdata:/var/lib/postgresql/data
    secrets: [db_password]
    healthcheck:
      test: ['CMD-SHELL', 'pg_isready -U diyak -d diyak']
      interval: 10s
      retries: 5
    # "ports" YOK: veritabanı internete açılmaz, yalnızca aynı ağdaki Django erişir.

volumes:
  pgdata:

secrets:
  db_password:
    file: ./secrets/db_password.txt
```

Kurallar:

- `ports:` satırı eklenmez. Veritabanına elle bakmak gerekirse sunucuya SSH ile girilip `docker compose exec db psql -U diyak diyak` kullanılır.
- Şifre ve Django anahtarı en az 32 karakter rastgele üretilir. Web konteyneri `uid 10001` ile çalıştığı için dosyalar bu gruba okunur yapılır (`chmod 600` ile web konteyneri başlayamaz); başka kimse okuyamaz:
  ```bash
  openssl rand -base64 32 > secrets/db_password.txt
  openssl rand -base64 48 > secrets/django_secret_key.txt
  sudo chown root:10001 secrets/*.txt && sudo chmod 640 secrets/*.txt
  ```
- **`docker compose down -v` asla çalıştırılmaz.** `-v` veritabanı volume'ünü siler.
- Sunucuya yalnızca SSH anahtarıyla girilir, parola ile giriş kapalıdır.

## 4. Yedek anahtarları

Yedekler kişisel veri içerdiği için [age](https://github.com/FiloSottile/age) ile şifrelenir. age'de iki tür anahtar vardır:

- **Açık anahtar** (`age1...`): Yalnızca şifreler. Sunucuda `alicilar.txt` içinde durur. Ele geçirilse bile yedeği açmaya yaramaz.
- **Gizli anahtar**: Yedeği açar. **Sunucuda asla durmaz.**

Kurulum, yedeği açabilecek **en az iki kişi** için yapılır (ör. teknik sorumlu ve başkan):

```bash
# Her kişi kendi bilgisayarında:
age-keygen -pq=false -o diyak-yedek-anahtari.txt # gizli anahtar üretir, açık anahtarı ekrana yazar
age -p -o diyak-yedek-anahtari.age diyak-yedek-anahtari.txt   # parola ile korur
shred -u diyak-yedek-anahtari.txt                # parolasız kopyayı siler
```

`-pq=false` klasik (X25519) anahtar üretir. age 1.3 ve sonrası varsayılan olarak kuantum sonrası anahtar (`age1pq1...`) üretir; sunucudaki age (Ubuntu 24.04, 1.1.1) bununla şifreleyemez, eski sürümle yedek açmak isteyen de açamaz.

Ekrana yazılan açık anahtar (`age1...`) sunucudaki `/opt/diyak/ops/alicilar.txt` dosyasına satır satır eklenir. Parolalı gizli anahtar dosyası ve parolası iki ayrı güvenli yerde saklanır (ör. parola yöneticisi). Biri kaybolursa diğer kişinin anahtarı yedekleri açmaya yeter.

**Dönem değişiminde:** Yeni sorumlular kendi anahtarlarını üretir, `alicilar.txt` güncellenir, ayrılanların açık anahtarı çıkarılır. Eski yedekler eski anahtarlarla şifreli kalır; saklama süresi dolunca kendiliğinden silinir.

## 5. Otomatik yedekleme

### Yedek türleri ve saklama süreleri

| Tür | Ne zaman | İçerik | Saklama |
| --- | --- | --- | --- |
| `saatlik` | Her saat başı +15 dk | veritabanı | 2 gün |
| `gunluk` | Her gece 03:00 | veritabanı + dosyalar | 14 gün |
| `aylik` | Her ayın 1'i 03:30 | veritabanı + dosyalar | 6 ay |
| `elle` | Her yayın ve riskli işlem öncesi | veritabanı + dosyalar | 30 gün |

Her yedek iki dosyadır: `<tür>_<tarih>[_not].dump.age` veritabanı, `<tür>_<tarih>[_not].medya.tar.age` panelden yüklenen dosyalar (`media` volume'ü: ekip fotoğrafları, kapaklar, metin görselleri, PDF'ler, gece görevinin 30 gün beklettiği `_silinenler/`). Dosyalar seyrek değiştiği için saatlik yedekte yoktur.

Saklama süreleri topluluğun kişisel veri saklama politikasıyla uyumlu olmalıdır: veritabanından silinen kişisel veri, yedeklerde bu süre kadar yaşamaya devam eder.

Veri küçük olduğu için (binlerce kayıt birkaç MB) sık ve tam yedek almak ucuzdur. Dosya arşivi her seferinde tamdır; `media` yüzlerce MB'ı geçerse (örneğin çok sayıda büyük PDF) artımlı yedeğe geçmek düşünülür.

### Yedek betiği

Betik repodadır: [`ops/yedekle.sh`](../ops/yedekle.sh) (sunucuda `/opt/diyak/ops/yedekle.sh`, git ile gelir; elle kopyalanmaz). Sırasıyla:

1. `alicilar.txt` yoksa veya boşsa durur: şifresiz yedek alınmaz.
2. Veritabanını `pg_dump` ile alır ve diske hiç şifresiz yazmadan `age` ile şifreler. Boş çıkarsa veya `pg_dump` hata verirse durur, yarım dosya bırakmaz.
3. Saatlik değilse `media` volume'ünü `tar` ile arşivleyip aynı şekilde şifreler. Web konteyneri kapalıyken de çalışır (geçici konteyner).
4. Dosyalara `640` izni ve `yedek` grubunu verir (bilgisayarlara çeken `yedekci` okuyabilsin, bölüm 7).
5. Uzak depo tanımlıysa kopyalar, saklama süresi dolanları (iki dosyayı birlikte) siler.
6. Başarılıysa izleme servisine sinyal gönderir.

Testi [`ops/yedekle_test.sh`](../ops/yedekle_test.sh) sahte `docker` ve `age` ile çalışır, her PR'da CI'da koşar. Betik değiştirilirse test de güncellenir.

`/opt/diyak/ops/yedek.env`:

```bash
UZAK=""                           # Başlangıçta boş. Kalıcı uzak depo kurulunca: "yurtici-depo:diyak-yedek"
IZLEME_URL_SAATLIK="https://hc-ping.com/<id>"
IZLEME_URL_GUNLUK="https://hc-ping.com/<id>"
IZLEME_URL_AYLIK="https://hc-ping.com/<id>"
```

### Zamanlama

`/etc/cron.d/diyak-yedek`:

```
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
15 * * * *  root  /opt/diyak/ops/yedekle.sh saatlik >> /var/log/diyak-yedek.log 2>&1
0  3 * * *  root  /opt/diyak/ops/yedekle.sh gunluk  >> /var/log/diyak-yedek.log 2>&1
30 3 1 * *  root  /opt/diyak/ops/yedekle.sh aylik   >> /var/log/diyak-yedek.log 2>&1
```

### Yedek alınamazsa nasıl haberimiz olur

healthchecks.io (ücretsiz planı yeterli) gibi bir serviste her yedek türü için bir "check" açılır ve adresi `yedek.env` dosyasına yazılır. Betik her başarılı yedekte o adrese istek atar. Beklenen sürede istek gelmezse servis teknik sorumluya ve başkana e-posta atar. Böylece yedek sessizce başarısız olamaz.

### Uzak depo

Başlangıç döneminde kullanılmıyor (K-19). Kalıcı çözüm olarak yurt içinde S3 uyumlu bir depolama, ikinci küçük bir VPS veya üniversite sunucusu olabilir. rclone bunların hepsiyle çalışır (`rclone config`). Mümkünse depoda **sürümleme (versioning)** açılır: sunucu ele geçirilip yedekler silinse bile eski sürümler kurtarılabilir.

## 6. Elle yedek ve yayın adımları

### Ne zaman elle yedek alınır

- Migration içeren **her** yayından önce
- Veritabanında toplu güncelleme, silme veya veri taşıma öncesi
- PostgreSQL sürüm yükseltmesi öncesi
- Sunucu taşıma veya büyük ayar değişikliği öncesi
- Emin olmadığınız her işlemden önce

```bash
sudo /opt/diyak/ops/yedekle.sh elle migration-oncesi
```

### Yayın betiği

Yayın betiği, **bekleyen migration varken son 15 dakikada alınmış elle yedek yoksa durur** ve canlıdaki hiçbir şeyi değiştirmez. Bu kural, işi bir agent'a bıraktığımızda ya da aceleyle yayın yaptığımızda yedeğin unutulmasını engeller.

Betik repodadır: [`ops/yayinla.sh`](../ops/yayinla.sh). Repo sunucuda `/opt/diyak` olduğu için yolu `/opt/diyak/ops/yayinla.sh`'tir; elle kopyalanmaz, `git` ile güncellenir. Sırasıyla:

1. Aynı anda ikinci bir yayın çalışıyorsa durur.
2. Şu anki sürümü not eder, `origin/main`'e geçer, imajları derler (`web` ve `gece`).
3. Bekleyen migration varsa planı gösterir ve `/yedek` altında son 15 dakikada alınmış, boş olmayan bir `elle_*.dump.age` veritabanı yedeği arar. Yoksa **durur** (saatlik ve günlük yedekler sayılmaz).
4. `migrate`, ardından `docker compose up -d` (web, gece, Caddy yeni sürümle başlar).
5. Panelin sağlık adresi 60 saniye içinde yanıt vermezse hata verir ve geri dönülecek sürümü yazar (bölüm 9-B).
6. `check --deploy`.
7. Etiketsiz kalan eski imajları ve bir haftadan eski derleme önbelleğini siler, diskin doluluğunu yazar. Geri dönüş eski imaja değil git'e dayanır (bölüm 9-B, önceki sürümden yeniden derlenir); son haftanın önbelleği bu derlemeyi hızlı tutar. Yalnızca başarılı yayından sonra çalışır.

Durdurulduğunda kod yeni sürümdedir ama çalışan konteynerler eski sürümdür; elle yedekten sonra betik yeniden çalıştırılır.

Betiğin testi [`ops/yayinla_test.sh`](../ops/yayinla_test.sh) gerçek Docker ve git yerine sahte komutlarla çalışır ve her PR'da CI'da koşar (yedeksiz, eski, boş ve saatlik yedekle migrate'in çalışmadığı denenir). Betik değiştirilirse test de güncellenir.

### Yayın sırası (özet)

1. PR birleşti, staging'de denendi.
2. `sudo /opt/diyak/ops/yedekle.sh elle migration-oncesi`
3. `sudo /opt/diyak/ops/yayinla.sh`
4. Siteyi açıp kritik akışları (giriş, başvuru formu, admin) kontrol et.
5. Sorun varsa [bölüm 9-B](#b-hatalı-yayın-veya-migration).

## 7. Yedeği geliştiricinin bilgisayarına çekmek

Son yedekler (veritabanı ve dosya arşivi) bir yönetim üyesinin veya teknik sorumlunun bilgisayarına her gün çekilir. Aşağıdaki betik `*.age` desenleriyle ikisini birlikte çeker; dosya arşivi her gün tam olduğundan bilgisayarda 14 günlük + aylık arşivler kadar yer tutar.

**Başlangıç döneminde bu, sunucu dışındaki tek kopyadır** (K-19). Bilgisayar kapalı, kayıp ya da bozuk olabileceği için:

- Mümkünse **iki kişinin** bilgisayarına çekilir. Sunucu tarafında her biri için ayrı bir anahtar satırı eklenir.
- Her başarılı çekme bir izleme servisine sinyal gönderir. 2 gün boyunca hiçbir bilgisayar çekmezse teknik sorumluya e-posta gider (aşağıdaki betik).
- Kalıcı bir uzak depo kurulunca bu kopya ek kopya olarak devam eder.

### Şartlar (KVKK)

Veri yurt içinde kalsa da kişisel bir cihazda kişisel veri saklanmış olur. KVKK belirli bir yöntem saymaz ama "uygun güvenlik düzeyi" ve "gerektiği kadar saklama" ister. Bunu karşılayan asgari kurallar:

- **Bilgisayara yalnızca şifreli `.age` dosyaları gelir.** Betik zaten böyle çalışır; asıl koruma budur.
- **Yedeği açan gizli anahtar aynı bilgisayarda parolasız durmaz** (bölüm 4). Anahtar başka yerdeyse veya parola korumalıysa, bilgisayar çalınsa bile dosyalar okunamaz.
- **Kopya kimdeyse yazılı olarak bilinir:** Yönetim Kurulu'na tek satırlık bir bildirim yeterli (toplantı notu veya e-posta). Bu, kopyayı topluluk adına tuttuğunuzu gösterir ve sizi kişisel olarak korur.
- **Görev bitince silinir:** `~/diyak-yedek` klasörü ve `~/.ssh/diyak_yedek` anahtarı silinir, sunucudaki `authorized_keys` satırı kaldırılır. Görev süresince eski yedekler betik tarafından zaten otomatik siliniyor.

Disk şifreleme (LUKS, FileVault, BitLocker) genel olarak önerilir ama yedekler zaten şifreli olduğu ve anahtar parolasız durmadığı sürece bu iş için zorunlu değildir.

### Neden "çekme" (pull) yöntemi

Bilgisayar yedeği sunucudan kendisi çeker, sunucu bilgisayara bir şey göndermez. Böylece:

- Sunucunun geliştiricinin bilgisayarına erişimi olmaz. Sunucu ele geçirilse bile bilgisayara ulaşılamaz.
- Bilgisayar kapalıyken iş kaçmaz, açıldığında tamamlanır.
- Bilgisayardaki anahtar sunucuda **yalnızca `/yedek` klasörünü okuyabilir**. Komut çalıştıramaz, dosya silemez.
- Çekme **VPN üzerinden** yapılır (bölüm 2, "Teknik erişim"): SSH dışarıya kapalıdır, anahtar da yalnızca VPN ağından (`from="10.8.0.0/24"`) kabul edilir. Çeken bilgisayarda VPN her açılışta bağlanacak şekilde ayarlanır (`nmcli connection modify diyak connection.autoconnect yes`); betik VPN kapalıysa önce onu açmayı dener.

### Sunucu tarafı (bir kez)

```bash
sudo useradd --system --create-home --shell /bin/bash --groups yedek yedekci

sudo -u yedekci mkdir -p ~yedekci/.ssh
# Geliştiricinin AÇIK SSH anahtarı, yalnızca /yedek'i salt okunur görecek şekilde eklenir.
# rrsync, rsync paketiyle gelir; yolu `which rrsync` ile doğrulayın.
echo 'from="10.8.0.0/24",command="/usr/bin/rrsync -ro /yedek/",restrict ssh-ed25519 AAAA... gelistirici-adi' \
  | sudo -u yedekci tee -a ~yedekci/.ssh/authorized_keys
sudo chmod 600 ~yedekci/.ssh/authorized_keys
```

### Bilgisayar tarafı (Linux)

Yalnızca bu iş için ayrı bir SSH anahtarı üretin:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/diyak_yedek -C "diyak-yedek-$(whoami)"   # parolasız: zamanlayıcı çalıştırır
# ~/.ssh/diyak_yedek.pub içeriğini teknik sorumluya gönderin (yukarıdaki authorized_keys satırı)
```

`~/bin/diyak-yedek-cek.sh`:

```bash
#!/usr/bin/env bash
# Sunucudaki şifreli DİYAK yedeklerini bu bilgisayara çeker.
set -euo pipefail
SUNUCU="yedekci@10.8.0.1"                   # sunucunun VPN adresi
HEDEF="$HOME/diyak-yedek"
mkdir -p "$HEDEF" && chmod 700 "$HEDEF"

# VPN kapalıysa aç (NetworkManager'daki bağlantının adı)
if ! ping -c 1 -W 3 10.8.0.1 >/dev/null 2>&1; then
  nmcli connection up diyak >/dev/null 2>&1 || true
  sleep 3
fi

# Günlük, aylık ve elle alınan yedekleri çek (saatlikler gereksiz).
# --delete KULLANILMAZ: sunucuda yedekler silinirse buradaki kopyalar kalmalı.
rsync -a \
  --include='gunluk_*.age' --include='aylik_*.age' --include='elle_*.age' --exclude='*' \
  -e "ssh -i $HOME/.ssh/diyak_yedek -o BatchMode=yes -o IdentitiesOnly=yes -o IdentityAgent=none" \
  "$SUNUCU:" "$HEDEF/"

# Saklama sürelerini burada da uygula (KVKK)
find "$HEDEF" -name 'gunluk_*.age' -mtime +14  -delete
find "$HEDEF" -name 'elle_*.age'   -mtime +30  -delete
find "$HEDEF" -name 'aylik_*.age'  -mtime +186 -delete

# En yeni günlük yedek 2 günden eskiyse uyar
if [ -z "$(find "$HEDEF" -name 'gunluk_*.age' -mtime -2 | head -n 1)" ]; then
  notify-send -u critical "DİYAK yedek" "Son 2 günde yeni günlük yedek gelmedi." 2>/dev/null || true
  echo "UYARI: Son 2 günde yeni günlük yedek yok." >&2
  exit 1
fi

# Başarılı çekme sinyali (healthchecks.io'da "yedek-cekme" check'i, 2 gün süreli)
IZLEME_URL_CEKME="https://hc-ping.com/<id>"   # TODO
curl -fsS -m 10 --retry 3 "$IZLEME_URL_CEKME" > /dev/null || true
```

```bash
chmod +x ~/bin/diyak-yedek-cek.sh
```

Her gün otomatik çalışması için systemd kullanıcı zamanlayıcısı:

`~/.config/systemd/user/diyak-yedek.service`

```ini
[Unit]
Description=DİYAK yedeklerini sunucudan çek

[Service]
Type=oneshot
ExecStart=%h/bin/diyak-yedek-cek.sh
```

`~/.config/systemd/user/diyak-yedek.timer`

```ini
[Unit]
Description=DİYAK yedeklerini günde bir kez çek

[Timer]
OnCalendar=*-*-* 10:00
Persistent=true
RandomizedDelaySec=15m

[Install]
WantedBy=timers.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now diyak-yedek.timer
systemctl --user list-timers diyak-yedek.timer   # bir sonraki çalışma zamanı
journalctl --user -u diyak-yedek.service         # son çalışmaların kaydı
```

`Persistent=true` sayesinde bilgisayar 10:00'da kapalıysa iş, bir sonraki açılışta yapılır. macOS veya Windows kullanan biri için aynı betik launchd veya Görev Zamanlayıcı ile çalıştırılabilir.

## 8. Geri yükleme provası (ayda bir)

Hiç denenmemiş yedek, çalıştığı bilinmeyen yedektir. Prova **canlı veritabanına dokunmadan**, yedeği çeken bilgisayarda geçici bir Docker PostgreSQL'e yapılır. Gizli anahtar sunucuya hiç gitmez.

Repodaki `ops/geri_yukleme_provasi.sh` betiği bütün adımları yapar:

1. Geçici bir PostgreSQL 17 konteyneri (`diyak-prova`) başlatır.
2. En yeni günlük yedeği (`~/diyak-yedek/gunluk_*.dump.age`) açar ve `pg_restore --exit-on-error` ile yükler; bir hata olursa durur.
3. Tablo sayısını ve önemli tabloların kayıt sayılarını yazar (migration, kullanıcı, rol, form, yanıt, aydınlatma metni, işlem kaydı). Kayıtların kendisini yazmaz.
4. Aynı yedeğin dosya arşivini (`*.medya.tar.age`) açar ve içindeki dosya sayısını yazar.
5. Bitince, hata olsa da, konteyneri siler: içinde kişisel veri vardır.

```bash
# Repo klasöründe:
ops/geri_yukleme_provasi.sh                                            # en yeni günlük yedek
ops/geri_yukleme_provasi.sh ~/diyak-yedek/aylik_2027-01-01_0330.dump.age  # belirli bir yedek

# Anahtar veya yedekler başka yerdeyse:
ANAHTAR=~/anahtarlar/diyak-yedek-anahtari.age YEDEKLER=~/diyak-yedek ops/geri_yukleme_provasi.sh
```

Varsayılanlar: anahtar `~/diyak-yedek-anahtari.age` (§4), yedekler `~/diyak-yedek` (§7). age anahtar parolasını iki kez sorar (veritabanı ve dosya arşivi).

**Sonuç mantıklı mı?** Migration sayısı repodaki migration sayısıyla, kullanıcı ve form sayıları paneldekiyle, dosya sayısı panelde yüklenenlerle uyumlu olmalı. Bir tablonun karşısında `YOK` yazıyorsa ya tablo adı değişmiştir (betikteki `TABLOLAR` listesi güncellenir) ya da yedek eksiktir.

Prova sonucu (tarih, yedek adı, kayıt sayıları, sorun) STATUS.md'deki "Operasyon kayıtları" bölümüne bir satır olarak yazılır.

## 9. Arıza anında

Önce sakin olun ve **hiçbir şeyi silmeyin.** Canlı veritabanına bir şey yapmadan önce, mümkünse o anki halinin de elle yedeğini alın (`yedekle.sh elle ariza-ani`): sonradan bir kaydın neden kaybolduğunu anlamak için gerekebilir.

### A. Yanlışlıkla silinen veya bozulan kayıt

Tüm veritabanı geri **yüklenmez**, yoksa o andan sonraki tüm kayıtlar kaybolur. Bunun yerine:

1. Kaydın sağlam olduğu en yakın yedeği bölüm 8'deki gibi **ayrı bir prova veritabanına** açın.
2. İlgili kaydı bulun (`psql` ile).
3. Yalnızca o kaydı canlı veritabanına geri ekleyin (Django Admin, Django shell veya `psql`).
4. Kaydın görseli veya PDF'i varsa bölüm E'deki gibi yerine koyun.

### B. Hatalı yayın veya migration

1. Siteyi bakıma alın: `docker compose stop web`
2. Yayından hemen önce alınan `elle_*_migration-oncesi` yedeğini bulun.
3. Gizli anahtar sunucuya gitmeden, yedeği kendi bilgisayarınızda açıp sunucuya akıtın:
   ```bash
   age -d -i ~/diyak-yedek-anahtari.age elle_2027-03-01_1405_migration-oncesi.dump.age \
     | ssh yonetici@diyak-sunucu.example \
       'cd /opt/diyak && docker compose exec -T db pg_restore -U diyak -d diyak --clean --if-exists'
   ```
4. Önceki sürüme dönün: `git checkout --detach <önceki-commit>` → `docker compose up -d --build`
5. Geri gelen kayıtların gece göreviyle taşınmış görsel ve PDF'lerini yerine koyun (bölüm E, 2–3. adımlar).
6. Siteyi kontrol edip açın. Yedek ile arıza arasında girilen kayıtlar kaybolmuş olabilir; bunu yönetime bildirin.

### C. Sunucu tamamen gitti

1. Yeni VPS açın (yurt içi), Docker kurun, repoyu `/opt/diyak` altına klonlayın.
2. `secrets/db_password.txt` ve `ops/` dosyalarını yeniden oluşturun.
3. `docker compose up -d db`
4. En yeni yedeği geliştirici bilgisayarından (kalıcı uzak depo kurulduysa oradan) alın ve B-3'teki gibi geri yükleyin. Aynı tarihli dosya arşivini de `media` volume'üne açın:
   ```bash
   age -d -i ~/diyak-yedek-anahtari.age gunluk_2027-03-01_0300.medya.tar.age \
     | ssh yonetici@diyak-sunucu.example \
       'cd /opt/diyak && docker compose run --rm --no-deps -T --entrypoint tar web -C /app/media -xf -'
   ```
5. `docker compose up -d`, ardından DNS kaydını yeni sunucuya yönlendirin.
6. Yedek zamanlamasını (bölüm 5) yeniden kurun.

### D. Sunucu ele geçirildi şüphesi

1. Sunucuyu ağdan ayırın ya da kapatın.
2. Tüm şifreleri ve anahtarları değiştirin (veritabanı, SSH, sağlayıcı hesapları, Django `SECRET_KEY`).
3. C'deki gibi temiz bir sunucuya, ele geçirmeden **önceki** bir yedekten kurun.
4. KVKK gereği kişisel veri ihlali olabileceği için Yönetim Kurulu, danışman ve SKS'ye hemen haber verin. Kişisel Verileri Koruma Kurulu'na bildirim süresi kısadır (72 saat); kararı veri sorumlusu verir.

### E. Kaybolan görsel veya PDF

Gece görevi, hiçbir kayıtta geçmeyen ve 7 günden eski yüklenmiş dosyaları hemen silmez: `media/_silinenler/<tarih>/` altına taşır, **30 gün** sonra kalıcı siler ([PANEL.md §8](PANEL.md#gece-görevleri)). Bir kayıt geri getirildiğinde (bölüm A, B) dosyası büyük olasılıkla oradadır.

1. Veritabanını geri yükleyin veya kaydı geri ekleyin (bölüm A, B).
2. Yerine konacak dosyaları listeleyin; yalnızca bir kayıtta yeniden geçen dosyalar listelenir:
   ```bash
   docker compose exec web python manage.py silinen_dosyalari_geri_al
   ```
3. Liste doğruysa taşıyın:
   ```bash
   docker compose exec web python manage.py silinen_dosyalari_geri_al --uygula
   ```
4. Görseller sitede derleme sırasında kopyalandığı için siteyi yeniden derletin: Cloudflare Pages'te son derlemeyi "Retry deployment" ile yeniden başlatın.

30 günden eski dosya için tek kaynak `media` yedeğidir (STATUS: yedeğe `media` volume'ünün eklenmesi).

## 10. İzleme ve bakım

- **Erişim:** UptimeRobot (ücretsiz plan, topluluğun hesabı) 5 dakikada bir `https://diyak.org.tr/`, `https://panel.diyak.org.tr/api/saglik/` ve üyelik formunun sayfasını (`https://form.diyak.org.tr/kayit/uyelik-kaydi/`; form kapatılınca izleyici duraklatılır) denetler; erişilemezse topluluğun adresine e-posta gider (teknik sorumlu bu adresi izler; görev devrinde bu düzen gözden geçirilir). Sağlık adresi ve kayıt sayfaları GET ve HEAD kabul eder; sağlık adresi veritabanına ulaşamazsa 503 döner.
- **E-posta kotası** (K-49): sağlayıcının sınırları sunucudaki `.env`'de (`EPOSTA_GUNLUK_SINIR`, `EPOSTA_AYLIK_SINIR`, `EPOSTA_KREDI`, `EPOSTA_KREDI_TARIHI`, `EPOSTA_KREDI_HATIRLATMA`). Kullanım panelin ana ekranında (teknik sorumlu), gönderilmeyen e-postalar İşlem kaydında (`Kota nedeniyle gönderilmeyen e-posta`). Ayda bir sağlayıcının panelindeki kalan krediyle karşılaştırılır; fark varsa `EPOSTA_KREDI`'ye sağlayıcıdaki kalan kredi, `EPOSTA_KREDI_TARIHI`'ne bugünün tarihi yazılır. Kredi satın alınınca sınırlar kullanımın çok üstüne çıkıyorsa beş değer de boşaltılır. Değişiklikten sonra: `cd /opt/diyak && sudo docker compose up -d web gece`.
- **Disk:** %80'i geçince uyarı gelsin. Disk dolarsa PostgreSQL yazmayı durdurur ve yeni başvurular kaydedilemez. Yer kaplayanlar: `docker system df` (imajlar, önbellek, volume'ler), `du -sh /yedek` (yedekler; dosya arşivleri yaklaşık 30 tam kopya). Yayın betiği eski imajları kendisi temizler; elle: `docker image prune -f && docker builder prune -f --filter until=168h`.
- **Bellek:** `free -h` ve `docker stats --no-stream`. Swap sürekli kullanılıyorsa paket yükseltilir.
- **Küçük sürüm güncellemeleri:** `docker compose pull db && docker compose up -d db` (ayda bir, öncesinde elle yedek).
- **Büyük sürüm geçişi** (ör. 17 → 18): Önce deneme ortamında denenir (bölüm 12). Elle yedek alınır, yeni sürümle boş bir veritabanı açılıp yedek geri yüklenir. Yılda bir planlı iş olarak STATUS.md'ye yazılır.
- **Log:** `/var/log/diyak-yedek.log` ayda bir göz atılır.

## 11. Kontrol listesi

| Ne zaman | İş | Kim |
| --- | --- | --- |
| Her saat / gece / ay | Otomatik yedek, şifreleme, uzak kopya, izleme sinyali | Sunucu (cron) |
| Her gün | Yedeği bilgisayara çekme, izleme sinyali | Geliştirici bilgisayarları (systemd) |
| Her değişiklikte | Önce deneme ortamında dene (bölüm 12) | Değişikliği yapan kişi |
| Her migration ve riskli işlem öncesi | `yedekle.sh elle <not>` | Yayını yapan kişi |
| Ayda bir | Geri yükleme provası, sonucu STATUS.md'ye yaz | Teknik sorumlu |
| Ayda bir | Disk, log ve izleme servisine göz at | Teknik sorumlu |
| Dönem başında | Yedek anahtarlarını, `alicilar.txt`'yi, bilgisayar kopyası listesini ve erişimleri yeni yönetimle güncelle | Teknik sorumlu + başkan |

## 12. Deneme ortamı ve canlıya ilk geçiş

Başlangıçta tek bir sunucu kullanıyoruz (K-19). Değişiklikleri gerçek kullanıcılara ulaşmadan denemek için aynı sunucuda, canlı ortamdan tamamen ayrı bir **deneme ortamı** çalışır.

### Yerleşim

```
Ana sunucu (4 GB)
├── /opt/diyak           canlı ortam    panel.<alan-adi>          gerçek veri, hep açık        ~1,5 GB
└── /opt/diyak-deneme    deneme ortamı  deneme-panel.<alan-adi>   sahte veri, yalnızca denerken ~1 GB
```

| | Canlı | Deneme |
| --- | --- | --- |
| Docker Compose proje adı | `diyak` | `diyak-deneme` |
| Veritabanı, Redis | kendi volume'leri | kendi volume'leri (ayrı) |
| Şifreler, `SECRET_KEY`, `.env` | kendi | **ayrı**, canlıdakilerle aynı olamaz |
| Veri | gerçek | **yalnızca sahte veri** |
| E-posta | gerçek gönderim | **gönderilmez**: konsola yazılır ya da Mailpit'te toplanır |
| Site bağlantısı | canlı siteyi yeniden derletir | canlı siteyi derletmez; kendi önizleme sitesine bağlanır |
| Erişim | internete açık (2FA ile) | yalnızca VPN üzerinden |
| Yedek | saatlik/günlük/aylık | yok (veri atılabilir) |
| Arama motorları | açık | `noindex` |

**Tek ters vekil sunucu:** Caddy yalnızca canlı ortamda çalışır. Deneme ortamının web servisi ortak bir Docker ağına (`proxy`) bağlanır, Caddy `deneme-panel.` adresini ona yönlendirir. Deneme ortamı kapalıyken bu adres hata verir, bu normaldir.

### Deneme ortamını açma, kapama, sıfırlama

`/opt/diyak/ops/deneme.sh`:

```bash
#!/usr/bin/env bash
# Deneme ortamını yönetir. Kullanım: deneme.sh <ac|kapat|sifirla> [branch]
set -euo pipefail
cd /opt/diyak-deneme
DC=(docker compose -p diyak-deneme)

case "${1:-}" in
  ac)
    git fetch origin
    git checkout --detach "origin/${2:-main}"
    "${DC[@]}" up -d --build
    "${DC[@]}" run --rm web python manage.py migrate
    echo "Deneme ortamı açık: https://deneme-panel.<alan-adi> (VPN gerekir)"
    ;;
  kapat)
    "${DC[@]}" down              # veri kalır
    ;;
  sifirla)
    # Yalnızca deneme ortamının volume'lerini siler. Canlı ortama dokunamaz:
    # proje adı ve klasör sabittir.
    "${DC[@]}" down -v
    "${DC[@]}" up -d --build
    "${DC[@]}" run --rm web python manage.py migrate
    "${DC[@]}" run --rm web python manage.py sahte_veri   # PANEL.md A1'de yazılacak komut
    ;;
  *)
    echo "Kullanım: deneme.sh <ac|kapat|sifirla> [branch]" >&2; exit 2 ;;
esac
```

`docker compose down -v` yalnızca bu betik içinde ve yalnızca `diyak-deneme` projesi için kullanılır. Canlı ortamda asla (bölüm 3).

### Kurallar

- **Deneme ortamına gerçek veri kopyalanmaz.** Canlı yedekler deneme ortamına geri yüklenmez. Sahte veri `sahte_veri` komutuyla üretilir.
- **Deneme ortamı gerçek e-posta göndermez.** Aksi halde gerçek kişilere davet veya kayıt onayı gidebilir.
- **Başvuru ve kayıt dönemlerinde deneme ortamı kapalı tutulur**, bellek canlı ortama kalır.
- Deneme ortamı canlıyı yavaşlatmaya başlarsa veya sürekli açık kalması gerekirse ikinci bir sunucuya taşınır. İçindeki veri atılabilir olduğu için taşıma zahmetsizdir.

### Her değişikliğin yolu

```
yerel (Docker, sahte veri) → PR + inceleme → deneme ortamı (ac, dene, kapat) → elle yedek → canlı (yayinla.sh)
```

### Canlıya ilk geçiş

**1. Hazırlık (deneme ortamında)**
- [x] Hesap açma, davet, 2FA, duyuru, form, onay ve yanıt akışları sahte hesaplarla uçtan uca denendi. (İlk geçişte deneme ortamı yoktu; yerelde ve sessiz açılışta canlıda denendi, 2026-12.)
- [x] Yetkisiz erişim testleri geçiyor, `manage.py check --deploy` temiz. (Her PR'da CI'da.)
- [x] Yedek betiği deneme veritabanıyla çalıştırıldı, geri yükleme provası (bölüm 8) yapıldı. (Yerel tanıtım verisiyle; canlı yedekle ilk prova 2026-12-15.)

**2. Canlı ortamın kurulması**
- [x] Alan adı, `panel.` alt alan adı ve TLS sertifikası çalışıyor.
- [x] Teknik erişim için VPN (WireGuard) kuruldu; Django Admin ve SSH yalnızca VPN'den erişilebiliyor.
- [x] Canlı `.env` ve `secrets/` dosyaları oluşturuldu (deneme ortamınınkilerden farklı).
- [ ] Yedek anahtarları en az iki kişi için üretildi, `alicilar.txt` dolduruldu (bölüm 4). (Şimdilik tek anahtar; ikincisi STATUS.md'de, C.)
- [x] Otomatik yedek ve cron çalışıyor, izleme servisi sinyal alıyor (bölüm 5).
- [x] Yedekler en az bir, mümkünse iki geliştirici bilgisayarına çekiliyor ve çekme sinyali geliyor (bölüm 7). (Şimdilik bir bilgisayar.)
- [x] E-posta gönderimi test edildi (bir test hesabına davet).
- [x] Aydınlatma metni ve açık rıza metni hukuk birimiyle hazırlandı ve panele girildi. (Fırat Üniversitesi'nin öğrenci topluluğu üyesi aydınlatma metni, bütün formlarda.)

**3. İlk hesap**
- [x] Canlı veritabanı boş olarak başlatıldı (`migrate`). İçinde hiç test verisi yok.
- [x] Teknik sorumlu `manage.py ilk_yonetici` ile Başkan hesabını açtı.
- [x] Başkan ilk girişte 2FA'yı kurdu, Başkan Yardımcısı'nı ve diğer Yönetim Kurulu üyelerini davet etti; onlar da birim üyelerini davet etti. (Davet zinciri çalışıyor; kalan üyeler sessiz açılışta davet ediliyor.)
- [x] İlk elle yedek alındı: `sudo /opt/diyak/ops/yedekle.sh elle ilk-kurulum`

**4. Sessiz açılış (1–2 hafta)**
- Panel yalnızca ekip tarafından kullanılır: duyurular yazılır, ekip sayfası doldurulur, bir deneme formu ekip içinde doldurulur.
- Herkese açık formlar henüz duyurulmaz. Sorunlar gerçek kullanıcılar gelmeden yakalanır.
- Ekip içi deneme formunun yanıtları gerçek kişilere ait olduğu için diğer yanıtlar gibi korunur ve saklama süresi sonunda silinir.

**5. Açılış**
- İlk herkese açık form ve duyuru yayımlanır. İlk hafta yedekler, izleme ve hata kayıtları her gün kontrol edilir.
