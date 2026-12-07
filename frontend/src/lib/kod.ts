// Blog yazısı gövdesini metin ve kod parçalarına ayırır (K-40). Kod parçaları derlemede
// KodBlogu.astro ile renklendirilir; metin parçaları olduğu gibi basılır.
//
// Gövde iki yerden gelir ve ikisi de aynı biçimdedir:
// - Panel API'si: nh3 ile temizlenmiş HTML (backend/apps/duyurular/temizle.py, kod=True)
// - Markdown dosyaları: astro.config.mjs'de syntaxHighlight kapalı olduğu için düz <pre><code>
// Yani kod bloğu her zaman <pre><code class="language-…">…</code></pre> ve içi HTML kaçışlıdır.

export type Parca = { tur: 'html'; html: string } | { tur: 'kod'; dil: string; kod: string };

/** Sitede renklendirilen diller (panel editöründeki liste ile aynı: KOD_DILLERI). */
export const DIL_ADLARI: Record<string, string> = {
  python: 'Python',
  bash: 'Bash',
  json: 'JSON',
  yaml: 'YAML',
  sql: 'SQL',
  javascript: 'JavaScript',
  latex: 'LaTeX',
  plaintext: 'Metin',
};

const KOD_BLOGU = /<pre><code(?: class="language-([a-z]+)")?>([\s\S]*?)<\/code><\/pre>/g;

/** HTML kaçışlarını çözer (&lt; → <). &amp; en son çözülür; "&amp;lt;" metni "&lt;" olarak kalır. */
export function kacisCoz(metin: string): string {
  return metin
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/&amp;/g, '&');
}

export function parcala(html: string): Parca[] {
  const parcalar: Parca[] = [];
  let son = 0;
  for (const m of html.matchAll(KOD_BLOGU)) {
    if (m.index > son) parcalar.push({ tur: 'html', html: html.slice(son, m.index) });
    const dil = m[1] && m[1] in DIL_ADLARI ? m[1] : 'plaintext';
    parcalar.push({ tur: 'kod', dil, kod: kacisCoz(m[2]).replace(/\n$/, '') });
    son = m.index + m[0].length;
  }
  if (son < html.length) parcalar.push({ tur: 'html', html: html.slice(son) });
  return parcalar;
}
