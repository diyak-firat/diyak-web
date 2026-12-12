// İçeriği olmayan bölüm yayımlanmaz (K-43). Gündem, blog, kaynaklar veya ekip boşsa o bölümün sayfası,
// RSS beslemesi, menü bağlantısı ve sitedeki diğer bağlantıları hiç üretilmez; "yakında" yazısı yoktur.
// Değerler derleme sırasında bir kez hesaplanır; panelde ilk içerik yayımlanınca site yeniden derlenir (K-39).
import { yazilar } from './blog';
import { ekip } from './ekip';
import { gonderiler } from './gundem';
import { kaynaklar } from './kaynaklar';

export type Bolum = 'gundem' | 'blog' | 'kaynaklar' | 'ekip';

export const bolumler: Record<Bolum, boolean> = {
  gundem: (await gonderiler()).length > 0,
  blog: (await yazilar()).length > 0,
  kaynaklar: (await kaynaklar()).length > 0,
  ekip: ekip !== null,
};

/**
 * Bölümün liste sayfası için getStaticPaths sonucu: bölüm doluysa tek yol ([...yol].astro → /bolum/),
 * boşsa hiç yol yok, sayfa üretilmez ve adres 404 verir.
 */
export function bolumSayfasi(bolum: Bolum) {
  return bolumler[bolum] ? [{ params: { yol: undefined } }] : [];
}
