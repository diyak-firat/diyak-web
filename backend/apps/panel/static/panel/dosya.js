/*
 * Dosya seçme kutuları: <input type="file" data-dosya-secici data-dugme="Görsel seç" data-yuklu="…">
 * Tarayıcının kendi kutusu, dosya zaten yüklüyken bile "Dosya seçilmedi" yazdığı için yanıltıcıdır.
 * Kutu görsel olarak gizlenir (klavyeyle ve ekran okuyucuyla erişilebilir kalır); yerine bir düğme ve
 * durum yazısı gelir: seçilen dosyanın adı, yoksa yüklü dosya varsa data-yuklu, yoksa "Dosya seçilmedi".
 * JavaScript kapalıyken tarayıcının kutusu olduğu gibi görünür.
 * Sonradan eklenen kutular da (ör. form oluşturucunun soru kartları) dönüştürülür.
 */
(() => {
  function gelistir(girdi) {
    if (!girdi.id || girdi.dataset.dosyaHazir) return;
    girdi.dataset.dosyaHazir = '1';
    const dugme = document.createElement('label');
    dugme.className = 'dugme dugme-ikincil dosya-dugmesi';
    dugme.htmlFor = girdi.id;
    dugme.textContent = girdi.dataset.dugme || 'Dosya seç';
    const durum = document.createElement('span');
    durum.className = 'dosya-durumu';
    durum.setAttribute('aria-live', 'polite');
    const varsayilan = girdi.dataset.yuklu || 'Dosya seçilmedi';
    const guncelle = () => {
      const dosya = girdi.files && girdi.files[0];
      durum.textContent = dosya ? `Seçildi: ${dosya.name}` : varsayilan;
      durum.classList.toggle('dosya-secildi', Boolean(dosya));
    };
    const kutu = document.createElement('div');
    kutu.className = 'dosya-secici';
    girdi.before(kutu);
    kutu.append(girdi, dugme, durum);
    girdi.classList.add('dosya-girdisi');
    girdi.addEventListener('change', guncelle);
    guncelle();
  }

  const SECICI = 'input[type=file][data-dosya-secici]';
  document.querySelectorAll(SECICI).forEach(gelistir);
  new MutationObserver((kayitlar) => {
    for (const kayit of kayitlar) {
      for (const dugum of kayit.addedNodes) {
        if (!(dugum instanceof Element)) continue;
        if (dugum.matches(SECICI)) gelistir(dugum);
        dugum.querySelectorAll(SECICI).forEach(gelistir);
      }
    }
  }).observe(document.body, { childList: true, subtree: true });
})();
