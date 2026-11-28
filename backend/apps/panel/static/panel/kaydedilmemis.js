/*
 * Kaydedilmemiş değişiklik uyarısı: <form data-kaydedilmemis-uyari>.
 * - Paneldeki bir bağlantıya (menü, üst bağlantı) tıklanınca kendi onay penceremiz açılır.
 * - Sekme kapatma, yenileme veya tarayıcının geri düğmesinde tarayıcılar özel pencereye izin vermez;
 *   orada tarayıcının kendi uyarısı çıkar.
 * [data-kirletmez] içindeki girdiler (ör. önizlemedeki kaydırıcı) değişiklik sayılmaz.
 */
(() => {
  const form = document.querySelector('form[data-kaydedilmemis-uyari]');
  if (!form) return;
  let kirli = false;
  const isaretle = (olay) => {
    if (!olay.target.closest('[data-kirletmez]')) kirli = true;
  };
  form.addEventListener('input', isaretle);
  form.addEventListener('change', isaretle);
  form.addEventListener('submit', () => {
    kirli = false;
  });
  window.addEventListener('beforeunload', (olay) => {
    if (kirli) olay.preventDefault();
  });

  function pencereAc(hedef) {
    const pencere = document.createElement('dialog');
    pencere.className = 'pencere';
    const baslik = Object.assign(document.createElement('h2'), { textContent: 'Kaydedilmemiş değişiklikler var' });
    const metin = Object.assign(document.createElement('p'), {
      textContent: 'Bu sayfada kaydetmediğiniz değişiklikler var. Kaydetmeden çıkarsanız kaybolur.',
    });
    const kal = Object.assign(document.createElement('button'), { type: 'button', textContent: 'Sayfada kal' });
    const cik = Object.assign(document.createElement('button'), {
      type: 'button', className: 'dugme-ikincil', textContent: 'Kaydetmeden çık',
    });
    const dugmeler = Object.assign(document.createElement('div'), { className: 'dugmeler' });
    dugmeler.append(kal, cik);
    pencere.append(baslik, metin, dugmeler);
    document.body.append(pencere);
    pencere.addEventListener('close', () => pencere.remove());
    kal.addEventListener('click', () => pencere.close());
    cik.addEventListener('click', () => {
      kirli = false;
      location.href = hedef;
    });
    pencere.showModal();
    kal.focus();
  }

  document.addEventListener('click', (olay) => {
    if (!kirli || olay.defaultPrevented || olay.button !== 0 || olay.ctrlKey || olay.metaKey || olay.shiftKey) return;
    const baglanti = olay.target.closest('a[href]');
    if (!baglanti || baglanti.target === '_blank' || baglanti.hasAttribute('download')) return;
    const adres = new URL(baglanti.href, location.href);
    if (adres.origin !== location.origin) return;
    if (adres.pathname === location.pathname && adres.hash) return; // aynı sayfada bir bölüme gitmek
    if (/\/ekler\/\d+\/$/.test(adres.pathname)) return; // PDF indirme sayfadan çıkmaz
    olay.preventDefault();
    pencereAc(adres.href);
  });
})();
