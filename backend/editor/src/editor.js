/*
 * Panel duyuru editörü (K-26). Araç çubuğu PANEL.md §9'daki izin listesiyle sınırlıdır:
 * kalın, italik, başlık (h2/h3), madde ve numaralı liste, alıntı, bağlantı, görsel, PDF.
 * Görsel yalnızca panelden yüklenir (sunucu yeniden kodlar, EXIF siler); alt yazı isteğe bağlıdır. Yapıştırılan
 * veya sürüklenen dış görseller editöre alınmaz (yalnızca kendi görsel klasörümüzün adresi kabul edilir).
 * PDF de panelden yüklenir ve metne, görünen adıyla bir bağlantı olarak girer (yalnızca kendi PDF klasörümüz).
 * Sunucu, gelen HTML'i her kayıtta nh3 ile yeniden temizler; buradaki kısıtlar yalnızca kolaylıktır.
 *
 * Blog yazılarında (kutuda data-kod, K-40) ayrıca satır içi kod ve kod bloğu vardır. Kod bloğunun dili
 * araç çubuğundaki listeden seçilir; liste sayfadaki <script id="kod-dilleri"> içindedir (temizle.py, KOD_DILLERI).
 * Çıktı: <pre><code class="language-python">…</code></pre>. Kod bloğunda Tab girinti yapar (4 boşluk).
 *
 * JavaScript kapalıysa sayfadaki <textarea name="govde"> olduğu gibi kullanılır.
 * Derlemek için: cd backend/editor && npm ci && npm run build
 */
import { Editor, Node } from '@tiptap/core';
import StarterKit from '@tiptap/starter-kit';
import { TextSelection } from '@tiptap/pm/state';

const IZINLI_ADRES = /^(https:\/\/|mailto:)/i;

/**
 * Metin içi görsel. Alt yazısı varsa <figure><img alt=""><figcaption>…</figcaption></figure>, yoksa <img alt="">.
 * Alt yazı ekranda görünür; ekran okuyucu iki kez okumasın diye alt boştur (temizle.py ile aynı yapı).
 * ``onek`` dışındaki adresler ayrıştırılmaz. Eski biçimde (<img alt="…">) kaydedilmiş görselin alt'ı alt yazı olur.
 */
function gorselDugumu(onek) {
  const izinli = (img) => Boolean(img && onek && (img.getAttribute('src') || '').startsWith(onek));
  return Node.create({
    name: 'gorsel',
    group: 'block',
    atom: true,
    draggable: true,
    selectable: true,
    addAttributes() {
      return { src: { default: null }, aciklama: { default: '' } };
    },
    parseHTML() {
      return [
        {
          tag: 'figure',
          getAttrs: (el) => {
            const img = el.querySelector('img');
            if (!izinli(img)) return false;
            const yazi = el.querySelector('figcaption');
            return { src: img.getAttribute('src'), aciklama: yazi ? yazi.textContent.trim() : '' };
          },
        },
        {
          tag: 'img[src]',
          getAttrs: (el) => (izinli(el) ? { src: el.getAttribute('src'), aciklama: (el.getAttribute('alt') || '').trim() } : false),
        },
      ];
    },
    renderHTML({ node }) {
      const { src, aciklama } = node.attrs;
      const img = ['img', { src, alt: '' }];
      return aciklama ? ['figure', img, ['figcaption', aciklama]] : img;
    },
  });
}

