/*
 * Yanıt tablosu (E-Tablolar'daki formül çubuğu gibi): başlıklar ve hücreler tek satıra kısaltılır;
 * başlığa tıklanınca sorunun tamamı, hücreye tıklanınca (veya Enter) soru ve cevap tablonun üstündeki
 * inceleme alanında görünür. Esc kapatır. JavaScript kapalıyken metinler tabloda tam görünür.
 *
 * Telefonda (700px ve altı) her yanıt bir karttır (tablo.js, panel.css): başta "Ad Soyad", altında no ve
 * gönderim, durum/katılım seçimleri; cevaplar "Cevapları göster" ile açılır ve tam metinle alt alta
 * görünür. Telefonda inceleme alanı kullanılmaz.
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
  const dar = window.matchMedia('(max-width: 700px)');

  tablo.classList.add('kisalt');

  function isaretle(oge) {
    if (secili) secili.classList.remove('secili-hucre');
    secili = oge;
    if (oge) oge.classList.add('secili-hucre');
  }

  function goster(sutun, hucre) {
    if (dar.matches) return;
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

  // ---------- Telefon kartı ----------
  // Eklenen hücreler satırın sonuna gelir (sütun sırası ve tablo.js etiketleri bozulmaz); masaüstünde gizlidir.
  const sutunAdi = (ad) => basliklar.findIndex((b) => b.textContent.trim().toLocaleLowerCase('tr') === ad);
  const adSutunu = sutunAdi('ad');
  const soyadSutunu = sutunAdi('soyad');
  tablo.querySelectorAll('tbody tr').forEach((satir) => {
    const cevaplar = [...satir.querySelectorAll('.yanit-hucresi')];
    if (!cevaplar.length) return;
    const metin = (i) => {
      const t = i >= 0 && cevaplar[i] ? cevaplar[i].textContent.trim() : '';
      return t === '—' ? '' : t;
    };
    const ad = [metin(adSutunu), metin(soyadSutunu)].filter(Boolean).join(' ') || metin(0) || 'Yanıt';
    const bas = document.createElement('td');
    bas.className = 'yanit-kart-basi';
    bas.textContent = ad;

    const dugme = document.createElement('button');
    dugme.type = 'button';
    dugme.className = 'dugme-ikincil';
    dugme.setAttribute('aria-expanded', 'false');
    const yaz = (acik) => {
      dugme.textContent = acik ? 'Cevapları gizle' : `Cevapları göster (${cevaplar.length})`;
      dugme.setAttribute('aria-expanded', String(acik));
    };
    yaz(false);
    dugme.addEventListener('click', () => yaz(satir.classList.toggle('cevaplar-acik')));
    const ackapa = document.createElement('td');
    ackapa.className = 'yanit-ac-kapa';
    ackapa.append(dugme);
    satir.append(bas, ackapa);
  });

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
