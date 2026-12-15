// Yalnızca derlemede Node'da çalışır; frontend'de Node tip tanımları olmadığı için tip denetimi dışındadır.
/**
 * Derleme bittiğinde dist/sitemap.xml ve dist/robots.txt dosyalarını yazar (arama motorları için).
 *
 * Site haritası derlenen HTML sayfalarından üretilir: içeriği olmayan bölümün sayfası zaten üretilmediği
 * için (K-43) haritada da yoktur; yeni bir sayfa eklenince elle bir şey yapmak gerekmez. 404 sayfası,
 * RSS beslemeleri ve panelden kopyalanan dosyalar haritaya girmez. Adresler astro.config.mjs içindeki
 * `site` değerinden üretilir. Ek bağımlılık yoktur (@astrojs/sitemap yerine).
 */
import { writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

/** Haritaya girmeyen sayfalar (sonda / olmadan). */
const HARIC = new Set(['404']);

/** @param {string} metin */
const xmlKacis = (metin) =>
  metin.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/**
 * Derlenen sayfaların yollarından haritaya girecek mutlak adresleri, sıralı olarak döndürür.
 * @param {string[]} yollar  Astro'nun verdiği yollar ('', 'gundem/', 'gundem/rss.xml', '404/' …)
 * @param {URL} kok
 */
export function haritaAdresleri(yollar, kok) {
  const adresler = yollar
    .map((y) => y.replace(/^\/+/, ''))
    .filter((y) => y === '' || y.endsWith('/'))
    .filter((y) => !HARIC.has(y.replace(/\/$/, '')))
    .map((y) => new URL(y, kok).href);
  return [...new Set(adresler)].sort();
}

/** @param {string[]} adresler */
export function siteHaritasi(adresler) {
  const satirlar = adresler.map((a) => `  <url><loc>${xmlKacis(a)}</loc></url>`);
  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...satirlar,
    '</urlset>',
    '',
  ].join('\n');
}

/** @param {URL} kok */
export function robots(kok) {
  return ['User-agent: *', 'Allow: /', '', `Sitemap: ${new URL('sitemap.xml', kok).href}`, ''].join(
    '\n',
  );
}

/** @returns {import('astro').AstroIntegration} */
export default function siteHaritasiYaz() {
  /** @type {URL | undefined} */
  let kok;
  return {
    name: 'diyak-site-haritasi',
    hooks: {
      'astro:config:done': ({ config }) => {
        if (config.site) kok = new URL('/', config.site);
      },
      'astro:build:done': async ({ dir, pages, logger }) => {
        if (!kok) {
          logger.warn('astro.config.mjs içinde `site` yok; site haritası yazılmadı.');
          return;
        }
        const adresler = haritaAdresleri(
          pages.map((p) => p.pathname),
          kok,
        );
        await writeFile(fileURLToPath(new URL('sitemap.xml', dir)), siteHaritasi(adresler));
        await writeFile(fileURLToPath(new URL('robots.txt', dir)), robots(kok));
        logger.info(`sitemap.xml (${adresler.length} sayfa) ve robots.txt yazıldı.`);
      },
    },
  };
}
