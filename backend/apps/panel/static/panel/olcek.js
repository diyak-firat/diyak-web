/*
 * Ölçek sorusu: radyo düğmelerini kaydırıcıya çevirir (fare, dokunma veya ok tuşlarıyla).
 * JavaScript kapalıyken radyo düğmeleri olduğu gibi çalışır. Kaydırıcı, kişi dokunana kadar
 * "seçilmedi" durumundadır; böylece dokunulmamış bir ölçek ortadaki değeri göndermez.
 * Kullanım: window.diyakOlcek(kapsayici) — kapsayıcıdaki bütün [data-olcek] öğelerini çevirir.
 */
(() => {
  function cevir(kutu) {
    if (kutu.dataset.olcekHazir) return;
    kutu.dataset.olcekHazir = '1';
    kutu.classList.add('olcek-hazir');
    const radyolar = [...kutu.querySelectorAll('input[type="radio"]')];
    if (radyolar.length < 2) return;
    const degerler = radyolar.map((r) => Number(r.value));
    const enAz = Math.min(...degerler);
    const enCok = Math.max(...degerler);

    const el = (etiket, nitelik = {}, metin = '') => {
      const o = document.createElement(etiket);
      for (const [k, v] of Object.entries(nitelik)) o.setAttribute(k, v);
      if (metin) o.textContent = metin;
      return o;
    };
    const kaydirici = el('input', {
      type: 'range', min: enAz, max: enCok, step: 1, value: Math.round((enAz + enCok) / 2),
      'aria-label': kutu.dataset.etiket || 'Ölçek', class: 'secilmedi', 'aria-valuetext': 'Seçilmedi',
    });
    // Sayılar kaydırıcının hemen altında, aynı genişlikte durur; uç etiketleri iki yanda.
    const sayilar = el('div', { class: 'olcek-sayilar', 'aria-hidden': 'true' });
    // Her sayı, başparmağın o değerdeki merkezinin altına konur: 10px + (genişlik - 20px) × oran.
    degerler.forEach((d) => {
      const oran = (d - enAz) / (enCok - enAz);
      const sayi = el('span', {}, String(d));
      sayi.style.left = `calc(10px + (100% - 20px) * ${oran})`;
      sayilar.append(sayi);
    });
    const kolon = el('div', { class: 'olcek-kolon' });
    kolon.append(kaydirici, sayilar);
    const satir = el('div', { class: 'olcek-kaydirici' });
    if (kutu.dataset.ucAz) satir.append(el('span', { class: 'olcek-uc' }, kutu.dataset.ucAz));
    satir.append(kolon);
    if (kutu.dataset.ucCok) satir.append(el('span', { class: 'olcek-uc' }, kutu.dataset.ucCok));
    const durum = el('p', { class: 'olcek-deger', 'aria-live': 'polite' }, 'Henüz seçilmedi');
    const kaldir = el('button', { type: 'button', class: 'metin-dugme', hidden: '' }, 'Seçimi kaldır');

    const sec = () => {
      const deger = Number(kaydirici.value);
      kaydirici.classList.remove('secilmedi');
      kaydirici.setAttribute('aria-valuetext', String(deger));
      durum.textContent = `Seçiminiz: ${deger}`;
      for (const r of radyolar) r.checked = Number(r.value) === deger;
      if (!kutu.dataset.zorunlu) kaldir.hidden = false;
    };
    kaydirici.addEventListener('input', sec);
    kaydirici.addEventListener('pointerup', sec);
    kaydirici.addEventListener('keyup', sec);
    kaldir.addEventListener('click', () => {
      for (const r of radyolar) r.checked = false;
      kaydirici.classList.add('secilmedi');
      kaydirici.setAttribute('aria-valuetext', 'Seçilmedi');
      durum.textContent = 'Henüz seçilmedi';
      kaldir.hidden = true;
    });
    const secili = radyolar.find((r) => r.checked);
    if (secili) {
      kaydirici.value = secili.value;
      sec();
    }
    kutu.querySelector('.olcek-secenekler').hidden = true;
    kutu.append(satir, el('div', { class: 'olcek-alt' }));
    kutu.lastChild.append(durum, kaldir);
  }

  window.diyakOlcek = (kapsayici = document) => kapsayici.querySelectorAll('[data-olcek]').forEach(cevir);
  window.diyakOlcek();
})();
