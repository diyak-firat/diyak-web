// Sitenin genel ayarları. İletişim ve bağlantılar buradan değiştirilir.
// '#' veya köşeli parantezli değerler henüz doldurulmamış yer tutuculardır; sitede gösterilmezler
// (lib/baglanti.ts). Gerçek değer girilince kendiliğinden görünürler (bkz. STATUS.md).

export const site = {
  kisaAd: 'DİYAK',
  tamAd: 'Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu',
  resmiAd: 'Fırat Üniversitesi Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Öğrenci Topluluğu',
  universite: 'Fırat Üniversitesi',
  bagliBirim: 'Sağlık Kültür ve Spor Daire Başkanlığı · Öğrenci Toplulukları Birimi',
  aciklama:
    'Fırat Üniversitesi Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu. Türkçe için açık veri kümeleri, modeller ve araçlar üretiyoruz.',
  eposta: '[topluluk@firat.edu.tr]',
  belgeler: {
    tuzuk: '/belgeler/tuzuk.pdf',
  },
  // Üyelik kaydı paneldeki "Üyelik kaydı" formuyla alınır (formun adresi başlığından üretilir).
  // Form yeniden açılırsa ve adresi değişirse burası güncellenir. Kayıt sayfaları canlıda sitenin
  // alan adında sunulur; yerelde önüne DIYAK_KAYIT_ADRESI eklenir (lib/api.mjs).
  uyeKayitFormu: '/kayit/uyelik-kaydi/',
  // Üst menüde gösterilen kurum logoları. logo: null ise kesikli yer tutucu çıkar.
  // SKS'nin ayrı bir logosu yok; adı alt bilgide yazar (Tüzük 9/7 "adı ve/veya logosu", K-22).
  kurumlar: [
    {
      kisa: 'FÜ',
      ad: 'Fırat Üniversitesi',
      url: 'https://www.firat.edu.tr',
      logo: '/logolar/firat.svg',
    },
  ] as { kisa: string; ad: string; url: string; logo: string | null }[],
  sosyal: [
    { ad: 'LinkedIn', url: '#' },
    { ad: 'Instagram', url: '#' },
    { ad: 'GitHub', url: '#' },
    { ad: 'Hugging Face', url: '#' },
    { ad: 'Kaggle', url: '#' },
  ],
};

/** Üst menü. Kendi sayfası olanlar sayfaya, olmayanlar ('/#...') ana sayfadaki bölüme gider.
 * `bolum` dolu olan bağlantı, o bölümde içerik yoksa gösterilmez (lib/bolumler.ts, K-43). */
export const menu = [
  { ad: 'Gündem', href: '/gundem/', sayfa: 'gundem', bolum: 'gundem' },
  { ad: 'Blog', href: '/blog/', sayfa: 'blog', bolum: 'blog' },
  { ad: 'Araştırma', href: '/#arastirma', sayfa: null, bolum: null },
  { ad: 'Kaynaklar', href: '/kaynaklar/', sayfa: 'kaynaklar', bolum: 'kaynaklar' },
  { ad: 'Hakkımızda', href: '/#hakkimizda', sayfa: null, bolum: null },
  { ad: 'Ekip', href: '/ekip/', sayfa: 'ekip', bolum: 'ekip' },
] as const;

export type Sayfa = 'ana' | 'gundem' | 'blog' | 'kaynaklar' | 'ekip' | 'diger';