const DUGMELER = [
  { ad: 'Kalın', komut: (e) => e.chain().focus().toggleBold().run(), aktif: (e) => e.isActive('bold') },
  { ad: 'İtalik', komut: (e) => e.chain().focus().toggleItalic().run(), aktif: (e) => e.isActive('italic') },
  { ayrac: true },
  {
    ad: 'Başlık',
    komut: (e) => e.chain().focus().toggleHeading({ level: 2 }).run(),
    aktif: (e) => e.isActive('heading', { level: 2 }),
  },
  {
    ad: 'Alt başlık',
    komut: (e) => e.chain().focus().toggleHeading({ level: 3 }).run(),
    aktif: (e) => e.isActive('heading', { level: 3 }),
  },
  { ayrac: true },
  { ad: 'Madde listesi', komut: (e) => e.chain().focus().toggleBulletList().run(), aktif: (e) => e.isActive('bulletList') },
  { ad: 'Numaralı liste', komut: (e) => e.chain().focus().toggleOrderedList().run(), aktif: (e) => e.isActive('orderedList') },
  {
    ad: 'İçeri al',
    ipucu: 'Liste maddesini bir üsttekinin altına alır (Tab)',
    komut: (e) => e.chain().focus().sinkListItem('listItem').run(),
    etkin: (e) => e.can().sinkListItem('listItem'),
  },
  {
    ad: 'Dışarı al',
    ipucu: 'Alt maddeyi bir üst düzeye çıkarır (Shift+Tab)',
    komut: (e) => e.chain().focus().liftListItem('listItem').run(),
    etkin: (e) => e.isActive('listItem') && e.can().liftListItem('listItem'),
  },
  { ad: 'Alıntı', komut: (e) => e.chain().focus().toggleBlockquote().run(), aktif: (e) => e.isActive('blockquote') },
  { ayrac: true },
  {
    ad: 'Kod',
    ipucu: 'Satır içi kod, ör. bir fonksiyon adı',
    kod: true,
    komut: (e) => e.chain().focus().toggleCode().run(),
    aktif: (e) => e.isActive('code'),
  },
  {
    ad: 'Kod bloğu',
    ipucu: 'Birkaç satırlık kod; dili yandaki listeden seçilir',
    kod: true,
    komut: (e) => e.chain().focus().toggleCodeBlock().run(),
    aktif: (e) => e.isActive('codeBlock'),
  },
  { dil: true },
  { ayrac: true, kod: true },
  { ad: 'Bağlantı', baglanti: true, aktif: (e) => e.isActive('link') },
  { ad: 'Görsel', gorsel: true, aktif: (e) => e.isActive('gorsel') },
  { ad: 'PDF', belge: true },
  { ayrac: true },
  { ad: 'Geri al', komut: (e) => e.chain().focus().undo().run(), etkin: (e) => e.can().undo() },
  { ad: 'Yinele', komut: (e) => e.chain().focus().redo().run(), etkin: (e) => e.can().redo() },
];

function oge(etiket, nitelikler = {}, metin = '') {
  const el = document.createElement(etiket);
  for (const [k, v] of Object.entries(nitelikler)) el.setAttribute(k, v);
  if (metin) el.textContent = metin;
  return el;
}

