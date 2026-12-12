/*
 * Form oluşturucu (PANEL.md §7). Sorular gizli "alanlar" alanında JSON olarak tutulur; sunucu her
 * kayıtta şemaya göre yeniden doğrular, buradaki denetimler yalnızca kolaylıktır.
 * Bütün metinler textContent ile yazılır; editörün yazdığı hiçbir şey HTML olarak yorumlanmaz.
 */
(() => {
  const form = document.querySelector('[data-form-olusturucu]');
  const veriOgesi = document.getElementById('olusturucu-verisi');
  if (!form || !veriOgesi) return;

  const sabit = JSON.parse(veriOgesi.textContent);
  const gizli = form.elements.namedItem('alanlar');
  const liste = form.querySelector('[data-sorular]');
  const onizleme = document.querySelector('[data-form-onizleme]');
  const tekilSecim = form.querySelector('[data-tekil-alan]');
  const betik = document.currentScript || document.querySelector('script[data-gorsel-yukleme]');
  const gorselAdresi = betik.dataset.gorselYukleme;
  const kilitli = new Set(sabit.kilitli);
  const SECIMLI = new Set(sabit.secimli);
  const TEKIL_OLABILEN = new Set(['eposta', 'kisa_metin']);
  // Telefonda (700px ve altı) soru kartları kapalı gelir, başlığa dokununca açılır; masaüstünde
  // gövde her zaman açıktır (panel.css). Açık kartlar yeniden çizimde (taşıma, tür değişimi) korunur.
  const acikKartlar = new Set();

  let tanim;
  try {
    tanim = JSON.parse(gizli.value || '{"surum":1,"alanlar":[]}');
  } catch {
    tanim = { surum: 1, alanlar: [] };
  }

  // ---------- Yardımcılar ----------

  function oge(etiket, nitelik = {}, ...cocuklar) {
    const el = document.createElement(etiket);
    for (const [k, v] of Object.entries(nitelik)) {
      if (v === false || v == null) continue;
      if (k === 'metin') el.textContent = v;
      else if (k in el && typeof v !== 'string') el[k] = v;
      else el.setAttribute(k, v === true ? '' : v);
    }
    el.append(...cocuklar.filter(Boolean));
    return el;
  }

  function yeniId() {
    const mevcut = new Set(tanim.alanlar.map((a) => a.id));
    let aday;
    do {
      const sayi = new Uint8Array(3);
      crypto.getRandomValues(sayi);
      aday = 'q' + Array.from(sayi, (b) => b.toString(16).padStart(2, '0')).join('');
    } while (mevcut.has(aday));
    return aday;
  }

  function turAyarlari(tur) {
    if (SECIMLI.has(tur)) return { secenekler: ['Seçenek 1', 'Seçenek 2'] };
    if (tur === 'tarih') return { kip: 'tarih' };
    if (tur === 'olcek') return { en_az: 1, en_cok: 5 };
    return {};
  }

  function kaydet() {
    gizli.value = JSON.stringify(tanim);
    tekilGuncelle();
    onizle();
  }

  // ---------- Soru kartları ----------

  function alanKutusu(etiket, girdi, yardim) {
    const id = girdi.id || `g-${Math.random().toString(36).slice(2, 9)}`;
    girdi.id = id;
    return oge('div', { class: 'form-alan' }, oge('label', { for: id, metin: etiket }), girdi, yardim && oge('p', { class: 'form-yardim', metin: yardim }));
  }

  function onayKutusu(etiket, isaretli, degisince, kapali = false) {
    const girdi = oge('input', { type: 'checkbox', checked: isaretli, disabled: kapali });
    girdi.id = `g-${Math.random().toString(36).slice(2, 9)}`;
    girdi.addEventListener('change', () => degisince(girdi.checked));
    return oge('div', { class: 'secim-satiri-ic' }, girdi, oge('label', { for: girdi.id, metin: etiket }));
  }

  function metinGirdisi(deger, degisince, nitelik = {}) {
    const girdi = oge('input', { type: 'text', value: deger ?? '', ...nitelik });
    girdi.addEventListener('input', () => degisince(girdi.value));
    return girdi;
  }

  function secimGirdisi(secenekler, deger, degisince, kapali = false) {
    const s = oge('select', { disabled: kapali });
    for (const [d, ad] of secenekler) s.append(oge('option', { value: String(d), metin: ad, selected: String(d) === String(deger) }));
    s.addEventListener('change', () => degisince(s.value));
    return s;
  }

  function kart(alan, sira) {
    const kilit = kilitli.has(alan.id);
    const guncelle = (anahtar, deger) => {
      if (deger === '' || deger == null || deger === false) delete alan[anahtar];
      else alan[anahtar] = deger;
      kaydet();
    };

    const turSecimi = secimGirdisi(Object.entries(sabit.turler), alan.tur, (tur) => {
      const ortak = { id: alan.id, tur, etiket: alan.etiket, zorunlu: alan.zorunlu };
      if (alan.aciklama) ortak.aciklama = alan.aciklama;
      if (alan.gorsel) ortak.gorsel = alan.gorsel;
      tanim.alanlar[sira] = { ...ortak, ...turAyarlari(tur) };
      ciz();
    }, kilit);
    turSecimi.setAttribute('aria-label', `${sira + 1}. sorunun türü`);

    const tasi = (yon) => {
      const hedef = sira + yon;
      [tanim.alanlar[sira], tanim.alanlar[hedef]] = [tanim.alanlar[hedef], tanim.alanlar[sira]];
      ciz();
      liste.querySelectorAll('.soru-kart')[hedef]?.querySelector(`[data-tasi="${yon}"]`)?.focus();
    };
    const govdeId = `soru-govde-${alan.id}`;
    const acik = acikKartlar.has(alan.id);
    const ozet = oge(
      'button',
      { type: 'button', class: 'soru-ozet', 'aria-expanded': String(acik), 'aria-controls': govdeId },
      oge('span', { class: 'soru-ozet-metin', metin: alan.etiket || 'Adsız soru' }),
      oge('span', { class: 'soru-ok', 'aria-hidden': 'true' }),
    );
    ozet.addEventListener('click', () => {
      const simdi = !acikKartlar.has(alan.id);
      if (simdi) acikKartlar.add(alan.id);
      else acikKartlar.delete(alan.id);
      ozet.setAttribute('aria-expanded', String(simdi));
      ozet.closest('.soru-kart').classList.toggle('acik', simdi);
    });
    const ust = oge(
      'div',
      { class: 'soru-kart-ust' },
      oge('span', { class: 'soru-no', metin: `${sira + 1}.` }),
      ozet,
      turSecimi,
      oge('span', { class: 'bosluk' }),
      oge('button', { type: 'button', class: 'metin-dugme', 'data-tasi': '-1', disabled: sira === 0, metin: 'Yukarı', 'aria-label': `${sira + 1}. soruyu yukarı taşı` }),
      oge('button', { type: 'button', class: 'metin-dugme', 'data-tasi': '1', disabled: sira === tanim.alanlar.length - 1, metin: 'Aşağı', 'aria-label': `${sira + 1}. soruyu aşağı taşı` }),
      oge('button', {
        type: 'button', class: 'metin-dugme', 'data-sil': '', disabled: kilit, metin: 'Sil',
        title: kilit ? 'Yanıt geldiği için silinemez' : '', 'aria-label': `${sira + 1}. soruyu sil`,
      }),
    );
    ust.querySelector('[data-tasi="-1"]').addEventListener('click', () => tasi(-1));
    ust.querySelector('[data-tasi="1"]').addEventListener('click', () => tasi(1));
    ust.querySelector('[data-sil]').addEventListener('click', () => {
      tanim.alanlar.splice(sira, 1);
      ciz();
    });

    const govde = oge('div', { class: 'soru-kart-govde', id: govdeId });
    govde.append(
      alanKutusu('Soru', metinGirdisi(alan.etiket, (v) => {
        guncelle('etiket', v);
        ozet.querySelector('.soru-ozet-metin').textContent = v || 'Adsız soru';
      }, { maxlength: 200 })),
      alanKutusu('Açıklama (isteğe bağlı)', metinGirdisi(alan.aciklama, (v) => guncelle('aciklama', v), { maxlength: 500 })),
      onayKutusu('Zorunlu', !!alan.zorunlu, (v) => { alan.zorunlu = v; kaydet(); }),
    );

    if (alan.tur === 'kisa_metin') {
      govde.append(alanKutusu('Biçim denetimi', secimGirdisi([['', 'Yok'], ...Object.entries(sabit.bicimler)], alan.bicim || '', (v) => guncelle('bicim', v))));
    }
    if (SECIMLI.has(alan.tur)) {
      const alanSec = oge('textarea', { rows: Math.max(3, (alan.secenekler || []).length) });
      alanSec.value = (alan.secenekler || []).join('\n');
      alanSec.addEventListener('input', () => {
        alan.secenekler = alanSec.value.split('\n').map((s) => s.trim()).filter(Boolean);
        kaydet();
      });
      govde.append(alanKutusu('Seçenekler', alanSec, 'Her satıra bir seçenek (2–50).' + (kilit ? ' Yanıt geldiği için var olan seçenekler çıkarılamaz.' : '')));
      govde.append(onayKutusu('Sona “Diğer: ___” seçeneği ekle', !!alan.diger, (v) => guncelle('diger', v), kilit && alan.diger));
      if (alan.tur === 'coklu_secim') {
        const sayi = oge('input', { type: 'number', min: 1, max: 50, value: alan.en_fazla ?? '' });
        sayi.addEventListener('input', () => guncelle('en_fazla', sayi.value ? Number(sayi.value) : ''));
        govde.append(alanKutusu('En fazla seçim (isteğe bağlı)', sayi));
      }
    }
    if (alan.tur === 'tarih') {
      const tip = alan.kip === 'tarih_saat' ? 'datetime-local' : 'date';
      const sinir = (anahtar, etiket) => {
        const g = oge('input', { type: tip, value: alan[anahtar] ?? '' });
        g.addEventListener('change', () => guncelle(anahtar, g.value));
        return alanKutusu(etiket, g);
      };
      govde.append(
        alanKutusu('Tür', secimGirdisi(Object.entries(sabit.kipler), alan.kip, (v) => {
          alan.kip = v;
          delete alan.en_erken;
          delete alan.en_gec;
          ciz();
        }, kilit)),
        oge('div', { class: 'alan-cifti' }, sinir('en_erken', 'En erken (isteğe bağlı)'), sinir('en_gec', 'En geç (isteğe bağlı)')),
      );
    }
    if (alan.tur === 'olcek') {
      const sayilar = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => [a + i, String(a + i)]);
      govde.append(
        oge('div', { class: 'alan-cifti' },
          alanKutusu('Başı', secimGirdisi(sayilar(0, 1), alan.en_az, (v) => guncelle('en_az', Number(v)), kilit)),
          alanKutusu('Sonu', secimGirdisi(sayilar(2, 10), alan.en_cok, (v) => guncelle('en_cok', Number(v)), kilit))),
        oge('div', { class: 'alan-cifti' },
          alanKutusu('Baştaki etiket (isteğe bağlı)', metinGirdisi(alan.etiket_en_az, (v) => guncelle('etiket_en_az', v), { maxlength: 50, placeholder: 'ör. Hiç' })),
          alanKutusu('Sondaki etiket (isteğe bağlı)', metinGirdisi(alan.etiket_en_cok, (v) => guncelle('etiket_en_cok', v), { maxlength: 50, placeholder: 'ör. Çok' }))),
      );
    }
    if (alan.tur === 'onay') govde.append(belgeSecimi(alan));
    govde.append(gorselAlani(alan));
    return oge('div', { class: acik ? 'soru-kart acik' : 'soru-kart' }, ust, govde);
  }

  function gorselAlani(alan) {
    const durum = oge('p', { class: 'form-hata', role: 'alert', hidden: true });
    const dosya = oge('input', { type: 'file', accept: 'image/jpeg,image/png,image/webp' });
    // dosya.js: tarayıcının "Dosya seçilmedi" kutusu yerine düğme ve durum yazısı
    Object.assign(dosya.dataset, {
      dosyaSecici: '',
      dugme: alan.gorsel ? 'Başka görsel seç' : 'Görsel seç',
      yuklu: alan.gorsel ? 'Görsel eklendi' : 'Görsel seçilmedi',
    });
    const kutu = oge('div', { class: 'form-alan' });
    const etiket = oge('label', { metin: 'Görsel (isteğe bağlı)' });
    dosya.id = `g-${Math.random().toString(36).slice(2, 9)}`;
    etiket.htmlFor = dosya.id;
    kutu.append(etiket);
    if (alan.gorsel) {
      const kaldir = oge('button', { type: 'button', class: 'metin-dugme', metin: 'Görseli kaldır' });
      kaldir.addEventListener('click', () => {
        delete alan.gorsel;
        ciz();
      });
      kutu.append(oge('p', {}, oge('span', { class: 'ikincil', metin: 'Görsel eklendi. ' }), kaldir));
    }
    kutu.append(dosya, durum);
    dosya.addEventListener('change', async () => {
      if (!dosya.files.length) return;
      durum.hidden = true;
      const veri = new FormData();
      veri.append('dosya', dosya.files[0]);
      veri.append('csrfmiddlewaretoken', form.elements.namedItem('csrfmiddlewaretoken').value);
      try {
        const yanit = await fetch(gorselAdresi, { method: 'POST', body: veri, credentials: 'same-origin' });
        const sonuc = await yanit.json();
        if (!yanit.ok) throw new Error(sonuc.hata || 'Görsel yüklenemedi.');
        alan.gorsel = sonuc.gorsel;
        ciz();
      } catch (hata) {
        durum.textContent = hata.message || 'Görsel yüklenemedi.';
        durum.hidden = false;
      }
    });
    return kutu;
  }

  // ---------- Belgeler (PDF) ----------
  // PDF'ler "Form ve sorular" sekmesindeki Belgeler bölümünden ya da doğrudan onay sorusunun içinden
  // yüklenir; sayfadan ayrılmadan (fetch) eklenip kaldırılır.

  const belgeKutusu = form.querySelector('[data-belgeler]');
  const csrf = () => form.elements.namedItem('csrfmiddlewaretoken').value;

  async function belgeIstegi(adres, veri) {
    veri.append('csrfmiddlewaretoken', csrf());
    const yanit = await fetch(adres, { method: 'POST', body: veri, credentials: 'same-origin', headers: { Accept: 'application/json' } });
    const sonuc = await yanit.json().catch(() => ({}));
    if (!yanit.ok) throw new Error(sonuc.hata || 'İşlem yapılamadı.');
    return sonuc;
  }

  async function belgeYukle(dosya, ad) {
    const veri = new FormData();
    veri.append('ad', ad);
    veri.append('dosya', dosya);
    const ek = await belgeIstegi(belgeKutusu.dataset.ekEkle, veri);
    sabit.ekler.push(ek);
    belgeleriCiz();
    return ek;
  }

  function belgeleriCiz() {
    if (!belgeKutusu) return;
    const liste = belgeKutusu.querySelector('[data-belge-listesi]');
    const hata = belgeKutusu.querySelector('[data-belge-hata]');
    liste.replaceChildren(...sabit.ekler.map((ek) => {
      const kaldir = oge('button', { type: 'button', class: 'metin-dugme', metin: 'Kaldır', 'aria-label': `${ek.ad} belgesini kaldır` });
      kaldir.addEventListener('click', async () => {
        hata.hidden = true;
        try {
          await belgeIstegi(belgeKutusu.dataset.ekSil.replace(/\/0\/sil\/$/, `/${ek.id}/sil/`), new FormData());
          sabit.ekler.splice(sabit.ekler.indexOf(ek), 1);
          belgeleriCiz();
          ciz();
        } catch (h) {
          hata.textContent = h.message;
          hata.hidden = false;
        }
      });
      return oge('li', {}, oge('a', { href: ek.adres, metin: `${ek.ad} (PDF)` }), ' ', kaldir);
    }));
    if (!sabit.ekler.length) liste.append(oge('li', { class: 'ikincil', metin: 'Henüz belge yok.' }));
  }

  function belgeSecimi(alan) {
    const kutu = oge('div');
    if (!belgeKutusu) {
      kutu.append(oge('p', { class: 'form-yardim', metin: 'Bu soruya bir PDF (ör. etkinlik kuralları) bağlamak için formu önce bir kez kaydedin.' }));
      return kutu;
    }
    if (sabit.ekler.length) {
      const belgeler = [['', 'Yok'], ...sabit.ekler.map((e) => [e.id, `${e.ad} (PDF)`])];
      kutu.append(alanKutusu('Bağlı belge', secimGirdisi(belgeler, alan.ek ?? '', (v) => {
        if (v) alan.ek = Number(v);
        else delete alan.ek;
        kaydet();
      }), 'Formda “soru (belge, PDF)” şeklinde görünür.'));
    }
    const dosya = oge('input', { type: 'file', accept: 'application/pdf,.pdf' });
    dosya.id = `b-${Math.random().toString(36).slice(2, 9)}`;
    Object.assign(dosya.dataset, { dosyaSecici: '', dugme: 'PDF seç', yuklu: 'PDF seçilmedi' });
    const hata = oge('p', { class: 'form-hata', role: 'alert', hidden: true });
    dosya.addEventListener('change', async () => {
      if (!dosya.files.length) return;
      hata.hidden = true;
      try {
        const ek = await belgeYukle(dosya.files[0], dosya.files[0].name.replace(/\.pdf$/i, ''));
        alan.ek = ek.id;
        ciz();
      } catch (h) {
        hata.textContent = h.message;
        hata.hidden = false;
      }
    });
    kutu.append(alanKutusu(sabit.ekler.length ? 'veya yeni PDF yükleyip bağla' : 'Bağlı belge (PDF, isteğe bağlı)', dosya), hata);
    return kutu;
  }

  if (belgeKutusu) {
    const ekle = belgeKutusu.querySelector('[data-belge-ekle]');
    const adGirdisi = belgeKutusu.querySelector('[data-belge-adi]');
    const dosyaGirdisi = belgeKutusu.querySelector('[data-belge-dosyasi]');
    const hata = belgeKutusu.querySelector('[data-belge-hata]');
    ekle.hidden = false;
    ekle.addEventListener('click', async () => {
      hata.hidden = true;
      if (!dosyaGirdisi.files.length) {
        hata.textContent = 'PDF dosyası seçin.';
        hata.hidden = false;
        return;
      }
      try {
        await belgeYukle(dosyaGirdisi.files[0], adGirdisi.value.trim() || dosyaGirdisi.files[0].name.replace(/\.pdf$/i, ''));
        adGirdisi.value = '';
        dosyaGirdisi.value = '';
        dosyaGirdisi.dispatchEvent(new Event('change')); // dosya.js durum yazısı sıfırlansın
        ciz();
      } catch (h) {
        hata.textContent = h.message;
        hata.hidden = false;
      }
    });
    belgeleriCiz();
  }

  function ciz() {
    liste.replaceChildren(...tanim.alanlar.map(kart));
    if (!tanim.alanlar.length) liste.append(oge('p', { class: 'bos-durum', metin: 'Soru yok. Aşağıdan soru ekleyin.' }));
    kaydet();
  }

  // ---------- Tekil alan seçimi ----------

  function tekilGuncelle() {
    const secili = tekilSecim.value || tekilSecim.dataset.secili;
    tekilSecim.dataset.secili = '';
    const uygun = tanim.alanlar.filter((a) => TEKIL_OLABILEN.has(a.tur) && a.zorunlu);
    tekilSecim.replaceChildren(oge('option', { value: '', metin: 'Yok' }));
    for (const a of uygun) tekilSecim.append(oge('option', { value: a.id, metin: a.etiket || a.id, selected: a.id === secili }));
  }

  // ---------- Önizleme (sunucudaki _gorunum.html ile aynı yapı) ----------

  function deger(ad) {
    const el = form.elements.namedItem(ad);
    if (!el) return '';
    return el.type === 'checkbox' ? el.checked : el.value.trim();
  }

  function onizlemeSorusu(a) {
    const zorunlu = a.zorunlu ? oge('span', { class: 'zorunlu', metin: ' *' }) : null;
    const k = oge('fieldset', { class: 'soru' }, oge('legend', {}, a.etiket || '[Soru]', zorunlu));
    if (a.aciklama) k.append(oge('p', { class: 'form-yardim', metin: a.aciklama }));
    if (a.gorsel) k.append(oge('img', { class: 'soru-gorseli', src: sabit.medya + a.gorsel, alt: '' }));
    const secim = (tip, metin) => oge('label', { class: 'secim-satiri-ic' }, oge('input', { type: tip, disabled: true }), ` ${metin}`);
    if (a.tur === 'uzun_metin') k.append(oge('textarea', { rows: 3, disabled: true }));
    else if (a.tur === 'tek_secim' || a.tur === 'coklu_secim') {
      const tip = a.tur === 'tek_secim' ? 'radio' : 'checkbox';
      for (const s of a.secenekler || []) k.append(secim(tip, s));
      if (a.diger) k.append(oge('label', { class: 'secim-satiri-ic' }, oge('input', { type: tip, disabled: true }), ' Diğer: ', oge('input', { type: 'text', disabled: true })));
      if (a.en_fazla) k.append(oge('p', { class: 'form-yardim', metin: `En fazla ${a.en_fazla} seçim.` }));
    } else if (a.tur === 'acilir_liste') {
      const s = oge('select', { disabled: true }, oge('option', { metin: 'Seçin' }));
      for (const x of a.secenekler || []) s.append(oge('option', { metin: x }));
      if (a.diger) s.append(oge('option', { metin: 'Diğer' }));
      k.append(s);
    } else if (a.tur === 'tarih') k.append(oge('input', { type: a.kip === 'tarih_saat' ? 'datetime-local' : 'date', disabled: true }));
    else if (a.tur === 'olcek') {
      // Sunucudaki şablonla aynı yapı; olcek.js kaydırıcıya çevirir (önizlemede denenebilir).
      const secenekler = oge('div', { class: 'olcek-secenekler' });
      for (let i = a.en_az; i <= a.en_cok; i += 1) secenekler.append(oge('label', {}, oge('input', { type: 'radio', value: String(i), disabled: true }), ` ${i}`));
      const o = oge('div', {
        class: 'olcek', 'data-olcek': true, 'data-etiket': a.etiket || 'Ölçek', 'data-zorunlu': a.zorunlu ? '1' : '',
        'data-uc-az': a.etiket_en_az || '', 'data-uc-cok': a.etiket_en_cok || '',
      }, secenekler);
      k.append(o);
    } else if (a.tur === 'onay') {
      const belge = sabit.ekler.find((e) => e.id === a.ek);
      const baglanti = belge ? oge('a', { href: belge.adres, metin: `${belge.ad}, PDF` }) : null;
      const etiket = oge('span', {}, a.etiket || '[Soru]', belge ? ' (' : '', baglanti, belge ? ')' : '', zorunlu);
      const kutu = oge('div', { class: 'soru' }, oge('label', { class: 'secim-satiri-ic' }, oge('input', { type: 'checkbox', disabled: true }), etiket));
      if (a.aciklama) kutu.append(oge('p', { class: 'form-yardim', metin: a.aciklama }));
      return kutu;
    }
    else {
      const yer = { ogrenci_no: 'Öğrenci numarası', telefon: '0555 123 45 67' }[a.bicim];
      k.append(oge('input', { type: a.tur === 'eposta' ? 'email' : 'text', disabled: true, placeholder: yer }));
    }
    return k;
  }

  function onizle() {
    // Ankette kontenjan ve yedek liste yok (sunucu da boşaltır).
    const kontenjan = form.querySelector('[data-kontenjan-alani]');
    if (kontenjan) kontenjan.hidden = deger('kayit_usulu') === 'anket';
    if (!onizleme) return;
    const parcalar = [oge('h1', { metin: deger('baslik') || '[Başlık]' })];
    if (deger('aciklama')) parcalar.push(oge('p', { class: 'form-aciklama', metin: deger('aciklama') }));
    parcalar.push(...tanim.alanlar.map(onizlemeSorusu));
    const kisisel = oge('fieldset', { class: 'soru' }, oge('legend', { metin: 'Kişisel veriler' }));
    const metin = sabit.aydinlatma[deger('aydinlatma_metni')];
    const metinBaglantisi = oge('a', { href: '#onizleme-aydinlatma', metin: 'Aydınlatma metnini' });
    metinBaglantisi.addEventListener('click', () => { onizleme.querySelector('#onizleme-aydinlatma').open = true; });
    kisisel.append(oge('label', { class: 'secim-satiri-ic' }, oge('input', { type: 'checkbox', disabled: true }), oge('span', {}, metinBaglantisi, ' okudum ve anladım. ', oge('span', { class: 'zorunlu', metin: '*' }))));
    if (deger('acik_riza_gerekli')) {
      kisisel.append(oge('label', { class: 'secim-satiri-ic' }, oge('input', { type: 'checkbox', disabled: true }), ` ${deger('acik_riza_metni') || '[Açık rıza cümlesi]'} `, oge('span', { class: 'ikincil', metin: '(isteğe bağlı)' })));
    }
    parcalar.push(kisisel);
    if (metin) {
      // Aydınlatma metninin tamamı ve resmî kaynağı (sunucudaki _gorunum.html ile aynı).
      const govde = oge('div', { class: 'aydinlatma-metni' });
      for (const paragraf of metin.metin.split(/\n\s*\n/)) {
        const p = oge('p');
        paragraf.split('\n').forEach((satir, i) => { if (i) p.append(oge('br')); p.append(satir); });
        govde.append(p);
      }
      if (metin.kaynak) govde.append(oge('p', {}, oge('a', { href: metin.kaynak, target: '_blank', rel: 'noopener noreferrer', metin: 'Metnin resmî kaynağı' })));
      parcalar.push(oge('details', { id: 'onizleme-aydinlatma', class: 'ust-bosluk' }, oge('summary', { metin: metin.baslik }), govde));
    }
    parcalar.push(oge('p', { class: 'ust-bosluk' }, oge('button', { type: 'button', disabled: true, metin: sabit.dugmeler[deger('kayit_usulu')] || 'Gönder' })));
    const sonra = oge('div', { class: 'bilgi ust-bosluk' }, oge('p', {}, oge('strong', { metin: 'Gönderimden sonra: ' }), deger('tesekkur_mesaji') || sabit.tesekkurler[deger('kayit_usulu')] || 'Yanıtınız alındı.'));
    if (deger('tesekkur_baglantisi')) sonra.append(oge('p', { metin: deger('tesekkur_baglantisi') }));
    parcalar.push(sonra);
    onizleme.replaceChildren(...parcalar);
    if (window.diyakOlcek) window.diyakOlcek(onizleme);
  }

  // ---------- Başlat ----------

  const ekle = form.querySelector('[data-soru-ekle]');
  ekle.hidden = false;
  ekle.querySelector('[data-soru-ekle-dugme]').addEventListener('click', () => {
    const tur = ekle.querySelector('select').value;
    const id = yeniId();
    tanim.alanlar.push({ id, tur, etiket: '', zorunlu: false, ...turAyarlari(tur) });
    acikKartlar.add(id);
    ciz();
    const kartlar = liste.querySelectorAll('.soru-kart');
    kartlar[kartlar.length - 1].querySelector('input[type="text"]').focus();
  });
  // Önizleme formun içinde; önizlemedeki kaydırıcıyı oynatmak önizlemeyi yeniden çizmesin.
  const ayarDegisti = (olay) => {
    if (!onizleme || !onizleme.contains(olay.target)) onizle();
  };
  form.addEventListener('input', ayarDegisti);
  // Metin kutuları zaten "input" ile güncellenir; odak çıkınca gelen "change" önizlemeyi ikinci kez
  // çizip imlecin altındaki öğeyi değiştirmesin.
  form.addEventListener('change', (olay) => {
    if (!['text', 'textarea', 'url', 'email', 'number'].includes(olay.target.type)) ayarDegisti(olay);
  });
  ciz();
})();
