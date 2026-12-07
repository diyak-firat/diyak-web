import { getCollection, type CollectionEntry } from 'astro:content';

export type Yazi = CollectionEntry<'blog'>;

/** Yayımlanmış yazılar, en yeni önce. Taslaklar yalnızca geliştirme sunucusunda görünür. */
export async function yazilar(): Promise<Yazi[]> {
  const hepsi = await getCollection('blog', ({ data }) => import.meta.env.DEV || !data.taslak);
  return hepsi.sort((a, b) => b.data.tarih.getTime() - a.data.tarih.getTime());
}

/** Yazılarda geçen konular, alfabetik (Türkçe sıralama). */
export function konular(liste: Yazi[]): string[] {
  const hepsi = new Set(liste.flatMap((y) => y.data.konular));
  return [...hepsi].sort((a, b) => a.localeCompare(b, 'tr'));
}

/** Künye satırı: "A. Vaswani ve diğerleri · NeurIPS, 2017" */
export function kunye(makale: NonNullable<Yazi['data']['makale']>): string {
  const yerYil = [makale.yer, makale.yil].filter(Boolean).join(', ');
  return [makale.yazarlar, yerYil].filter(Boolean).join(' · ');
}
