// Telefonda (700px ve altı) tablolar kartlara döner (panel.css, table.kartli). Her hücreye sütun başlığı
// data-etiket olarak yazılır; kartın başlığı "Başlık", "Ad", "Form" veya "Kişi" sütunu, yoksa ilk sütundur
// (tabloda data-kart-baslik="yok" ise başlık seçilmez).
// JavaScript kapalıyken tablo yana kaydırılarak okunur.
(function () {
  const BASLIK_SUTUNLARI = ['Başlık', 'Ad', 'Form', 'Kişi'];
  document.querySelectorAll('.tablo-kutu > table').forEach(function (tablo) {
    const basliklar = Array.from(tablo.querySelectorAll('thead th')).map(function (th) {
      return th.textContent.trim();
    });
    if (!basliklar.length) return;
    // data-kart-baslik="yok": tablo kendi kart başlığını kurar (ör. yanıt tablosu), bütün sütunlar etiketli.
    let baslikSutunu = -1;
    if (tablo.dataset.kartBaslik !== 'yok') {
      baslikSutunu = basliklar.findIndex(function (b) {
        return BASLIK_SUTUNLARI.includes(b);
      });
      if (baslikSutunu < 0) baslikSutunu = 0;
    }
    tablo.querySelectorAll('tbody tr').forEach(function (satir) {
      let sutun = 0;
      Array.from(satir.children).forEach(function (hucre) {
        const genislik = hucre.colSpan || 1;
        if (genislik === 1) {
          if (sutun === baslikSutunu) hucre.classList.add('kart-baslik');
          else if (basliklar[sutun]) hucre.dataset.etiket = basliklar[sutun];
        }
        sutun += genislik;
      });
    });
    tablo.classList.add('kartli');
  });
})();
