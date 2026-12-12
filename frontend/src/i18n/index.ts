// Sitenin iki dili: Türkçe (kök) ve İngilizce (/en/). Dil, sayfanın adresinden okunur (Astro i18n,
// astro.config.mjs). İngilizce yalnızca sabit sayfalarda vardır: ana sayfa, ekip ve kaynaklar.
// Gündem, blog ve 404 yalnızca Türkçedir; İngilizce menü onlara "(in Turkish)" notuyla bağlanır.
import { bolumler, type Bolum } from '../lib/bolumler';
import { en } from './en';
import { tr, type Metinler } from './tr';

export type Dil = 'tr' | 'en';
export type { Metinler, MenuOgesi, Sayfa } from './tr';

export function dilAl(yerel: string | undefined): Dil {
  return yerel === 'en' ? 'en' : 'tr';
}

/** Astro.currentLocale → o dilin metinleri. */
export function metinler(yerel: string | undefined): Metinler {
  return dilAl(yerel) === 'en' ? en : tr;
}

/** İki dilde de bulunan sayfalar. `bolum` boşsa (K-43) o sayfa iki dilde de yoktur. */
const ESLER: { tr: string; en: string; bolum: Bolum | null }[] = [
  { tr: '/', en: '/en/', bolum: null },
  { tr: '/ekip/', en: '/en/team/', bolum: 'ekip' },
  { tr: '/kaynaklar/', en: '/en/resources/', bolum: 'kaynaklar' },
];

const sonEgik = (yol: string) => (yol.endsWith('/') ? yol : `${yol}/`);

/**
 * Sayfanın öbür dildeki karşılığı. `es` doluysa sayfa iki dilde de vardır (hreflang bağlantıları
 * bundan üretilir); değilse dil geçişi öbür dilin ana sayfasına gider.
 */
export function obirDil(
  yol: string,
  dil: Dil,
): { href: string; es: { tr: string; en: string } | null } {
  const y = sonEgik(yol);
  const es = ESLER.find((e) => (e.bolum === null || bolumler[e.bolum]) && e[dil] === y) ?? null;
  const hedef: Dil = dil === 'tr' ? 'en' : 'tr';
  return {
    href: es ? es[hedef] : hedef === 'en' ? '/en/' : '/',
    es: es && { tr: es.tr, en: es.en },
  };
}