function kur(kutu) {
  const alan = kutu.querySelector('textarea');
  const etiketId = kutu.dataset.etiket;
  if (!alan) return;

  const cubuk = oge('div', { class: 'editor-cubuk', role: 'toolbar', 'aria-label': 'Metin biçimi' });
  const baglantiFormu = oge('div', { class: 'editor-baglanti', hidden: '' });
  const metinGirdisi = oge('input', { type: 'text', 'aria-label': 'Görünecek metin', placeholder: 'Görünecek metin' });
  const adresGirdisi = oge('input', {
    type: 'url',
    placeholder: 'https://… veya mailto:…',
    'aria-label': 'Bağlantı adresi',
  });
  const baglantiEkle = oge('button', { type: 'button' }, 'Bağlantıyı ekle');
  const baglantiKaldir = oge('button', { type: 'button', class: 'dugme-ikincil' }, 'Bağlantıyı kaldır');
  const baglantiVazgec = oge('button', { type: 'button', class: 'metin-dugme' }, 'Vazgeç');
  const baglantiHata = oge('p', { class: 'form-hata', role: 'alert', hidden: '' });
  baglantiFormu.append(metinGirdisi, adresGirdisi, baglantiEkle, baglantiKaldir, baglantiVazgec, baglantiHata);

  const belgeAdresi = kutu.dataset.belgeAdresi;
  const belgeOneki = kutu.dataset.belgeOneki;
  const izinliAdres = (adres) => IZINLI_ADRES.test(adres) || Boolean(belgeOneki && adres.startsWith(belgeOneki));
  const belgeFormu = oge('div', { class: 'editor-baglanti editor-gorsel', hidden: '' });
  const belgeDosyasi = oge('input', { type: 'file', accept: 'application/pdf,.pdf', 'aria-label': 'PDF dosyası' });
  const belgeAdi = oge('input', {
    type: 'text',
    maxlength: '150',
    'aria-label': 'Görünecek ad',
    placeholder: 'Görünecek ad, ör. “Etkinlik programı (PDF)”',
  });
  const belgeEkle = oge('button', { type: 'button' }, 'PDF ekle');
  const belgeVazgec = oge('button', { type: 'button', class: 'metin-dugme' }, 'Vazgeç');
  const belgeHata = oge('p', { class: 'form-hata', role: 'alert', hidden: '' });
  belgeFormu.append(belgeDosyasi, belgeAdi, belgeEkle, belgeVazgec, belgeHata);

  const gorselAdresi = kutu.dataset.gorselAdresi;
  const gorselOneki = kutu.dataset.gorselOneki;
  const gorselFormu = oge('div', { class: 'editor-baglanti editor-gorsel', hidden: '' });
  const dosyaGirdisi = oge('input', { type: 'file', accept: 'image/jpeg,image/png,image/webp', 'aria-label': 'Görsel dosyası' });
  const altGirdisi = oge('input', {
    type: 'text',
    maxlength: '200',
    'aria-label': 'Alt yazı (isteğe bağlı, görselin altında görünür)',
    placeholder: 'Alt yazı (isteğe bağlı), ör. “Atölyeden bir kare”',
  });
  const gorselEkle = oge('button', { type: 'button' }, 'Görseli ekle');
  const gorselKaldir = oge('button', { type: 'button', class: 'dugme-ikincil' }, 'Görseli kaldır');
  const gorselVazgec = oge('button', { type: 'button', class: 'metin-dugme' }, 'Vazgeç');
  const gorselHata = oge('p', { class: 'form-hata', role: 'alert', hidden: '' });
  gorselFormu.append(dosyaGirdisi, altGirdisi, gorselEkle, gorselKaldir, gorselVazgec, gorselHata);

  // Kod (yalnızca blog): dil listesi sunucudan gelir; ilk dil (Python) varsayılandır.
  const kodVar = 'kod' in kutu.dataset;
  const dilVerisi = document.getElementById('kod-dilleri');
  const diller = kodVar && dilVerisi ? JSON.parse(dilVerisi.textContent) : {};
  const varsayilanDil = Object.keys(diller)[0] || null;

  const yuzey = oge('div', { class: 'editor-yuzey' });
  alan.hidden = true;
  alan.after(cubuk, baglantiFormu, gorselFormu, belgeFormu, yuzey);

  const editor = new Editor({
    element: yuzey,
    content: alan.value,
    extensions: [
      StarterKit.configure({
        heading: { levels: [2, 3] },
        code: kodVar ? {} : false,
        codeBlock: kodVar
          ? { defaultLanguage: varsayilanDil, enableTabIndentation: true, tabSize: 4, HTMLAttributes: { spellcheck: 'false' } }
          : false,
        horizontalRule: false,
        strike: false,
        underline: false,
        link: {
          openOnClick: false,
          autolink: true,
          protocols: ['https', 'mailto'],
          defaultProtocol: 'https',
          isAllowedUri: (adres) => izinliAdres(adres),
          HTMLAttributes: { rel: 'noopener noreferrer', target: null },
        },
      }),
      gorselDugumu(gorselOneki),
    ],
    editorProps: {
      attributes: {
        role: 'textbox',
        'aria-multiline': 'true',
        ...(etiketId ? { 'aria-labelledby': etiketId } : {}),
      },
    },
  });

  const dugmeler = [];
  let dilSecici = null;
  for (const tanim of DUGMELER) {
    if (tanim.kod && !kodVar) continue;
    if (tanim.dil) {
      if (!kodVar) continue;
      dilSecici = oge('select', { 'aria-label': 'Kod bloğunun dili', class: 'editor-dil' });
      for (const [deger, ad] of Object.entries(diller)) dilSecici.append(oge('option', { value: deger }, ad));
      dilSecici.addEventListener('change', () => {
        editor.chain().focus().updateAttributes('codeBlock', { language: dilSecici.value }).run();
      });
      cubuk.append(dilSecici);
      continue;
    }
    if (tanim.ayrac) {
      cubuk.append(oge('span', { class: 'editor-ayrac', 'aria-hidden': 'true' }));
      continue;
    }
    const d = oge('button', { type: 'button', 'aria-pressed': 'false' }, tanim.ad);
    if (tanim.ipucu) d.title = tanim.ipucu;
    if (!tanim.aktif) d.removeAttribute('aria-pressed');
    if ((tanim.gorsel && !gorselAdresi) || (tanim.belge && !belgeAdresi)) continue;
    d.addEventListener('click', () => {
      if (tanim.baglanti) baglantiAc();
      else if (tanim.gorsel) gorselAc();
      else if (tanim.belge) belgeAc();
      else tanim.komut(editor);
    });
    cubuk.append(d);
    dugmeler.push([d, tanim]);
  }

  function seciliMetin() {
    const { from, to } = editor.state.selection;
    return editor.state.doc.textBetween(from, to, ' ');
  }
  function baglantiAc() {
    // İmleç bir bağlantının içindeyse bağlantının tamamı seçilir; böylece düzenlenebilir veya kaldırılabilir.
    if (editor.isActive('link')) editor.chain().extendMarkRange('link').run();
    gorselFormu.hidden = true;
    belgeFormu.hidden = true;
    metinGirdisi.value = seciliMetin();
    adresGirdisi.value = editor.getAttributes('link').href || '';
    baglantiHata.hidden = true;
    baglantiKaldir.hidden = !editor.isActive('link');
    baglantiFormu.hidden = false;
    (metinGirdisi.value ? adresGirdisi : metinGirdisi).focus();
  }
  function baglantiKapat() {
    baglantiFormu.hidden = true;
    editor.commands.focus();
  }
  function baglantiUygula() {
    const adres = adresGirdisi.value.trim();
    if (!izinliAdres(adres)) {
      baglantiHata.textContent = 'Adres https:// veya mailto: ile başlamalı.';
      baglantiHata.hidden = false;
      adresGirdisi.focus();
      return;
    }
    const yazilan = metinGirdisi.value;
    if (yazilan.trim() && yazilan === seciliMetin()) {
      // Seçili metin aynen kalıyor: yalnızca bağlantı eklenir (biçimi korunur).
      editor.chain().focus().extendMarkRange('link').setLink({ href: adres }).run();
    } else {
      // Seçim yoksa veya metin değiştiyse, metin bağlantılı olarak yerine yazılır.
      // Seçimin başındaki ve sonundaki boşluklar bağlantının dışında korunur.
      const secili = seciliMetin();
      const bas = secili.match(/^\s*/)[0];
      const son = secili.trim() ? secili.match(/\s*$/)[0] : '';
      const metin = yazilan.trim() || adres.replace(/^mailto:/i, '');
      const parcalar = [{ type: 'text', text: metin, marks: [{ type: 'link', attrs: { href: adres } }] }];
      if (bas) parcalar.unshift({ type: 'text', text: bas });
      if (son) parcalar.push({ type: 'text', text: son });
      editor.chain().focus().insertContent(parcalar).unsetMark('link').run();
    }
    baglantiKapat();
  }
  baglantiEkle.addEventListener('click', baglantiUygula);
  const enterEscape = (olay) => {
    if (olay.key === 'Enter') {
      olay.preventDefault();
      baglantiUygula();
    } else if (olay.key === 'Escape') {
      baglantiKapat();
    }
  };
  metinGirdisi.addEventListener('keydown', enterEscape);
  adresGirdisi.addEventListener('keydown', enterEscape);
  baglantiKaldir.addEventListener('click', () => {
    editor.chain().focus().extendMarkRange('link').unsetLink().run();
    baglantiKapat();
  });
  baglantiVazgec.addEventListener('click', baglantiKapat);

  /** Seçili bir görsel varsa imleci onun ardına alır; böylece eklenen veya yazılan şey görselin yerine geçmez. */
  function gorselinArdinaGec() {
    if (!editor.isActive('gorsel')) return;
    const { tr } = editor.state;
    const sonrasi = tr.doc.resolve(editor.state.selection.to);
    editor.view.dispatch(tr.setSelection(TextSelection.near(sonrasi, 1)));
  }

  // --- Görsel -------------------------------------------------------------------------
  function gorselHatasi(metin) {
    gorselHata.textContent = metin;
    gorselHata.hidden = false;
  }
  function gorselAc() {
    const secili = editor.isActive('gorsel');
    baglantiFormu.hidden = true;
    belgeFormu.hidden = true;
    dosyaGirdisi.value = '';
    dosyaGirdisi.hidden = secili;
    altGirdisi.value = secili ? editor.getAttributes('gorsel').aciklama || '' : '';
    gorselEkle.textContent = secili ? 'Alt yazıyı güncelle' : 'Görseli ekle';
    gorselKaldir.hidden = !secili;
    gorselHata.hidden = true;
    gorselFormu.hidden = false;
    (secili ? altGirdisi : dosyaGirdisi).focus();
  }
  function gorselKapat() {
    gorselFormu.hidden = true;
    editor.commands.focus();
  }
  async function gorselUygula() {
    const alt = altGirdisi.value.trim();
    if (editor.isActive('gorsel')) {
      editor.chain().focus().updateAttributes('gorsel', { aciklama: alt }).run();
      gorselKapat();
      return;
    }
    const dosya = dosyaGirdisi.files[0];
    if (!dosya) {
      gorselHatasi('Bir görsel dosyası seçin.');
      dosyaGirdisi.focus();
      return;
    }
    gorselEkle.disabled = true;
    gorselEkle.textContent = 'Yükleniyor…';
    const sonuc = await yukle(gorselAdresi, dosya, 'Görsel');
    gorselEkle.disabled = false;
    gorselEkle.textContent = 'Görseli ekle';
    if (sonuc.hata) {
      gorselHatasi(sonuc.hata);
      return;
    }
    editor.chain().focus().insertContent({ type: 'gorsel', attrs: { src: sonuc.adres, aciklama: alt } }).run();
    gorselinArdinaGec();
    gorselKapat();
  }

  /** Dosyayı panele yükler; { adres } veya { hata } döner. */
  async function yukle(adres, dosya, tur) {
    const veri = new FormData();
    veri.append('dosya', dosya);
    const csrf = alan.form?.querySelector('[name=csrfmiddlewaretoken]');
    try {
      const yanit = await fetch(adres, {
        method: 'POST',
        body: veri,
        headers: { 'X-CSRFToken': csrf ? csrf.value : '' },
        credentials: 'same-origin',
      });
      const sonuc = await yanit.json().catch(() => ({}));
      if (!yanit.ok || !sonuc.adres) return { hata: sonuc.hata || `${tur} yüklenemedi; yeniden deneyin.` };
      return { adres: sonuc.adres };
    } catch {
      return { hata: `${tur} yüklenemedi; bağlantınızı kontrol edip yeniden deneyin.` };
    }
  }

  // --- PDF ----------------------------------------------------------------------------
  function belgeAc() {
    baglantiFormu.hidden = true;
    gorselFormu.hidden = true;
    belgeDosyasi.value = '';
    belgeAdi.value = seciliMetin().trim();
    belgeHata.hidden = true;
    belgeFormu.hidden = false;
    belgeDosyasi.focus();
  }
  function belgeKapat() {
    belgeFormu.hidden = true;
    editor.commands.focus();
  }
  belgeDosyasi.addEventListener('change', () => {
    // Ad boşsa dosya adından önerilir: "etkinlik-programi.pdf" → "etkinlik programi (PDF)"
    const dosya = belgeDosyasi.files[0];
    if (dosya && !belgeAdi.value.trim()) {
      belgeAdi.value = `${dosya.name.replace(/\.pdf$/i, '').replace(/[-_]+/g, ' ').trim()} (PDF)`;
    }
  });
  async function belgeUygula() {
    const dosya = belgeDosyasi.files[0];
    if (!dosya) {
      belgeHata.textContent = 'Bir PDF dosyası seçin.';
      belgeHata.hidden = false;
      belgeDosyasi.focus();
      return;
    }
    const ad = belgeAdi.value.trim() || 'PDF';
    gorselinArdinaGec();
    belgeEkle.disabled = true;
    belgeEkle.textContent = 'Yükleniyor…';
    const sonuc = await yukle(belgeAdresi, dosya, 'PDF');
    belgeEkle.disabled = false;
    belgeEkle.textContent = 'PDF ekle';
    if (sonuc.hata) {
      belgeHata.textContent = sonuc.hata;
      belgeHata.hidden = false;
      return;
    }
    editor
      .chain()
      .focus()
      .insertContent([{ type: 'text', text: ad, marks: [{ type: 'link', attrs: { href: sonuc.adres } }] }])
      .unsetMark('link')
      .run();
    belgeKapat();
  }
  belgeEkle.addEventListener('click', belgeUygula);
  belgeAdi.addEventListener('keydown', (olay) => {
    if (olay.key === 'Enter') {
      olay.preventDefault();
      belgeUygula();
    } else if (olay.key === 'Escape') {
      belgeKapat();
    }
  });
  belgeVazgec.addEventListener('click', belgeKapat);
  gorselEkle.addEventListener('click', gorselUygula);
  altGirdisi.addEventListener('keydown', (olay) => {
    if (olay.key === 'Enter') {
      olay.preventDefault();
      gorselUygula();
    } else if (olay.key === 'Escape') {
      gorselKapat();
    }
  });
  gorselKaldir.addEventListener('click', () => {
    editor.chain().focus().deleteSelection().run();
    gorselKapat();
  });
  gorselVazgec.addEventListener('click', gorselKapat);

  function guncelle() {
    for (const [d, tanim] of dugmeler) {
      if (tanim.aktif) d.setAttribute('aria-pressed', String(tanim.aktif(editor)));
      if (tanim.etkin) d.disabled = !tanim.etkin(editor);
    }
    if (dilSecici) {
      // Dil listesi yalnızca imleç bir kod bloğundayken çıkar ve o bloğun dilini gösterir.
      const blokta = editor.isActive('codeBlock');
      dilSecici.hidden = !blokta;
      if (blokta) dilSecici.value = editor.getAttributes('codeBlock').language || 'plaintext';
    }
  }
  function esitle() {
    alan.value = editor.isEmpty ? '' : editor.getHTML();
    kutu.dispatchEvent(new CustomEvent('editor-degisti', { bubbles: true, detail: { html: alan.value } }));
  }
  editor.on('selectionUpdate', guncelle);
  editor.on('transaction', guncelle);
  editor.on('update', esitle);
  alan.form?.addEventListener('submit', esitle);
  guncelle();
}

document.querySelectorAll('[data-editor]').forEach(kur);
