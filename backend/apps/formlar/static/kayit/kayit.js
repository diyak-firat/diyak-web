/*
 * Formun doldurulan sayfası: hata varsa özet kutusuna odaklanır; "Diğer" metni yazılınca ilgili
 * "Diğer" seçeneği kendiliğinden seçilir. JavaScript kapalıyken form olduğu gibi çalışır.
 */
(() => {
  const ozet = document.getElementById('hata-ozeti');
  if (ozet) ozet.focus();
  document.querySelectorAll('.diger-metni').forEach((metin) => {
    metin.addEventListener('input', () => {
      if (!metin.value.trim()) return;
      const ad = metin.name.replace(/__diger$/, '');
      const secenek = document.querySelector(`[name="${CSS.escape(ad)}"][value="__diger__"]`);
      if (secenek && secenek.tagName === 'INPUT') secenek.checked = true;
      const liste = document.querySelector(`select[name="${CSS.escape(ad)}"]`);
      if (liste) liste.value = '__diger__';
    });
  });
})();
