/*
 * Sekmeler: [data-sekmeler] içindeki role="tab" düğmeleri, aria-controls ile bağlı panelleri gösterir.
 * Açılışta adres çubuğundaki #bölüm, yoksa hata içeren ilk panel, yoksa ilk sekme seçilir.
 * data-form-disi taşıyan sekme seçilince ana form (sorular ve önizleme) gizlenir.
 */
(() => {
  const cubuk = document.querySelector('[data-sekmeler]');
  if (!cubuk) return;
  const sekmeler = [...cubuk.querySelectorAll('[role="tab"]')];
  const panel = (s) => document.getElementById(s.getAttribute('aria-controls'));
  const anaForm = document.querySelector('[data-form-olusturucu]');

  function sec(secilen, odak = false) {
    for (const s of sekmeler) {
      const aktif = s === secilen;
      s.setAttribute('aria-selected', String(aktif));
      s.tabIndex = aktif ? 0 : -1;
      panel(s).hidden = !aktif;
    }
    if (anaForm) anaForm.classList.toggle('sekme-gizli', secilen.hasAttribute('data-form-disi'));
    if (odak) secilen.focus();
  }

  sekmeler.forEach((s, i) => {
    s.addEventListener('click', () => sec(s));
    s.addEventListener('keydown', (olay) => {
      const yon = { ArrowRight: 1, ArrowLeft: -1 }[olay.key];
      if (!yon) return;
      olay.preventDefault();
      sec(sekmeler[(i + yon + sekmeler.length) % sekmeler.length], true);
    });
  });

  // Adım düğmeleri ("Devam", "Önceki"): ilgili sekmeyi açar ve sayfayı adımların başına kaydırır.
  document.querySelectorAll('[data-adim-git]').forEach((dugme) => {
    dugme.addEventListener('click', () => {
      const sekme = document.getElementById(dugme.dataset.adimGit);
      if (!sekme) return;
      sec(sekme, true);
      cubuk.scrollIntoView({ block: 'start' });
    });
  });
  document.querySelectorAll('[data-adim-gecisi]').forEach((oge) => {
    oge.hidden = false;
  });

  const hedef = location.hash && document.querySelector(location.hash);
  const hata = document.querySelector('[data-sekme] .form-hata');
  const ilk =
    sekmeler.find((s) => hedef && panel(s).contains(hedef)) ||
    sekmeler.find((s) => hata && panel(s).contains(hata)) ||
    sekmeler[0];
  cubuk.hidden = false;
  sec(ilk);
})();
