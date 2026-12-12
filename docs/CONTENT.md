# İçerik Rehberi

Duyurular (gündem), blog yazıları, etkinlik formları, ekip sayfası ve kaynaklar **yönetim panelinden** hazırlanır; nasıl yapılacağı panelin Yardım sayfalarında ve [PANEL-KULLANIM.md](PANEL-KULLANIM.md) dosyasında anlatılır. Kod bilmek gerekmez.

Bu belge geliştiriciler içindir: site içeriği panelden nasıl okur, panel yokken hangi dosyalar kullanılır ve repoda kalan içerik (belgeler, logolar, site ayarları) nasıl değiştirilir.

## Panelden gelen içerik (K-38)

Gündem, blog, ekip ve kaynaklar panelden yönetilir. Site derlenirken `DIYAK_API` ortam değişkeni tanımlıysa bu bölümler panelin API'sinden okunur ve aşağıdaki dosyalar kullanılmaz. Tanımlı değilse (ör. yerel geliştirme, GitHub Actions) site dosyalardan derlenir.

```bash
cd frontend
DIYAK_API=http://localhost:8000 npm run build                       # yerel panelden
DIYAK_API=https://panel.<alan-adi> DIYAK_API_ZORUNLU=1 npm run build  # canlı: API'ye ulaşılamazsa derleme durur
# Kayıt bağlantıları ("Üye kayıt formu") form.<alan-adi>'ne gider; adres DIYAK_API'den üretilir,
# farklıysa DIYAK_KAYIT_ADRESI ile verilir. Hiçbiri yoksa yerel panel (http://localhost:8000).
```

`npm run dev` ile çalışırken görseller ve PDF'ler panelin adresinden gösterilir; `npm run build` onları `dist/medya/` altına kopyalar.

Paneldeki özellikleri ve sitedeki karşılıklarını tanıtmak için yerelde sahte içerik kurulabilir (duyurular, etkinlikler, formlar ve yanıtlar, kaynaklar ve ekip **silinir**; önce yedek alın):

```bash
docker compose exec -T db pg_dump -U diyak -Fc diyak > yerel_yedek_$(date +%Y%m%d_%H%M).dump
docker compose run --rm web python manage.py tanitim_verisi --sil-ve-kur
```

**İçeriği olmayan bölüm sitede görünmez (K-43).** Panelde yayımlanmış gündem gönderisi, blog yazısı, kaynak veya ekip üyesi yoksa o bölümün sayfası, RSS beslemesi, menü bağlantısı ve sitedeki diğer bağlantıları hiç oluşmaz; "yakında" yazısı yoktur. İlk içerik yayımlanınca site yeniden derlenir ve bölüm kendiliğinden açılır. Araştırma ve Hakkımızda sabit metin olduğu için her zaman görünür.

Panelde yayımlanan içeriğin sitede göründüğünü yerelde görmek için repo kökünde `python3 araclar/yerel_site.py` çalıştırın: site http://localhost:4400 adresinde sunulur ve panelde bir şey yayımlanınca birkaç saniye içinde yeniden derlenir.

## Repodaki örnek dosyalar

Aşağıdaki dosyalar yalnızca panel yokken (yerel geliştirme, CI) kullanılır ve yer tutucu örnekler içerir (`ornek: true`). Gerçek içerik bu dosyalara değil panele girilir. Biçimleri sitenin beklediği şemayı gösterir; şema değişirse burası da güncellenir.

### GitHub'da tarayıcıdan düzenleme

1. Repoda ilgili dosyayı açın.
2. Sağ üstteki kalem simgesine ("Edit this file") basın. Yeni dosya için klasöre girip **Add file → Create new file** seçin.
3. Değişikliği yapın.
4. **Commit changes** düğmesine basın, açılan pencerede **Create a new branch** seçeneğini seçin ve kısa bir açıklama yazın (ör. `feat(gundem): okuma grubu duyurusu ekle`).
5. **Propose changes** → **Create pull request**. Ekipten biri bakıp birleştirdiğinde değişiklik birkaç dakika içinde sitede görünür.

### Gündem gönderisi

Klasör: `frontend/src/content/gundem/`

Dosya adı, gönderinin adresi olur. Küçük harf, Türkçe karakter ve boşluk olmadan, tire ile yazın: `2026-11-okuma-grubu.md` → `/gundem/2026-11-okuma-grubu`

**Duyuru, Çağrı veya Yayın:**

```markdown
---
baslik: "Yeni dönem üye kayıtları açıldı"
tarih: 2026-11-10
etiket: Duyuru
ozet: "Fırat Üniversitesine kayıtlı tüm öğrenciler başvurabilir."
---

Buraya gönderinin tamamı yazılır. Paragraflar arasına boş satır bırakın.

**Kalın**, *italik* ve [bağlantı](https://ornek.com) kullanabilirsiniz.
```

