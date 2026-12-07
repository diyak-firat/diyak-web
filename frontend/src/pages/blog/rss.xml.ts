// Blog RSS beslemesi: /blog/rss.xml
import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { site } from '../../config/site';
import { yazilar } from '../../lib/blog';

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
