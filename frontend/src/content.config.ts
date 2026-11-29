// İçerik koleksiyonlarının şemaları. Alan ekleyip çıkarırken docs/CONTENT.md dosyasını da güncelle.
//
// Kaynak (K-38): DIYAK_API tanımlıysa gündem ve kaynaklar panelin API'sinden okunur; tanımlı değilse
// veya API'ye ulaşılamazsa dosyalardan (src/content/gundem, src/data/kaynaklar.json). Ayrıntı: lib/api.mjs.
import { defineCollection } from 'astro:content';
import { glob, file } from 'astro/loaders';
import type { Loader } from 'astro/loaders';
import { z } from 'astro/zod';
import { ETIKETLER } from './lib/etiketler';
import { TURLER } from './lib/kaynakTurleri';
import { apiAl, htmlAdresleriniCevir, siteAdresi } from './lib/api.mjs';

/** Derlemede panel dosyaları siteye kopyalanır ve yerel adres kullanılır; astro dev'de panelin adresi. */
const yerel = !import.meta.env.DEV;

/**
 * API'den okuyan, okuyamazsa dosya yükleyicisine devreden yükleyici. API'den gelen öğeler dosyadaki
 * örneklerin yerini tamamen alır (örnekler gerçek içerikle karışmaz).
 */
function apiVeyaDosya<T extends { [k: string]: unknown }>(
  ad: string,
  yol: string,
  dosya: Loader,
  donustur: (oge: T) => { id: string; data: Record<string, unknown>; html?: string },
): Loader {
  return {
    name: ad,
    async load(baglam) {
      const veri = (await apiAl(yol)) as T[] | null;
      if (!veri) return dosya.load(baglam);
      baglam.store.clear();
      for (const oge of veri) {
        const { id, data, html } = donustur(oge);
        const dogrulanmis = await baglam.parseData({ id, data });
        baglam.store.set({
          id,
          data: dogrulanmis,
          ...(html !== undefined ? { rendered: { html } } : {}),
        });
      }
      baglam.logger.info(`${veri.length} öğe panelden okundu (${yol}).`);
    },
  };
}

interface ApiDuyuru {
  [k: string]: unknown;
  slug: string;
  baslik: string;
  etiket: string;
  ozet: string;
  govde: string;
  kapak: { adres: string; alt_yazi: string } | null;
  yayin_tarihi: string;
  etkinlik: {
    baslangic: string;
    bitis: string | null;
    yer: string;
    cevrim_ici: boolean;
    harita_baglantisi: string;
    kayit: { adres: string; dugme: string } | null;
  } | null;
}

const gundem = defineCollection({
  loader: apiVeyaDosya<ApiDuyuru>(
    'diyak-gundem',
    '/api/duyurular/',
    glob({ pattern: '**/*.md', base: './src/content/gundem' }),
    (d) => ({
      id: d.slug,
      // Gövde panelde nh3 ile temizlenmiş HTML'dir (backend/apps/duyurular/temizle.py).
      html: htmlAdresleriniCevir(d.govde, yerel),
      data: {
        baslik: d.baslik,
        tarih: d.yayin_tarihi,
        etiket: d.etiket,
        ozet: d.ozet,
        kapak: d.kapak
          ? { adres: siteAdresi(d.kapak.adres, yerel), altYazi: d.kapak.alt_yazi || undefined }
          : undefined,
        etkinlik: d.etkinlik
          ? {
              zaman: d.etkinlik.baslangic,
              bitis: d.etkinlik.bitis ?? undefined,
              yer: d.etkinlik.yer,
              harita: d.etkinlik.harita_baglantisi || undefined,
              kayit: d.etkinlik.kayit
                ? { adres: d.etkinlik.kayit.adres, dugme: d.etkinlik.kayit.dugme }
                : undefined,
            }
          : undefined,
      },
    }),
  ),
  schema: z
    .object({
      baslik: z.string(),
      tarih: z.coerce.date(),
      etiket: z.enum(ETIKETLER),
      ozet: z.string(),
      /** Panelden gelen kapak görseli; alt yazı görselin altında görünür. */
      kapak: z.object({ adres: z.string(), altYazi: z.string().optional() }).optional(),
      etkinlik: z
        .object({
          zaman: z.coerce.date(),
          bitis: z.coerce.date().optional(),
          yer: z.string(),
          /** Google Haritalar paylaşım bağlantısı; yer adı haritayı açar (yalnızca yüz yüze). */
          harita: z.url().optional(),
          /** Şu an kayıt alan form: /kayit/<slug>/ ve düğme yazısı (Kayıt ol, Başvur, Yedek listeye kaydol). */
          kayit: z.object({ adres: z.url(), dugme: z.string() }).optional(),
        })
        .optional(),
      taslak: z.boolean().default(false),
      /** Yer tutucu örnek gönderi. Gerçek içerik gelince silinecek. */
      ornek: z.boolean().default(false),
    })
    .refine((d) => d.etiket !== 'Etkinlik' || d.etkinlik !== undefined, {
      message: 'Etkinlik gönderilerinde "etkinlik" alanı (zaman ve yer) zorunludur.',
      path: ['etkinlik'],
    }),
});

interface ApiKaynak {
  [k: string]: unknown;
  id: string;
  sira: number;
  tur: string;
  baslik: string;
  alt: string;
  aciklama?: string;
  baglantilar: { ad: string; url: string }[];
  bibtex?: string;
}

const kaynaklar = defineCollection({
  loader: apiVeyaDosya<ApiKaynak>(
    'diyak-kaynaklar',
    '/api/kaynaklar/',
    file('src/data/kaynaklar.json'),
    (k) => ({
      id: k.id,
      data: {
        ...k,
        baglantilar: k.baglantilar.map((b) => ({ ad: b.ad, url: siteAdresi(b.url, yerel) })),
      },
    }),
  ),
  schema: z.object({
    sira: z.number(),
    tur: z.enum(TURLER),
    baslik: z.string(),
    alt: z.string(),
    /** Birkaç cümlelik özet; paragraflar boş satırla ayrılır. Yalnızca /kaynaklar sayfasında görünür. */
    aciklama: z.string().optional(),
    baglantilar: z.array(z.object({ ad: z.string(), url: z.string() })),
    /** Ham BibTeX kaydı. Verilirse satırda açılır kutu ve kopyalama düğmesi çıkar. */
    bibtex: z.string().optional(),
  }),
});

export const collections = { gundem, kaynaklar };