**Etkinlik** (tarih, saat ve yer de yazılır):

```markdown
---
baslik: "Okuma grubu: Makale başlığı"
tarih: 2026-11-10
etiket: Etkinlik
ozet: "Makaleyi birlikte okuyup tartışacağız."
etkinlik:
  zaman: 2026-11-14T15:00:00+03:00
  yer: "Mühendislik Fakültesi, Z-12"
---
```

Alanlar:

| Alan | Zorunlu | Açıklama |
| --- | --- | --- |
| `baslik` | evet | Gönderi başlığı |
| `tarih` | evet | Yayın tarihi, `YYYY-AA-GG` biçiminde |
| `etiket` | evet | `Etkinlik`, `Duyuru`, `Çağrı` veya `Yayın` |
| `ozet` | evet | Listede görünen bir iki cümle |
| `etkinlik` | yalnızca Etkinlik'te | `zaman` (saat dilimiyle) ve `yer` |
| `taslak` | hayır | `true` yazılırsa gönderi yayımlanmaz |

Yazım hatası yaparsanız (ör. etiketi `duyuru` diye küçük harfle yazarsanız) site derlenmez ve PR'da hata görünür. Hata mesajı hangi alanın yanlış olduğunu söyler.

### Ekip

Dosya: `frontend/src/data/ekip.json`

Her kişi şu alanları taşır:

```json
{
  "rol": "Birim Sorumlusu",
  "ad": "Ad Soyad",
  "eposta": "ad.soyad@ornek.com",
  "foto": "/ekip/ad-soyad.jpg",
  "baglantilar": { "linkedin": "https://linkedin.com/in/...", "github": "https://github.com/..." }
}
```

- `foto` ve `baglantilar` isteğe bağlıdır. Yazılmazsa kartta silüet görünür ve bağlantı satırı çıkmaz.
- Fotoğraflar `frontend/public/ekip/` klasörüne kare (en az 400×400 px) olarak eklenir.
- Her dönem başında `donem` alanı güncellenir.

> **KVKK:** İsim, fotoğraf, e-posta ve bağlantılar ancak kişinin **yazılı onayıyla** yayımlanır. Kişi onayını geri çekerse bilgileri hemen kaldırılır.

### Kaynaklar

Dosya: `frontend/src/data/kaynaklar.json`. Yeni öğeyi listenin başına ekleyin. `tur` alanı `Yayın`, `Veri kümesi` veya `Araç` olur. İsteğe bağlı `aciklama` alanı birkaç cümlelik özettir (paragraflar boş satırla ayrılır); yalnızca `/kaynaklar` sayfasında görünür, ana sayfada görünmez. Sıralama `sira` alanına göredir; ana sayfada ilk 5 öğe, `/kaynaklar` sayfasında hepsi türlere göre gruplanmış görünür.

Yayınlarda BibTeX kaydı `bibtex` alanına ham metin olarak yazılır (satır sonları `\n`). Sitede "BibTeX" açılır kutusu ve "Kopyala" düğmesi bu alandan oluşur; ayrıca BibTeX bağlantısı eklemeye gerek yok.

```json
"bibtex": "@inproceedings{soyad2026kisa,\n  title = {...},\n  author = {...},\n  booktitle = {...},\n  year = {2026}\n}"
```

### Blog yazısı (K-40)

Blog yazıları panelden yazılır (Blog ekranı). Panel yokken örnek için `frontend/src/content/blog/` altında Markdown dosyası kullanılır; alanlar:

```yaml
---
baslik: 'Yazının başlığı'
tarih: 2026-12-01
ozet: 'Listede başlığın altında görünen bir iki cümle'
yazar: '[Ad Soyad]'          # isteğe bağlı, yalnızca kişinin onayıyla
konular: ['NLP', 'Transformer']  # isteğe bağlı, en fazla 5
makale:                      # isteğe bağlı: özetlenen makale
  baslik: 'Makalenin adı'
  yazarlar: 'Yazarlar'
  yer: 'Konferans veya dergi'
  yil: 2017
  baglanti: 'https://arxiv.org/abs/...'
ornek: true                  # yer tutucu örnek
---
```

Kod, Markdown'da üç ters tırnakla ve dil adıyla yazılır (` ```python `). Desteklenen diller: `python`, `bash`, `json`, `yaml`, `sql`, `javascript`, `latex`, `plaintext`. Sitede kod renklendirilir, üstünde dil adı ve "Kopyala" düğmesi çıkar.

## Belgeler

Tüzük PDF'i `frontend/public/belgeler/` klasöründe durur. Dosya adı aynı kalacak şekilde yenisiyle değiştirilir. Üye kaydı PDF ile değil paneldeki "Üyelik kaydı" formuyla yapılır (`frontend/src/config/site.ts`, `uyeKayitFormu`).
