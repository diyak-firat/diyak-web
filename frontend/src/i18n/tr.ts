// Sitenin sabit metinleri, Türkçe. İngilizce karşılıkları aynı biçimde en.ts dosyasındadır.
// Yalnızca iki dilde de bulunan sayfaların (ana sayfa, ekip, kaynaklar) ve ortak parçaların (menü, alt bilgi)
// metinleri buradadır; gündem, blog ve 404 yalnızca Türkçedir ve metinleri kendi dosyalarında durur.
import type { Bolum } from '../lib/bolumler';

export type Sayfa = 'ana' | 'gundem' | 'blog' | 'kaynaklar' | 'ekip' | 'diger';

export interface MenuOgesi {
  ad: string;
  href: string;
  /** Üst menüde altı çizili görünmesi için sayfanın adı; ana sayfadaki bölümler için null. */
  sayfa: Sayfa | null;
  /** Dolu ise o bölümde içerik yokken bağlantı gösterilmez (lib/bolumler.ts, K-43). */
  bolum: Bolum | null;
  /** İngilizce menüde yalnızca Türkçe olan sayfalar için küçük bir işaret. */
  dilNotu?: string;
}

export const tr = {
  lang: 'tr',
  ogLocale: 'tr_TR',
  /** Ana sayfanın kökü; bölüm bağlantıları (/#uyelik) bunun üstüne kurulur. */
  kok: '/',

  site: {
    tamAd: 'Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu',
    resmiAd: 'Fırat Üniversitesi Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Öğrenci Topluluğu',
    universite: 'Fırat Üniversitesi',
    bagliBirim: 'Sağlık Kültür ve Spor Daire Başkanlığı · Öğrenci Toplulukları Birimi',
    aciklama:
      'Fırat Üniversitesi Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu. Türkçe için açık veri kümeleri, modeller ve araçlar üretiyoruz.',
    ogGorselAlt: 'DİYAK logosu ve Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu yazısı',
  },

  genel: {
    icerigeGec: 'İçeriğe geç',
    anaSayfa: 'DİYAK ana sayfa',
    anaMenu: 'Ana menü',
    mobilMenu: 'Mobil menü',
    menuyuAc: 'Menüyü aç',
    menuyuKapat: 'Menüyü kapat',
    uyeOl: 'Üye ol',
    /** Dil geçişi: öbür dile giden bağlantı. */
    obirDil: { kisa: 'EN', ad: 'English', lang: 'en' },
  },

  menu: [
    { ad: 'Gündem', href: '/gundem/', sayfa: 'gundem', bolum: 'gundem' },
    { ad: 'Blog', href: '/blog/', sayfa: 'blog', bolum: 'blog' },
    { ad: 'Araştırma', href: '/#arastirma', sayfa: null, bolum: null },
    { ad: 'Kaynaklar', href: '/kaynaklar/', sayfa: 'kaynaklar', bolum: 'kaynaklar' },
    { ad: 'Hakkımızda', href: '/#hakkimizda', sayfa: null, bolum: null },
    { ad: 'Ekip', href: '/ekip/', sayfa: 'ekip', bolum: 'ekip' },
  ] as MenuOgesi[],

  hero: {
    ust: 'Öğrenci Topluluğu · Bilim',
    baslik: 'Doğal Dil İşleme ve Yapay Zekâ Araştırmaları Topluluğu',
    giris:
      'Hesaplamalı dilbilim, doğal dil işleme ve büyük dil modelleri üzerine çalışıyoruz. Önceliğimiz, kaynak bakımından kısıtlı bir dil olan Türkçe için açık veri kümeleri, modeller ve araçlar üretmek.',
    ikinciDugme: { ad: 'Gündeme göz at', href: '#gundem', bolum: 'gundem' as Bolum | null },
    /** Biçimbirim adları; sözcüğün kendisi iki dilde de Türkçedir. */
    bicimbirimler: {
      kok: 'kök',
      yeterlik: 'yeterlik',
      olumsuz: 'olumsuz',
      sifatFiil: 'sıfat-fiil',
      cogul: 'çoğul',
      iyelik: 'iyelik',
    },
    ayristirma:
      'anlayamadıklarımız sözcüğünün biçimbirimleri: anla (kök), ya (yeterlik), ma (olumsuz), dık (sıfat-fiil), lar (çoğul), ımız (iyelik)',
    altYazi:
      'Tek sözcük, altı biçimbirim. Sondan eklemeli yapısıyla Türkçe, dil modelleri için hâlâ zorlu bir dil.',
  },

  arastirma: {
    baslik: 'Neler yapıyoruz',
    giris:
      'Öğretim elemanlarının rehberliğinde yürütülen çalışmaları bildiri ve makaleye dönüştürmeyi hedefliyoruz.',
    alanlar: [
      {
        baslik: 'Türkçe ve düşük kaynaklı diller',
        metin:
          'Derlem ve veri kümesi oluşturma, veri etiketleme, değerlendirme ölçütleri ve açık kaynak araçlar.',
      },
      {
        baslik: 'Büyük dil modelleri',
        metin:
          'Çalışma ilkeleri, sınırlılıkları ve sorumlu kullanımı üzerine seminer ve uygulamalı eğitimler.',
      },
      {
        baslik: 'Okuma grubu',
        metin:
          'Güncel makaleleri birlikte okuyor; bilimsel yazım, sunum ve hakemlik üzerine çalışıyoruz.',
      },
      {
        baslik: 'Yarışmalar',
        metin:
          'TEKNOFEST, TÜBİTAK ve Kaggle yarışmalarına, uluslararası konferansların ortak görevlerine takım olarak katılıyoruz.',
      },
    ],
  },

  hakkimizda: {
    ust: 'Hakkımızda',
    /** Ana cümle üç parça: vurgulu (italik) kısım ortada. */
    baslik: [
      'Türkçenin dil teknolojilerinde ',
      'güçlü bir bilim dili',
      ' olması için çalışıyoruz.',
    ],
    paragraflar: [
      "DİYAK, 2026'da Fırat Üniversitesi'nde kurulan, hesaplamalı dilbilim, doğal dil işleme ve büyük dil modelleri üzerine çalışan bir öğrenci topluluğudur. Kaynak bakımından kısıtlı bir dil olan Türkçe için derlem, veri kümesi ve açık kaynak dil işleme araçları geliştirmeyi; öğretim elemanlarının rehberliğinde yürüttüğümüz çalışmaları bildiri ve makaleye dönüştürmeyi hedefliyoruz.",
      'Seminer, uygulamalı çalıştay, okuma grubu ve uzman söyleşileri düzenliyor; ulusal ve uluslararası yarışmalara takım olarak katılıyoruz. Yapay zekâ okuryazarlığını kampüsün dışına, toplumun her kesimine taşımayı da görev ediniyoruz.',
    ],
    ilkelerBaslik: 'İlkelerimiz',
    ilkeler: [
      {
        ad: 'Bilimsel dürüstlük',
        metin: 'Yöntemlerimizi ve sonuçlarımızı şeffaf, tekrarlanabilir biçimde paylaşırız.',
      },
      {
        ad: 'Açıklık',
        metin: 'Ürettiğimiz veri kümelerini ve araçları açık kaynak olarak paylaşırız.',
      },
      {
        ad: 'Sorumluluk',
        metin:
          'Kişisel verilerin korunmasına, telif haklarına, önyargısız ve adil kullanıma özen gösteririz.',
      },
      {
        ad: 'Fırsat eşitliği',
        metin: 'Bölüm ya da sınıf şartı yok; merak eden her öğrenci katkı sunabilir.',
      },
    ],
    katilBaslik: 'Topluluğa katılın',
    katilMetin:
      'Fırat Üniversitesine kayıtlı her öğrenci üye olabilir. Üye kayıt formunu çevrim içi doldurun; başvurular en geç on gün içinde yanıtlanır.',
    kayitFormu: 'Üye kayıt formu',
    tuzuk: 'Tüzüğü oku',
  },

  kaynaklar: {
    baslik: 'Yayınlar ve açık kaynaklar',
    tumu: 'Tüm yayınlar ve kaynaklar →',
    giris: 'Topluluk üyelerinin yayınları, açık veri kümeleri ve araçlar.',
    sayfaAciklama: 'DİYAK yayınları, açık veri kümeleri ve araçları.',
    /** Türün satırdaki adı ve /kaynaklar sayfasındaki grup başlığı. */
    turler: {
      Yayın: { ad: 'Yayın', grup: 'Yayınlar' },
      'Veri kümesi': { ad: 'Veri kümesi', grup: 'Veri kümeleri' },
      Araç: { ad: 'Araç', grup: 'Araçlar' },
    },
    kopyala: 'Kopyala',
    kopyalandi: 'Kopyalandı',
    secildi: 'Metin seçildi, Ctrl+C ile kopyalayın',
  },

  ekip: {
    baslik: 'Ekip',
    sayfaAciklama: 'DİYAK akademik danışmanı, yönetimi ve birimleri.',
    donem: (d: string) => `${d} dönemi`,
    danisman: 'Akademik Danışman',
    yonetim: 'Yönetim',
    /** Birimlerde sıradan üyenin görev adı; bunun dışındaki görevler lacivert gösterilir. */
    uyeGorevi: 'Üye',
    /** Panelden gelen görev ve birim adlarının karşılıkları; Türkçede boş (adlar olduğu gibi). */
    gorevler: {} as Record<string, string>,
    birimler: {} as Record<string, string>,
    acKapa: (grup: string) => `${grup}: üyeleri gizle veya göster`,
    eposta: 'E-posta',
    iletisim: (ad: string) => `${ad}: iletişim ve profiller`,
    kisiselSayfa: 'Kişisel sayfa',
    akademikProfiller: 'Akademik profiller',
    gorevBaslik: 'Bir birimde görev almak ister misiniz?',
    gorevMetin:
      "Önce topluluğa üye olun. Birimlere katılım başvuruları dönem dönem açılır; başvuru dönemi başladığında Gündem'de duyurulur ve başvurunuzu o zaman yapabilirsiniz.",
    gundemiTakipEt: 'Gündemi takip et',
  },

  altBilgi: {
    topluluk: 'Topluluk',
    hakkimizda: 'Hakkımızda',
    gundem: 'Gündem',
    blog: 'Blog',
    ekip: 'Ekip',
    tuzuk: 'Tüzük',
    gundemRss: 'Gündem RSS',
    blogRss: 'Blog RSS',
    takipEdin: 'Bizi takip edin',
    iletisim: 'İletişim',
    danisman: 'Akademik Danışman:',
  },
};

export type Metinler = typeof tr;
