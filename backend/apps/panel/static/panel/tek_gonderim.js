/*
 * Giriş, davet ve iki adımlı doğrulama formları yalnızca bir kez gönderilir. Şifre kaydı sunucuda
 * bilerek yavaştır; o sırada düğmeye yeniden basılırsa (veya hem Enter hem düğme) ikinci gönderim
 * kullanılmış daveti ya da kodu yeniden dener ve "geçersiz" yanıtı ilk yanıtın yerine geçer.
 * JS kapalıysa form her zamanki gibi çalışır.
 */
(() => {
  const formlar = document.querySelectorAll('form[method="post"]');
  formlar.forEach((form) => {
    form.addEventListener('submit', (olay) => {
      if (form.dataset.gonderildi) {
        olay.preventDefault();
        return;
      }
      form.dataset.gonderildi = '1';
      form.querySelectorAll('button[type="submit"]').forEach((dugme) => {
        dugme.setAttribute('aria-disabled', 'true');
        dugme.dataset.ilkMetin = dugme.textContent;
        dugme.textContent = 'Gönderiliyor…';
      });
    });
  });
  // Tarayıcının geri tuşuyla sayfaya dönülürse form yeniden gönderilebilir olsun.
  window.addEventListener('pageshow', (olay) => {
    if (!olay.persisted) return;
    formlar.forEach((form) => {
      delete form.dataset.gonderildi;
      form.querySelectorAll('button[aria-disabled]').forEach((dugme) => {
        dugme.removeAttribute('aria-disabled');
        if (dugme.dataset.ilkMetin) dugme.textContent = dugme.dataset.ilkMetin;
      });
    });
  });
})();
