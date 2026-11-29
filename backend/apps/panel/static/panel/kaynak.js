/*
 * Kaynak düzenleme ekranı: canlı önizleme ve türe göre bilgi satırı örneği.
 * JavaScript kapalıyken form olduğu gibi çalışır; önizleme son kaydedilen hali gösterir.
 * Metinler textContent ile yazılır; HTML olarak yorumlanmaz.
 */
(() => {
  const form = document.querySelector('[data-kaynak-formu]');
  const onizleme = document.querySelector('.onizleme-kaynak');
  if (!form || !onizleme) return;

  const alan = (ad) => form.elements.namedItem(ad);
  const hedef = (ad) => onizleme.querySelector(`[data-onizleme-${ad}]`);
  const ornekVerisi = document.getElementById('kaynak-ornekleri');
  const ornekler = ornekVerisi ? JSON.parse(ornekVerisi.textContent) : {};
  const pdfVar = Boolean(form.querySelector('[data-onizleme-pdf-var]'));

  function metin(ad, yerTutucu) {
    hedef(ad).textContent = alan(ad).value.trim() || yerTutucu;
  }

  function baglantilar() {
    const kutu = hedef('baglantilar');
    kutu.replaceChildren();
    const adlar = [];
    const kaldir = alan('pdf_kaldir');
    const pdfSecildi = alan('pdf').files.length > 0;
    if (pdfSecildi || (pdfVar && !(kaldir && kaldir.checked))) {
      adlar.push(alan('pdf_adi').value.trim() || 'PDF');
    }
    form.querySelectorAll('[data-baglanti-satiri]').forEach((satir) => {
      const [ad, url] = satir.querySelectorAll('input');
      if (ad.value.trim() && url.value.trim()) adlar.push(ad.value.trim());
    });
    adlar.forEach((ad) => {
      const oge = document.createElement('span');
      oge.textContent = ad;
      kutu.append(oge);
    });
    kutu.hidden = adlar.length === 0;
  }

  function guncelle() {
    const tur = alan('tur');
    hedef('tur').textContent = tur.options[tur.selectedIndex].text;
    alan('bilgi').placeholder = ornekler[tur.value] || '';
    metin('baslik', '[Başlık]');
    metin('bilgi', '[Bilgi satırı]');
    const aciklama = hedef('aciklama');
    aciklama.replaceChildren(
      ...alan('aciklama').value.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean)
        .map((p) => Object.assign(document.createElement('p'), { textContent: p })),
    );
    aciklama.hidden = !aciklama.childElementCount;
    baglantilar();
    const bibtex = alan('bibtex').value.trim();
    hedef('bibtex').textContent = bibtex;
    hedef('bibtex-kutu').hidden = !bibtex;
  }

  // Boş ek bağlantı satırları gizlenir; "Bağlantı ekle" sıradakini açar (JS kapalıyken hepsi görünür).
  const ekle = form.querySelector('[data-baglanti-ekle]');
  const gizliSatirlar = () => form.querySelectorAll('[data-ek-satir][hidden]');
  form.querySelectorAll('[data-ek-satir]').forEach((satir) => (satir.hidden = true));
  if (ekle && gizliSatirlar().length) {
    ekle.hidden = false;
    ekle.addEventListener('click', () => {
      const satir = gizliSatirlar()[0];
      satir.hidden = false;
      satir.querySelector('input').focus();
      ekle.hidden = gizliSatirlar().length === 0;
    });
  }

  form.addEventListener('input', guncelle);
  form.addEventListener('change', guncelle);
  guncelle();
})();
