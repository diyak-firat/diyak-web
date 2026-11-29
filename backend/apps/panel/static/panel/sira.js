/*
 * Kaynak sıralama ekranı: satırları tutamaktan tutup sürükleme (fare, dokunmatik) ve klavyeyle
 * ok tuşlarıyla taşıma. Her taşımadan sonra gizli sıra kutularına 1..n yazılır; sunucu yalnızca
 * bu numaraları okur. JavaScript kapalıyken numara kutuları görünür ve elle doldurulur.
 */
(() => {
  const form = document.querySelector('[data-sira-formu]');
  if (!form) return;
  const govde = form.querySelector('[data-sira-govde]');
  const durum = form.querySelector('[data-sira-durumu]');
  const satirlar = () => [...govde.querySelectorAll('[data-sira-satiri]')];
  const baslik = (satir) => satir.querySelector('[data-sira-baslik]').textContent.trim();

  document.querySelector('[data-sira-yardim]').hidden = false;
  satirlar().forEach((satir) => {
    satir.querySelector('[data-sira-tutamak]').hidden = false;
    satir.querySelector('[data-sira-no]').hidden = false;
    satir.querySelector('[data-sira-girdi]').hidden = true;
  });

  function numarala(tasinan) {
    satirlar().forEach((satir, i) => {
      satir.querySelector('[data-sira-girdi]').value = i + 1;
      satir.querySelector('[data-sira-no]').textContent = i + 1;
    });
    // Kaydedilmemiş değişiklik uyarısı için (kaydedilmemis.js "input" olayını dinler).
    form.dispatchEvent(new Event('input', { bubbles: true }));
    if (tasinan) {
      durum.textContent = `${baslik(tasinan)}: ${satirlar().indexOf(tasinan) + 1}. sıraya taşındı.`;
    }
  }

  // --- Klavye -------------------------------------------------------------------------
  govde.addEventListener('keydown', (olay) => {
    const tutamak = olay.target.closest('[data-sira-tutamak]');
    if (!tutamak || !['ArrowUp', 'ArrowDown', 'Home', 'End'].includes(olay.key)) return;
    olay.preventDefault();
    const satir = tutamak.closest('[data-sira-satiri]');
    if (olay.key === 'ArrowUp' && satir.previousElementSibling) satir.previousElementSibling.before(satir);
    else if (olay.key === 'ArrowDown' && satir.nextElementSibling) satir.nextElementSibling.after(satir);
    else if (olay.key === 'Home') govde.prepend(satir);
    else if (olay.key === 'End') govde.append(satir);
    else return;
    tutamak.focus();
    numarala(satir);
  });

  // --- Sürükleme (Pointer Events: fare, kalem, dokunmatik) ------------------------------
  let suruklenen = null;
  let baslangicSirasi = -1;

  govde.addEventListener('pointerdown', (olay) => {
    const tutamak = olay.target.closest('[data-sira-tutamak]');
    if (!tutamak || olay.button !== 0) return;
    olay.preventDefault();
    suruklenen = tutamak.closest('[data-sira-satiri]');
    baslangicSirasi = satirlar().indexOf(suruklenen);
    suruklenen.classList.add('tasiniyor');
    govde.classList.add('surukleniyor');
  });

  // Satır DOM'da yer değiştirirken pointer capture düşebileceği için olaylar belgeden dinlenir.
  document.addEventListener('pointermove', (olay) => {
    if (!suruklenen) return;
    // İmlecin altındaki satırın orta çizgisi geçildiyse sürüklenen satırı onun öbür yanına koy.
    for (const satir of satirlar()) {
      if (satir === suruklenen) continue;
      const kutu = satir.getBoundingClientRect();
      if (olay.clientY < kutu.top || olay.clientY > kutu.bottom) continue;
      const ortasi = kutu.top + kutu.height / 2;
      const ustte = satirlar().indexOf(suruklenen) < satirlar().indexOf(satir);
      if (ustte && olay.clientY > ortasi) satir.after(suruklenen);
      else if (!ustte && olay.clientY < ortasi) satir.before(suruklenen);
      break;
    }
  });

  function birak() {
    if (!suruklenen) return;
    const satir = suruklenen;
    suruklenen = null;
    satir.classList.remove('tasiniyor');
    govde.classList.remove('surukleniyor');
    if (satirlar().indexOf(satir) !== baslangicSirasi) numarala(satir);
  }
  document.addEventListener('pointerup', birak);
  document.addEventListener('pointercancel', birak);
})();
