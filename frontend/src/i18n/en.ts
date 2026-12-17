// Sitenin sabit metinleri, İngilizce (/en/). Türkçe karşılıkları ve açıklamalar tr.ts dosyasındadır.
// Çeviri kelime kelime değildir: anlam aynı kalır, İngilizcenin ve NLP alanının alışılmış dili kullanılır.
// Gündem, blog ve üyelik formu yalnızca Türkçedir; onlara giden bağlantılar "(in Turkish)" notu taşır.
import type { Metinler } from './tr';

const turkce = 'in Turkish';

export const en: Metinler = {
  lang: 'en',
  ogLocale: 'en_US',
  kok: '/en/',

  site: {
    tamAd: 'Natural Language Processing and Artificial Intelligence Research Society',
    resmiAd:
      'Fırat University Natural Language Processing and Artificial Intelligence Research Student Society',
    universite: 'Fırat University',
    bagliBirim: 'Department of Health, Culture and Sports · Student Societies Office',
    aciklama:
      'The Natural Language Processing and Artificial Intelligence Research Society at Fırat University. We build open datasets, models and tools for Turkish.',
    ogGorselAlt:
      'DİYAK logo with the Turkish name of the Natural Language Processing and Artificial Intelligence Research Society',
  },

  genel: {
    icerigeGec: 'Skip to content',
    anaSayfa: 'DİYAK home',
    anaMenu: 'Main menu',
    mobilMenu: 'Mobile menu',
    menuyuAc: 'Open menu',
    menuyuKapat: 'Close menu',
    uyeOl: 'Join us',
    obirDil: { kisa: 'TR', ad: 'Türkçe', lang: 'tr' },
  },

  menu: [
    { ad: 'News', href: '/gundem/', sayfa: 'gundem', bolum: 'gundem', dilNotu: turkce },
    { ad: 'Blog', href: '/blog/', sayfa: 'blog', bolum: 'blog', dilNotu: turkce },
    { ad: 'Research', href: '/en/#arastirma', sayfa: null, bolum: null },
    { ad: 'Resources', href: '/en/resources/', sayfa: 'kaynaklar', bolum: 'kaynaklar' },
    { ad: 'About', href: '/en/#hakkimizda', sayfa: null, bolum: null },
    { ad: 'Team', href: '/en/team/', sayfa: 'ekip', bolum: 'ekip' },
  ],

  hero: {
    ust: 'Student Society · Science',
    baslik: 'Natural Language Processing and Artificial Intelligence Research Society',
    giris:
      'We work on computational linguistics, natural language processing and large language models. Our focus is on open datasets, models and tools for Turkish, which is still a low-resource language.',
    ikinciDugme: { ad: 'What we do', href: '#arastirma', bolum: null },
    bicimbirimler: {
      kok: 'root',
      yeterlik: 'ability',
      olumsuz: 'negation',
      sifatFiil: 'participle',
      cogul: 'plural',
      iyelik: 'possessive',
    },
    ayristirma:
      'The Turkish word anlayamadıklarımız (“the things we could not understand”) split into its morphemes: anla (root), ya (ability), ma (negation), dık (participle), lar (plural), ımız (possessive)',
    altYazi:
      'One word, six morphemes: “the things we could not understand”. Its agglutinative morphology still makes Turkish a hard language for language models.',
  },

  arastirma: {
    baslik: 'What we do',
    giris:
      'We aim to turn the work our members do under faculty supervision into conference papers and journal articles.',
    alanlar: [
      {
        baslik: 'Turkish and low-resource languages',
        metin:
          'Building corpora and datasets, data annotation, evaluation metrics and open-source tools.',
      },
      {
        baslik: 'Large language models',
        metin:
          'Seminars and hands-on workshops on how they work, where they fall short and how to use them responsibly.',
      },
      {
        baslik: 'Reading group',
        metin:
          'We read recent papers together and practise scientific writing, presenting and peer review.',
      },
      {
        baslik: 'Competitions',
        metin:
          'We take part as teams in TEKNOFEST, TÜBİTAK and Kaggle competitions and in shared tasks at international conferences.',
      },
    ],
  },

  hakkimizda: {
    ust: 'About us',
    baslik: ['We want Turkish to be ', 'a strong language of science', ' in language technology.'],
    paragraflar: [
      'DİYAK is a student society founded at Fırat University in 2026, working on computational linguistics, natural language processing and large language models. For Turkish, a language with limited resources, we aim to build corpora, datasets and open-source language processing tools, and to turn the work we carry out under the guidance of faculty members into conference papers and journal articles.',
      'We organise seminars, hands-on workshops, reading groups and talks with experts, and we take part in national and international competitions as teams. We also see it as our job to take AI literacy beyond the campus, to every part of society.',
    ],
    ilkelerBaslik: 'Our principles',
    ilkeler: [
      {
        ad: 'Scientific integrity',
        metin: 'We share our methods and results openly and in a reproducible way.',
      },
      {
        ad: 'Openness',
        metin: 'We share the datasets and tools we build as open source.',
      },
      {
        ad: 'Responsibility',
        metin:
          'We take care to protect personal data and respect copyright, and to use AI fairly and without bias.',
      },
      {
        ad: 'Equal opportunity',
        metin: 'No department or year requirements: any curious student can contribute.',
      },
    ],
    katilBaslik: 'Join the society',
    katilMetin:
      'Any student enrolled at Fırat University can become a member. Fill in the membership form online (in Turkish); we reply to every application within ten days.',
    kayitFormu: 'Membership form',
    tuzuk: 'Read the bylaws (in Turkish)',
  },

  kaynaklar: {
    baslik: 'Publications and open resources',
    tumu: 'All publications and resources →',
    giris: 'Publications by our members, open datasets and tools.',
    sayfaAciklama: 'Publications, open datasets and tools from DİYAK.',
    turler: {
      Yayın: { ad: 'Publication', grup: 'Publications' },
      'Veri kümesi': { ad: 'Dataset', grup: 'Datasets' },
      Araç: { ad: 'Tool', grup: 'Tools' },
    },
    kopyala: 'Copy',
    kopyalandi: 'Copied',
    secildi: 'Text selected, press Ctrl+C to copy',
  },

  ekip: {
    baslik: 'Team',
    sayfaAciklama: 'DİYAK’s faculty advisor, executive board and units.',
    donem: (d: string) => `${d} term`,
    danisman: 'Faculty Advisor',
    yonetim: 'Executive Board',
    uyeGorevi: 'Üye',
    gorevler: {
      Başkan: 'President',
      'Başkan Yardımcısı': 'Vice President',
      'Birim Sorumlusu': 'Unit Lead',
      Üye: 'Unit Member',
      'Genel Sekreter': 'General Secretary',
      Sayman: 'Treasurer',
      'Yönetim Kurulu Üyesi': 'Board Member',
    },
    birimler: {
      'Proje ve Araştırma Birimi': 'Projects and Research Unit',
      'İletişim Birimi': 'Communications Unit',
      'Etkinlik ve Sponsorluk Birimi': 'Events and Sponsorship Unit',
      'Medya ve Tasarım Birimi': 'Media and Design Unit',
    },
    acKapa: (grup: string) => `${grup}: show or hide members`,
    eposta: 'Email',
    iletisim: (ad: string) => `${ad}: contact and profiles`,
    kisiselSayfa: 'Personal website',
    akademikProfiller: 'Academic profiles',
    gorevBaslik: 'Want to join one of our units?',
    gorevMetin:
      'Become a member first. Calls for unit members open from time to time; each one is announced on our News page (in Turkish), and you can apply then.',
    gundemiTakipEt: 'Follow the news (in Turkish)',
  },

  altBilgi: {
    topluluk: 'Society',
    hakkimizda: 'About',
    gundem: 'News (in Turkish)',
    blog: 'Blog (in Turkish)',
    ekip: 'Team',
    tuzuk: 'Bylaws (in Turkish)',
    gundemRss: 'News RSS',
    blogRss: 'Blog RSS',
    takipEdin: 'Follow us',
    iletisim: 'Contact',
    danisman: 'Faculty Advisor:',
  },
};
