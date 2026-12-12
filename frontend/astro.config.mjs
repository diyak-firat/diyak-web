// @ts-check
import { defineConfig } from 'astro/config';
import medyaKopyala from './src/entegrasyon/medya.mjs';

export default defineConfig({
  // TODO: Bilgi İşlem'den alınan alan adıyla değiştir (ör. https://diyak.firat.edu.tr)
  site: 'https://diyak.example.org',
  output: 'static',
  // Panelden okunan içeriğin görselleri ve PDF'leri derlemede siteye kopyalanır (K-38, lib/api.mjs).
  integrations: [medyaKopyala()],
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
