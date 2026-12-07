/*
 * Blog yazısı düzenleme ekranı: canlı önizleme (başlık, özet, yazar, konular, makale künyesi, metin).
 * JavaScript kapalıyken form olduğu gibi çalışır; önizleme son kaydedilen hali gösterir.
 * Kapak görseli önizlemede kaydedilince görünür.
 */
(() => {
  const form = document.querySelector('[data-blog-formu]');
  const onizleme = document.querySelector('.onizleme');
  if (!form || !onizleme) return;

  const deger = (ad) => (form.elements.namedItem(ad)?.value || '').trim();
  const hedef = (ad) => onizleme.querySelector(`[data-onizleme-${ad}]`);

  function guncelle() {
    hedef('baslik').textContent = deger('baslik') || '[Başlık]';
    hedef('ozet').textContent = deger('ozet') || '[Özet]';

    const yazar = deger('yazar');
    hedef('yazar').hidden = !yazar;
    hedef('yazar-adi').textContent = yazar;

    // Sunucudaki gibi: virgülle ayrılır, tekrarlar atılır, en fazla 5 (apps/blog/models.py).
    const gorulen = new Set();
    const konular = deger('konular')
      .split(',')
      .map((k) => k.trim().replace(/\s+/g, ' '))
      .filter((k) => k && !gorulen.has(k.toLocaleLowerCase('tr')) && gorulen.add(k.toLocaleLowerCase('tr')))
      .slice(0, 5);
    hedef('konular').replaceChildren(
      ...konular.map((k) => Object.assign(document.createElement('span'), { className: 'onizleme-etiket', textContent: k })),
    );

    const makale = deger('makale_baslik');
    hedef('makale').hidden = !makale;
    hedef('makale-baslik').textContent = makale;
    const yazarlar = deger('makale_yazarlar');
    const yerYil = [deger('makale_yer'), deger('makale_yil')].filter(Boolean).join(', ');
    const kunye = [yazarlar, yerYil].filter(Boolean).join(' · ');
    hedef('makale-kunye').textContent = kunye;
    hedef('makale-kunye-kutu').hidden = !kunye;
  }

  form.addEventListener('input', guncelle);
  form.addEventListener('change', guncelle);
  // Gövde editörden gelir (editor.js); yalnızca izin listesindeki öğeleri içerir, sunucu ayrıca temizler.
  form.addEventListener('editor-degisti', (olay) => {
    hedef('govde').innerHTML = olay.detail.html;
  });
  guncelle();
})();
