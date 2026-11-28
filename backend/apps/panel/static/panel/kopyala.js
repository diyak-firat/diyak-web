/*
 * Yalnızca simgeli kopyalama düğmesi: [data-kopyala="<hedef id>"]. Kopyalanınca simge kısa süre
 * onay işaretine döner; ekran okuyucuya "Kopyalandı" duyurulur.
 */
(() => {
  document.querySelectorAll('[data-kopyala]').forEach((dugme) => {
    const durum = dugme.nextElementSibling?.matches('[data-kopyala-durum]') ? dugme.nextElementSibling : null;
    dugme.addEventListener('click', async () => {
      const hedef = document.getElementById(dugme.dataset.kopyala);
      if (!hedef) return;
      const metin = hedef.value ?? hedef.textContent;
      let tamam = false;
      try {
        await navigator.clipboard.writeText(metin.trim());
        tamam = true;
      } catch {
        // Pano izni yoksa (eski tarayıcı, http) seçip eski yolla kopyalamayı dene.
        if (hedef.select) {
          hedef.select();
          tamam = document.execCommand('copy');
        }
      }
      if (!tamam) return;
      // SVG öğelerinde .hidden özelliği yok; nitelik doğrudan değiştirilir.
      dugme.querySelector('.simge-kopyala').toggleAttribute('hidden', true);
      dugme.querySelector('.simge-tamam').toggleAttribute('hidden', false);
      if (durum) durum.textContent = 'Kopyalandı';
      setTimeout(() => {
        dugme.querySelector('.simge-kopyala').toggleAttribute('hidden', false);
        dugme.querySelector('.simge-tamam').toggleAttribute('hidden', true);
        if (durum) durum.textContent = '';
      }, 2000);
    });
  });
})();
