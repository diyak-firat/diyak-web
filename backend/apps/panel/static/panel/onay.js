/*
 * <form data-onay-iste="soru"> gönderilmeden önce onay penceresi açar (K-32). Odak "Vazgeç"te başlar.
 */
(() => {
  document.querySelectorAll('form[data-onay-iste]').forEach((form) => {
    form.addEventListener('submit', (olay) => {
      if (form.dataset.onaylandi) return;
      olay.preventDefault();
      const pencere = document.createElement('dialog');
      pencere.className = 'pencere';
      const metin = document.createElement('p');
      metin.textContent = form.dataset.onayIste;
      const dugmeler = document.createElement('div');
      dugmeler.className = 'dugmeler';
      const evet = Object.assign(document.createElement('button'), { type: 'button', textContent: 'Evet' });
      const vazgec = Object.assign(document.createElement('button'), {
        type: 'button', className: 'dugme-ikincil', textContent: 'Vazgeç',
      });
      dugmeler.append(evet, vazgec);
      pencere.append(metin, dugmeler);
      document.body.append(pencere);
      pencere.addEventListener('close', () => pencere.remove());
      vazgec.addEventListener('click', () => pencere.close());
      evet.addEventListener('click', () => {
        form.dataset.onaylandi = '1';
        pencere.close();
        form.requestSubmit();
      });
      pencere.showModal();
      vazgec.focus();
    });
  });
})();
