// Ekip verisi. DIYAK_API tanımlıysa panelde en son onaylanan ekip sayfası /api/ekip/'ten okunur
// (yalnızca yazılı yayın onayı olan kişiler); API tanımlı değilse veya ulaşılamazsa ekip.json.
// Panelde yayımlanmış ekip yoksa ya da kimse yoksa `ekip` null olur ve Ekip bölümü sitede hiç görünmez
// (K-43); ekip.json'daki yer tutuculara dönülmez.
// Veri her iki durumda da derleme sırasında doğrulanır; hatalı alan varsa site derlenmez.
import { z } from 'astro/zod';
import veri from '../data/ekip.json';
import { apiAl, siteAdresi } from './api.mjs';

/** Bağlantı anahtarlarının ekranda görünen adları. Listede olmayan anahtar olduğu gibi gösterilir. */
export const BAGLANTI_ADLARI: Record<string, string> = {
  linkedin: 'LinkedIn',
  github: 'GitHub',
  kaggle: 'Kaggle',
  huggingface: 'Hugging Face',
  behance: 'Behance',
  web: 'Kişisel sayfa',
};

/** Bağlantı rozetinin kısa harfleri; marka logosu kullanılmaz (Tüzük 9/8). Kişisel sayfa küre simgesidir. */
const ROZETLER: Record<string, string> = {
  linkedin: 'in',
  github: 'GH',
  kaggle: 'K',
  huggingface: 'HF',
  behance: 'Be',
};

/**
 * Bağlantı anahtarından (dosyada "linkedin", API'de "LinkedIn") görünen ad ve rozet harfleri.
 * `kisa` boşsa küre simgesi gösterilir (kişisel sayfa).
 */
export function baglantiRozeti(anahtar: string): { ad: string; kisa: string } {
  const sade = anahtar.toLocaleLowerCase('tr').replace(/\s+/g, '');
  const bilinen = Object.keys(BAGLANTI_ADLARI).find(
    (k) => k === sade || BAGLANTI_ADLARI[k].toLocaleLowerCase('tr').replace(/\s+/g, '') === sade,
  );
  if (bilinen === 'web') return { ad: BAGLANTI_ADLARI.web, kisa: '' };
  if (bilinen) return { ad: BAGLANTI_ADLARI[bilinen], kisa: ROZETLER[bilinen] ?? '' };
  return { ad: anahtar, kisa: anahtar.slice(0, 2) };
}

const kisi = z.object({
  rol: z.string(),
  ad: z.string(),
  eposta: z.string().optional(),
  foto: z.string().optional(),
  baglantilar: z.record(z.string(), z.string()).optional(),
});

const danisman = z.object({
  ad: z.string(),
  birim: z.string(),
  eposta: z.string(),
  foto: z.string().optional(),
  profiller: z.array(z.object({ ad: z.string(), url: z.string() })),
});

const ekipSemasi = z.object({
  donem: z.string(),
  /** Panelde danışman grubu boşsa yoktur; sayfa ve alt bilgi bu durumu atlar. */
  danisman: danisman.optional(),
  yonetim: z.array(kisi),
  birimler: z.array(z.object({ ad: z.string(), uyeler: z.array(kisi) })),
});

export type Kisi = z.infer<typeof kisi>;
export type Danisman = z.infer<typeof danisman>;

interface ApiKisi {
  ad: string;
  gorev: string;
  birim: string;
  eposta: string;
  foto: string | null;
  baglantilar: { ad: string; url: string }[];
}
interface ApiGrup {
  ad: string;
  tur: 'danisman' | 'yonetim' | 'birim';
  kisiler: ApiKisi[];
}

/** /api/ekip/ → sitenin ekip.json biçimi. Bağlantılar görünen adlarıyla gelir (ör. "LinkedIn"). */
function apidenEkip(api: { donem: string; gruplar: ApiGrup[] }) {
  const yerel = !import.meta.env.DEV;
  const foto = (k: ApiKisi) => (k.foto ? siteAdresi(k.foto, yerel) : undefined);
  const kisi = (k: ApiKisi) => ({
    rol: k.gorev,
    ad: k.ad,
    eposta: k.eposta || undefined,
    foto: foto(k),
    baglantilar: Object.fromEntries(k.baglantilar.map((b) => [b.ad, b.url])),
  });
  const danismanKisi = api.gruplar.find((g) => g.tur === 'danisman')?.kisiler[0];
  return {
    donem: api.donem,
    danisman: danismanKisi && {
      ad: danismanKisi.ad,
      birim: danismanKisi.birim,
      eposta: danismanKisi.eposta,
      foto: foto(danismanKisi),
      profiller: danismanKisi.baglantilar,
    },
    yonetim: api.gruplar.filter((g) => g.tur === 'yonetim').flatMap((g) => g.kisiler.map(kisi)),
    birimler: api.gruplar
      .filter((g) => g.tur === 'birim' && g.kisiler.length > 0)
      .map((g) => ({ ad: g.ad, uyeler: g.kisiler.map(kisi) })),
  };
}

type Ekip = z.infer<typeof ekipSemasi>;

const api = await apiAl('/api/ekip/');
const ham = api === null ? veri : api.donem ? apidenEkip(api) : null;
const okunan: Ekip | null = ham === null ? null : ekipSemasi.parse(ham);
const kimseVarMi = (e: Ekip) =>
  Boolean(e.danisman) || e.yonetim.length > 0 || e.birimler.some((b) => b.uyeler.length > 0);

export const ekip: Ekip | null = okunan && kimseVarMi(okunan) ? okunan : null;
