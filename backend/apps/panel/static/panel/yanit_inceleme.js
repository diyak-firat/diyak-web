/*
 * Yanıt tablosu (E-Tablolar'daki formül çubuğu gibi): başlıklar ve hücreler tek satıra kısaltılır;
 * başlığa tıklanınca sorunun tamamı, hücreye tıklanınca (veya Enter) soru ve cevap tablonun üstündeki
 * inceleme alanında görünür. Esc kapatır. JavaScript kapalıyken metinler tabloda tam görünür.
 */
(() => {
  const tablo = document.querySelector('[data-yanit-tablosu]');
  const alan = document.querySelector('[data-inceleme]');
  if (!tablo || !alan) return;
  const soruKutusu = alan.querySelector('[data-inceleme-soru]');
  const cevapKutusu = alan.querySelector('[data-inceleme-cevap]');
  const satirEtiketi = alan.querySelector('[data-inceleme-satir]');
  const cevapMetni = alan.querySelector('[data-inceleme-metin]');
  const basliklar = [...tablo.querySelectorAll('[data-incele-soru]')];
  let secili = null;

  tablo.classList.add('kisalt');

  function isaretle(oge) {
    if (secili) secili.classList.remove('secili-hucre');
    secili = oge;
    if (oge) oge.classList.add('secili-hucre');
  }

  function goster(sutun, hucre) {
    soruKutusu.textContent = basliklar[sutun].textContent.trim();
    if (hucre) {
      const metin = hucre.textContent.trim();
      const bos = metin === '—';
      satirEtiketi.textContent = hucre.dataset.satir || '';
      cevapMetni.textContent = bos ? 'Boş bırakılmış' : metin;
      cevapMetni.classList.toggle('bos', bos);
      cevapKutusu.hidden = false;
    } else {
      cevapKutusu.hidden = true;
    }
    alan.hidden = false;
    isaretle(hucre || basliklar[sutun].closest('th'));
  }

  function kapat() {
    alan.hidden = true;
    isaretle(null);
  }

  basliklar.forEach((dugme, i) => dugme.addEventListener('click', () => goster(i, null)));
  tablo.querySelectorAll('.yanit-hucresi').forEach((hucre) => {
    hucre.tabIndex = 0;
    const ac = () => goster(Number(hucre.dataset.sutun), hucre);
    hucre.addEventListener('click', ac);
    hucre.addEventListener('keydown', (olay) => {
      if (olay.key === 'Enter' || olay.key === ' ') {
        olay.preventDefault();
        ac();
      }
    });
  });
  alan.querySelector('[data-inceleme-kapat]').addEventListener('click', kapat);
  document.addEventListener('keydown', (olay) => {
    if (olay.key === 'Escape' && !alan.hidden && !document.querySelector('dialog[open]')) kapat();
  });
})();
