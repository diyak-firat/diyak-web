// @ts-check
import { defineConfig } from 'astro/config';
import medyaKopyala from './src/entegrasyon/medya.mjs';
import siteHaritasiYaz from './src/entegrasyon/site-haritasi.mjs';

export default defineConfig({
  // Topluluğun alan adı (K-42). RSS, canonical ve hreflang bağlantıları bundan üretilir.
  site: 'https://diyak.org.tr',
  output: 'static',
  // Panelden okunan içeriğin görselleri ve PDF'leri derlemede siteye kopyalanır (K-38, lib/api.mjs).
  // Derleme sonunda sitemap.xml ve robots.txt yazılır (src/entegrasyon/site-haritasi.mjs).
  integrations: [medyaKopyala(), siteHaritasiYaz()],
  trailingSlash: 'ignore',
  // İngilizce sürüm /en/ altında, yalnızca sabit sayfalar (src/i18n/index.ts). Türkçe adreslerin öneki yok.
  i18n: {
    defaultLocale: 'tr',
    locales: ['tr', 'en'],
    routing: { prefixDefaultLocale: false },
  },
  // Markdown'daki kod blokları düz <pre><code class="language-…"> olarak kalır; blog sayfası panelden
  // gelen yazılarla aynı yoldan renklendirir (src/lib/kod.ts, components/blog/KodBlogu.astro; K-40).
  markdown: { syntaxHighlight: false },
  build: {
    format: 'directory',
  },
});
