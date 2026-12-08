# DİYAK Web Sitesi

Fırat Üniversitesi **Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu (DİYAK)** web sitesinin ve yönetim panelinin kaynak kodu.

İki parçadan oluşur:

- **Site** (`frontend/`): Astro ile statik olarak derlenen, Cloudflare Pages'ten sunulan herkese açık site. Gündem, blog, ekip ve kaynaklar sayfaları içeriğini derleme sırasında panelin API'sinden okur.
- **Panel** (`backend/`): Django + PostgreSQL ile yazılmış yönetim paneli (`panel.<alan-adi>`) ve etkinlik kayıt formlarının doldurulduğu sayfalar (`form.<alan-adi>`). Yönetim ekibi duyuru, blog yazısı, etkinlik formu, ekip sayfası ve kaynakları buradan hazırlar, onaylar ve yayımlar; panelde yayımlanan içerik siteyi kendiliğinden yeniden derletir.

Ayrıntılar: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Güncel iş listesi: [STATUS.md](STATUS.md).

## Hızlı başlangıç

### Site

Gereksinim: **Node.js 22.22 veya üstü** (sürüm `.nvmrc` dosyasında).

```bash
cd frontend
npm install
npm run dev        # http://localhost:4321
```

| Komut | Ne yapar |
| --- | --- |
| `npm run dev` | Geliştirme sunucusunu başlatır, değişiklikleri anında yansıtır |
| `npm run build` | Yayına hazır statik siteyi `frontend/dist/` klasörüne üretir |
| `npm run preview` | Üretilen siteyi yerelde açar |
| `npm run check` | Tip ve şablon hatalarını denetler |
| `npm run format` | Kodu Prettier ile biçimlendirir |

`DIYAK_API` tanımlı değilse site repodaki örnek dosyalardan derlenir; panelden okumak için: `DIYAK_API=http://localhost:8000 npm run build` ([docs/CONTENT.md](docs/CONTENT.md)).

### Panel

Gereksinim: Docker ve Docker Compose. İlk kurulum (`.env`, `secrets/`, ilk hesap) [backend/README.md](backend/README.md) dosyasında.

```bash
docker compose up -d                       # PostgreSQL, Valkey, Django: http://localhost:8000
docker compose run --rm web pytest         # testler
```

## Klasör yapısı

```
diyak-web/
├── AGENTS.md            Kod yazan agent'lar (Claude Code vb.) için kurallar
├── CLAUDE.md            Claude Code'u AGENTS.md'ye yönlendirir
├── STATUS.md            Şu an yapılan, sıradaki ve bekleyen işler
├── CONTRIBUTING.md      Çalışma düzeni: branch, commit, PR, birleştirme
├── docs/
│   ├── ARCHITECTURE.md  Mimari ve teknoloji seçimleri
│   ├── DECISIONS.md     Alınan kararlar ve gerekçeleri (K-01 …)
│   ├── DESIGN.md        Tasarım sistemi: renkler, yazı tipleri, bileşenler
│   ├── PANEL.md         Yönetim paneli ve formlar: kapsam, roller, veri modeli, güvenlik
│   ├── PANEL-KULLANIM.md Panelin kullanımı: giriş, hesap, roller, teknik sorumlu, KVKK
│   ├── OPERASYON.md     Sunucu, yedekleme, yayın ve kurtarma
│   └── CONTENT.md       Site içeriği: panelden gelen içerik, repodaki dosyalar
├── design/              Onaylanan tasarım prototipi, Open Graph görselinin kaynağı
├── frontend/            Astro sitesi
├── backend/             Django paneli ve API
├── ops/                 Sunucudaki yedek ve yayın betikleri (testleriyle)
├── araclar/             Yerel geliştirme araçları (site önizleme, Yardım görüntüleri)
├── docker-compose.yml   Sunucudaki servisler; docker-compose.dev.yml yerel eklentisi
├── Caddyfile            Canlı ortamda TLS ve adres yönlendirmesi
└── .github/             CI, PR ve issue şablonları
```

## Katkı

Çalışma düzeni için [CONTRIBUTING.md](CONTRIBUTING.md), içerik için [docs/CONTENT.md](docs/CONTENT.md) dosyasına bakın. Agent ile çalışıyorsanız agent önce [AGENTS.md](AGENTS.md) ve [STATUS.md](STATUS.md) dosyalarını okumalı.

Bu repo herkese açıktır: şifre, sunucu adresi, gerçek kişi bilgisi gibi bilgiler hiçbir dosyaya ve commit'e girmez (AGENTS.md, "Güvenlik ve KVKK").

## Kurumsal bilgi

Topluluk, Fırat Üniversitesi Sağlık Kültür ve Spor Daire Başkanlığı Öğrenci Toplulukları Birimi'ne bağlıdır. Sitede Fırat Üniversitesi ve SKS adının ve/veya logosunun bulunması tüzük gereğidir (Madde 9/7).
