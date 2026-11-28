/*
 * Silme onay penceresi (K-32): "Sil" bağlantısı tek tıkla silmez, önce bu pencereyi açar.
 * JavaScript kapalıysa bağlantı ayrı onay sayfasına gider.
 */
(() => {
  const pencere = document.querySelector('[data-silme-penceresi]');
  if (!pencere || typeof pencere.showModal !== 'function') return;
  document.querySelectorAll('[data-silme-ac]').forEach((baglanti) => {
    baglanti.addEventListener('click', (olay) => {
      olay.preventDefault();
      pencere.showModal();
      pencere.querySelector('[data-silme-kapat]').focus();
    });
  });
  pencere.querySelector('[data-silme-kapat]').addEventListener('click', () => pencere.close());
})();
