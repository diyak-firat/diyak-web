/*
 * Duyuru düzenleme ekranı: canlı önizleme ve etkinlik alanlarının gösterimi.
 * JavaScript kapalıyken form olduğu gibi çalışır; önizleme son kaydedilen hali gösterir.
 */
(() => {
  const form = document.querySelector('[data-duyuru-formu]');
  const onizleme = document.querySelector('.onizleme');
  if (!form || !onizleme) return;

  const alan = (ad) => form.elements.namedItem(ad);
  const hedef = (ad) => onizleme.querySelector(`[data-onizleme-${ad}]`);
  const etkinlikAlanlari = form.querySelector('[data-etkinlik-alanlari]');
  // Sitedeki etkinlikZamani() ile aynı biçim: "14 Kasım 2026, 15:00" (frontend/src/lib/tarih.ts)
  const gunBicimi = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' });
  const saatBicimi = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit' });
  const zamanBicimi = { format: (d) => `${gunBicimi.format(d)}, ${saatBicimi.format(d)}` };

  function metin(ad, yerTutucu) {
    hedef(ad).textContent = alan(ad).value.trim() || yerTutucu;
  }

  function guncelle() {
    metin('baslik', '[Başlık]');
    metin('ozet', '[Özet]');
    const etiket = alan('etiket');
    const etkinlik = etiket.value === 'etkinlik';
    const etiketOge = hedef('etiket');
    etiketOge.textContent = etiket.options[etiket.selectedIndex].text;
    etiketOge.classList.toggle('etkinlik', etkinlik);
    etkinlikAlanlari.hidden = !etkinlik;
    hedef('etkinlik').hidden = !etkinlik;
    // Çevrim içi etkinliğin haritası olmaz: alan gizlenir (sunucu da boşaltır).
    const cevrimIci = alan('etkinlik_bicimi').value === 'cevrim_ici';
    form.querySelector('[data-harita-alani]').hidden = cevrimIci;
    const zaman = alan('etkinlik_baslangic').value;
    const bitis = alan('etkinlik_bitis').value;
    let zamanMetni = zaman ? zamanBicimi.format(new Date(zaman)) : '[Tarih ve saat]';
    if (zaman && bitis) {
      const ayniGun = zaman.slice(0, 10) === bitis.slice(0, 10);
      zamanMetni += ` – ${(ayniGun ? saatBicimi : zamanBicimi).format(new Date(bitis))}`;
    }
    hedef('zaman').textContent = zamanMetni;
    // Sitedeki gibi: harita bağlantısı varsa yer adı haritayı yeni sekmede açar.
    const yer = alan('etkinlik_yer').value.trim() || '[Yer]';
    const harita = alan('etkinlik_harita').value.trim();
    const yerOge = hedef('yer');
    yerOge.replaceChildren();
    if (!cevrimIci && harita.startsWith('https://')) {
      const a = document.createElement('a');
      Object.assign(a, { href: harita, target: '_blank', rel: 'noopener noreferrer', textContent: yer });
      yerOge.append(a);
    } else {
      yerOge.textContent = yer;
    }
  }

  form.addEventListener('input', guncelle);
  form.addEventListener('change', guncelle);
  // Gövde editörden gelir (editor.js). Editörün ürettiği HTML yalnızca izin listesindeki öğeleri
  // içerir; sunucu kaydederken ayrıca temizler.
  form.addEventListener('editor-degisti', (olay) => {
    hedef('govde').innerHTML = olay.detail.html;
  });
  guncelle();

  // Kapak görseli: seçilen dosya önizlemede hemen görünür (yalnızca bu tarayıcıda; yükleme kaydedince olur).
  const kapakGirdisi = alan('kapak');
  const kapakKutusu = hedef('kapak');
  const kapakGorseli = onizleme.querySelector('[data-onizleme-kapak-gorsel]');
  if (kapakGirdisi && kapakKutusu) {
    const kayitli = kapakGorseli.getAttribute('src');
    let geciciAdres = null;
    const kapakGuncelle = () => {
      if (geciciAdres) URL.revokeObjectURL(geciciAdres);
      geciciAdres = null;
      const dosya = kapakGirdisi.files[0];
      const kaldir = alan('kapak_kaldir');
      const adres = dosya ? URL.createObjectURL(dosya) : '';
      if (adres.startsWith('blob:')) {
        // Yalnızca bu tarayıcının ürettiği geçici dosya adresi kullanılır; başka şema atanmaz.
        geciciAdres = adres;
        kapakGorseli.src = adres;
      } else if (kayitli && !(kaldir && kaldir.checked)) {
        kapakGorseli.src = kayitli;
      } else {
        kapakGorseli.removeAttribute('src');
      }
      kapakGorseli.alt = alan('kapak_alt').value.trim();
      kapakKutusu.hidden = !kapakGorseli.getAttribute('src');
    };
    form.addEventListener('change', kapakGuncelle);
    alan('kapak_alt').addEventListener('input', kapakGuncelle);
  }
})();
