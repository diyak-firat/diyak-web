// Blog RSS beslemesi: /blog/rss.xml
import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { bolumler } from '../../lib/bolumler';
import { site } from '../../config/site';
import { yazilar } from '../../lib/blog';

/** Dosya adı köşeli parantezli: blog boşken besleme hiç üretilmez (K-43). */
export function getStaticPaths() {
  return bolumler.blog ? [{ params: { rss: 'rss' } }] : [];
}

export async function GET(context: APIContext) {
  const hepsi = await yazilar();
  return rss({
    title: `${site.kisaAd} · Blog`,
    description: `${site.resmiAd}: makale özetleri ve teknik yazılar.`,
    site: context.site ?? 'http://localhost:4321',
    items: hepsi.map((y) => ({
      title: y.data.baslik,
      description: y.data.ozet,
      pubDate: y.data.tarih,
      link: `/blog/${y.id}/`,
      categories: y.data.konular,
    })),
    customData: '<language>tr</language>',
  });
}
