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
  // Seçilen dosya bir adrese çevrilmeden doğrudan tuvale çizilir; DOM'a dosyadan gelen adres yazılmaz.
  const kapakGirdisi = alan('kapak');
  const kapakKutusu = hedef('kapak');
  const kapakGorseli = onizleme.querySelector('[data-onizleme-kapak-gorsel]');
  if (kapakGirdisi && kapakKutusu && window.createImageBitmap) {
    const tuval = document.createElement('canvas');
    tuval.hidden = true;
    kapakGorseli.after(tuval);
    const kayitliVar = kapakGorseli.hasAttribute('src') && kapakGorseli.getAttribute('src') !== '';
    const kapakGuncelle = async () => {
      const dosya = kapakGirdisi.files[0];
      const kaldir = alan('kapak_kaldir');
      const aciklama = alan('kapak_alt').value.trim();
      const yazi = onizleme.querySelector('[data-onizleme-kapak-yazi]');
      yazi.textContent = aciklama;
      yazi.hidden = !aciklama;
      tuval.setAttribute('aria-hidden', 'true');
      let cizildi = false;
      if (dosya) {
        try {
          const bitmap = await createImageBitmap(dosya);
          tuval.width = bitmap.width;
          tuval.height = bitmap.height;
          tuval.getContext('2d').drawImage(bitmap, 0, 0);
          bitmap.close();
          cizildi = true;
        } catch {
          cizildi = false; // görsel okunamadı; sunucu kaydederken ayrıca hata verir
        }
      }
      const kayitliGoster = !cizildi && kayitliVar && !(kaldir && kaldir.checked);
      tuval.hidden = !cizildi;
      kapakGorseli.hidden = !kayitliGoster;
      kapakKutusu.hidden = !cizildi && !kayitliGoster;
    };
    form.addEventListener('change', kapakGuncelle);
    alan('kapak_alt').addEventListener('input', kapakGuncelle);
  }
})();
