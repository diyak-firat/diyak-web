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
  eposta: 'firat.diyak@gmail.com',
  kurulusYili: 2026,
  belgeler: {
    tuzuk: '/belgeler/tuzuk.pdf',
  },
  // Üyelik kaydı paneldeki "Üyelik kaydı" formuyla alınır (formun adresi başlığından üretilir).
  // Form yeniden açılırsa ve adresi değişirse burası güncellenir. Kayıt sayfaları form.<alan-adi>
  // adresindedir (K-42); önüne derlemede KAYIT_KOKU eklenir (lib/api.mjs).
  uyeKayitFormu: '/kayit/uyelik-kaydi/',
  // Üst menüde gösterilen kurum logoları. logo: null ise kesikli yer tutucu çıkar.
  // SKS'nin ayrı bir logosu yok; adı alt bilgide yazar (Tüzük 9/7 "adı ve/veya logosu", K-22).
  kurumlar: [
    {
      kisa: 'FÜ',
      ad: 'Fırat Üniversitesi',
      adEn: 'Fırat University',
      url: 'https://www.firat.edu.tr',
      logo: '/logolar/firat.svg',
    },
  ] as { kisa: string; ad: string; adEn: string; url: string; logo: string | null }[],
  sosyal: [
    { ad: 'LinkedIn', url: '#' },
    { ad: 'Instagram', url: 'https://www.instagram.com/fu.diyak/' },
    { ad: 'GitHub', url: 'https://github.com/diyak-firat' },
    { ad: 'Hugging Face', url: '#' },
    { ad: 'Kaggle', url: '#' },
  ],
};

// Üst menü ve dile bağlı metinler src/i18n/ altındadır (tr.ts, en.ts).
