// Yalnızca derlemede Node'da çalışır; frontend'de Node tip tanımları olmadığı için tip denetimi dışındadır.
/**
 * Derleme bittiğinde panelin dosyalarını (duyuru kapakları ve metin içi görselleri, duyuru PDF'leri,
 * kaynak PDF'leri, ekip fotoğrafları) sitenin dist/medya/ klasörüne kopyalar (K-38).
 *
 * Site, panel sunucusuna bağlı kalmadan kendi kopyasını sunar. İçerikteki adresler aynı kurala göre
 * (lib/api.mjs, panelDosyasi) yerel yola çevrilmiştir. İndirilemeyen dosya uyarı verir; DIYAK_API_ZORUNLU=1
 * ise derlemeyi durdurur.
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { API, ZORUNLU, apiAl, htmlAdresleri, panelDosyasi } from '../lib/api.mjs';

const EN_FAZLA_BAYT = 20 * 1024 * 1024;

/** API yanıtlarındaki panel dosyalarının tam adresleri. */
async function adresler() {
  const [duyurular, kaynaklar, ekip] = await Promise.all([
    apiAl('/api/duyurular/'),
    apiAl('/api/kaynaklar/'),
    apiAl('/api/ekip/'),
  ]);
  /** @type {string[]} */
  const hepsi = [];
  for (const d of duyurular ?? []) {
    if (d.kapak) hepsi.push(d.kapak.adres);
    hepsi.push(...htmlAdresleri(d.govde));
  }
  for (const k of kaynaklar ?? [])
    hepsi.push(...k.baglantilar.map((/** @type {{url: string}} */ b) => b.url));
  for (const g of ekip?.gruplar ?? []) for (const k of g.kisiler) if (k.foto) hepsi.push(k.foto);
  return [...new Set(hepsi)].filter((a) => panelDosyasi(a));
}

/** @returns {import('astro').AstroIntegration} */
export default function medyaKopyala() {
  return {
    name: 'diyak-medya',
    hooks: {
      'astro:build:done': async ({ dir, logger }) => {
        if (!API) return;
        const liste = await adresler();
        let tamam = 0;
        for (const adres of liste) {
          const yol = /** @type {string} */ (panelDosyasi(adres));
          const hedef = fileURLToPath(new URL(`.${yol}`, dir));
          try {
            const yanit = await fetch(adres, { signal: AbortSignal.timeout(30000) });
            if (!yanit.ok) throw new Error(`HTTP ${yanit.status}`);
            const icerik = Buffer.from(await yanit.arrayBuffer());
            if (icerik.length > EN_FAZLA_BAYT) throw new Error('dosya çok büyük');
            await mkdir(dirname(hedef), { recursive: true });
            await writeFile(hedef, icerik);
            tamam += 1;
          } catch (hata) {
            const mesaj = `${adres} indirilemedi (${hata instanceof Error ? hata.message : hata})`;
            if (ZORUNLU)
              throw new Error(`[diyak] ${mesaj}. DIYAK_API_ZORUNLU=1 olduğu için derleme durdu.`);
            logger.warn(mesaj);
          }
        }
        if (liste.length) logger.info(`${tamam}/${liste.length} panel dosyası siteye kopyalandı.`);
      },
    },
  };
}
