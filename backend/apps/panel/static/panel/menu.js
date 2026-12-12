// Telefonda (900px ve altı) panel menüsü üstteki düğmeyle açılır ve kapanır; açılırken yukarıdan kayar.
// JavaScript kapalıyken düğme gizli kalır ve menü eskisi gibi açık durur.
(function () {
  const menu = document.querySelector('.menu');
  const dugme = document.querySelector('[data-menu-dugme]');
  const icerik = document.getElementById('menu-icerik');
  if (!menu || !dugme || !icerik) return;
  const azHareket = window.matchMedia('(prefers-reduced-motion: reduce)');

  menu.classList.add('acilir');
  dugme.hidden = false;

  function ayarla(acik) {
    dugme.setAttribute('aria-expanded', String(acik));
    dugme.setAttribute('aria-label', acik ? 'Menüyü kapat' : 'Menüyü aç');
    if (acik) {
      icerik.classList.remove('kapaniyor');
      menu.classList.add('acik');
      return;
    }
    if (!menu.classList.contains('acik')) return;
    if (azHareket.matches) {
      menu.classList.remove('acik');
      return;
    }
    icerik.classList.add('kapaniyor');
    icerik.addEventListener(
      'animationend',
      function () {
        if (icerik.classList.contains('kapaniyor')) {
          icerik.classList.remove('kapaniyor');
          menu.classList.remove('acik');
        }
      },
      { once: true },
    );
  }

  dugme.addEventListener('click', function () {
    ayarla(dugme.getAttribute('aria-expanded') !== 'true');
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && dugme.getAttribute('aria-expanded') === 'true') {
      ayarla(false);
      dugme.focus();
    }
  });
})();
