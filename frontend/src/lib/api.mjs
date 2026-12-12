// @ts-check
/**
 * Panel API'sinden derleme sırasında içerik okuma (K-26, K-38).
 *
 * - DIYAK_API boşsa site dosyalardan derlenir (src/content/gundem, src/data/*.json).
 * - DIYAK_API doluysa gündem, ekip ve kaynaklar API'den gelir. Bir uç noktaya ulaşılamazsa uyarı
 *   yazılır ve o bölüm dosyalardan derlenir.
 * - DIYAK_API_ZORUNLU=1 ise ulaşılamayan API derlemeyi durdurur. Canlı derlemede açık tutulur:
 *   bir ağ hatası canlı siteyi yer tutucu içeriğe döndürmesin.
 *
 * Bu dosya hem içerik yükleyicilerinden hem astro.config.mjs'deki medya indirme adımından kullanılır;
 * bu yüzden düz JavaScript'tir.
 */

/** Derleme Node'da çalışır; frontend'de Node tip tanımları olmadığı için ortam globalThis üzerinden okunur. */
const ortam = /** @type {Record<string, string | undefined>} */ (
  /** @type {any} */ (globalThis).process?.env ?? {}
);
export const API = (ortam.DIYAK_API || '').trim().replace(/\/+$/, '');
export const ZORUNLU = ortam.DIYAK_API_ZORUNLU === '1';
/**
 * Kayıt sayfalarının (form.<alan-adi>/kayit/…, K-42) kökü. Sırayla:
 * 1. DIYAK_KAYIT_ADRESI verilmişse o.
 * 2. DIYAK_API panel.<alan-adi> ise form.<alan-adi>; başka bir adresse (ör. yerel panel) kendisi.
 * 3. Hiçbiri yoksa yerel panel (http://localhost:8000): `npm run dev` ile dosyalardan çalışırken de
 *    "Üye kayıt formu" düğmesi panelin kayıt sayfasını açar.
 * Kayıt sayfaları sitenin kendi alan adında yoktur; kök boş kalırsa düğme 404 verirdi.
 */
function kayitKokunuBul() {
  const acik = (ortam.DIYAK_KAYIT_ADRESI || '').trim().replace(/\/+$/, '');
  if (acik) return acik;
  if (API) {
    const adres = new URL(API);
    if (adres.hostname.startsWith('panel.')) adres.hostname = 'form.' + adres.hostname.slice(6);
    return adres.origin;
  }
  return 'http://localhost:8000';
}
export const KAYIT_KOKU = kayitKokunuBul();

/** @type {Map<string, Promise<any>>} */
const onbellek = new Map();

/**
 * API'den JSON okur. API tanımlı değilse veya ulaşılamazsa null döner (ZORUNLU ise hata fırlatır).
 * @param {string} yol ör. "/api/duyurular/"
 * @returns {Promise<any>}
 */
export function apiAl(yol) {
  if (!API) return Promise.resolve(null);
  if (!onbellek.has(yol)) onbellek.set(yol, oku(yol));
  return /** @type {Promise<any>} */ (onbellek.get(yol));
}

/** @param {string} yol */
async function oku(yol) {
  const adres = API + yol;
  try {
    const yanit = await fetch(adres, {
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(15000),
    });
    if (!yanit.ok) throw new Error(`HTTP ${yanit.status}`);
    return await yanit.json();
  } catch (hata) {
    const neden = hata instanceof Error ? hata.message : String(hata);
    if (ZORUNLU)
      throw new Error(
        `[diyak] ${adres} okunamadı (${neden}). DIYAK_API_ZORUNLU=1 olduğu için derleme durdu.`,
      );
    console.warn(
      `[diyak] ${adres} okunamadı (${neden}); bu bölüm dosyalardaki içerikle derleniyor.`,
    );
    return null;
  }
}

/** Sitenin kendi kopyasını sunacağı güvenli yol: /medya/… (harf, rakam, - _ / ve tek uzantı). */
const GUVENLI_YOL = /^\/medya\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+\.[a-z0-9]{2,5}$/;

/**
 * API'nin verdiği tam adresi sitedeki yerel adrese çevirir; panelin dosyası değilse null.
 *   https://panel…/medya/duyurular/gorseller/abc.jpg → /medya/duyurular/gorseller/abc.jpg
 *   https://panel…/api/kaynaklar/<slug>/pdf/        → /medya/kaynaklar/<slug>.pdf
 * Şema (http/https) karşılaştırılmaz; panel vekil sunucu arkasında http adres üretebilir.
 * @param {string} adres
 * @returns {string | null}
 */
export function panelDosyasi(adres) {
  if (!API || !adres) return null;
  let url;
  try {
    url = new URL(adres);
  } catch {
    return null;
  }
  if (url.host !== new URL(API).host) return null;
  const pdf = url.pathname.match(/^\/api\/kaynaklar\/([a-z0-9-]+)\/pdf\/$/);
  const yol = pdf ? `/medya/kaynaklar/${pdf[1]}.pdf` : url.pathname;
  return GUVENLI_YOL.test(yol) ? yol : null;
}

/**
 * Derlemede panel dosyaları siteye kopyalanır (astro.config.mjs); adresler yerel yola çevrilir.
 * Geliştirme sunucusunda (astro dev) kopyalama olmadığı için panelin adresi olduğu gibi kalır.
 * @param {string} adres
 * @param {boolean} yerel
 */
export function siteAdresi(adres, yerel) {
  return (yerel && panelDosyasi(adres)) || adres;
}

/** HTML içindeki src="…" ve href="…" adresleri. @param {string} html */
export function htmlAdresleri(html) {
  return [...(html || '').matchAll(/\s(?:src|href)="([^"]+)"/g)].map((m) => m[1]);
}

/** @param {string} html @param {boolean} yerel */
export function htmlAdresleriniCevir(html, yerel) {
  return (html || '').replace(
    /(\s(?:src|href)=")([^"]+)(")/g,
    (_, a, adres, b) => a + siteAdresi(adres, yerel) + b,
  );
}
