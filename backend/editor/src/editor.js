/*
 * Panel duyuru editörü (K-26). Araç çubuğu PANEL.md §9'daki izin listesiyle sınırlıdır:
 * kalın, italik, başlık (h2/h3), madde ve numaralı liste, alıntı, bağlantı, görsel.
 * Görsel yalnızca panelden yüklenir (sunucu yeniden kodlar, EXIF siler) ve alt metin ister; yapıştırılan
 * veya sürüklenen dış görseller editöre alınmaz (yalnızca kendi görsel klasörümüzün adresi kabul edilir).
 * Sunucu, gelen HTML'i her kayıtta nh3 ile yeniden temizler; buradaki kısıtlar yalnızca kolaylıktır.
 *
 * JavaScript kapalıysa sayfadaki <textarea name="govde"> olduğu gibi kullanılır.
 * Derlemek için: cd backend/editor && npm ci && npm run build
 */
import { Editor, Node } from '@tiptap/core';
import StarterKit from '@tiptap/starter-kit';

const IZINLI_ADRES = /^(https:\/\/|mailto:)/i;

/** Metin içi görsel: <img src alt>. ``onek`` dışındaki adresler ayrıştırılmaz (temizle.py ile aynı kural). */
function gorselDugumu(onek) {
  return Node.create({
    name: 'gorsel',
    group: 'block',
    atom: true,
    draggable: true,
    selectable: true,
    addAttributes() {
      return { src: { default: null }, alt: { default: '' } };
    },
    parseHTML() {
      return [{ tag: 'img[src]', getAttrs: (el) => (onek && el.getAttribute('src').startsWith(onek) ? null : false) }];
    },
    renderHTML({ HTMLAttributes }) {
      return ['img', HTMLAttributes];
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
  { ad: 'Bağlantı', baglanti: true, aktif: (e) => e.isActive('link') },
  { ad: 'Görsel', gorsel: true, aktif: (e) => e.isActive('gorsel') },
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

  const gorselAdresi = kutu.dataset.gorselAdresi;
  const gorselOneki = kutu.dataset.gorselOneki;
  const gorselFormu = oge('div', { class: 'editor-baglanti editor-gorsel', hidden: '' });
  const dosyaGirdisi = oge('input', { type: 'file', accept: 'image/jpeg,image/png,image/webp', 'aria-label': 'Görsel dosyası' });
  const altGirdisi = oge('input', {
    type: 'text',
    maxlength: '200',
    'aria-label': 'Görselin açıklaması (alt metin)',
    placeholder: 'Görselin açıklaması, ör. “Atölyeden bir kare”',
  });
  const gorselEkle = oge('button', { type: 'button' }, 'Görseli ekle');
  const gorselKaldir = oge('button', { type: 'button', class: 'dugme-ikincil' }, 'Görseli kaldır');
  const gorselVazgec = oge('button', { type: 'button', class: 'metin-dugme' }, 'Vazgeç');
  const gorselHata = oge('p', { class: 'form-hata', role: 'alert', hidden: '' });
  gorselFormu.append(dosyaGirdisi, altGirdisi, gorselEkle, gorselKaldir, gorselVazgec, gorselHata);

  const yuzey = oge('div', { class: 'editor-yuzey' });
  alan.hidden = true;
  alan.after(cubuk, baglantiFormu, gorselFormu, yuzey);

  const editor = new Editor({
    element: yuzey,
    content: alan.value,
    extensions: [
      StarterKit.configure({
        heading: { levels: [2, 3] },
        code: false,
        codeBlock: false,
        horizontalRule: false,
        strike: false,
        underline: false,
        link: {
          openOnClick: false,
          autolink: true,
          protocols: ['https', 'mailto'],
          defaultProtocol: 'https',
          isAllowedUri: (adres) => IZINLI_ADRES.test(adres),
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
  for (const tanim of DUGMELER) {
    if (tanim.ayrac) {
      cubuk.append(oge('span', { class: 'editor-ayrac', 'aria-hidden': 'true' }));
      continue;
    }
    const d = oge('button', { type: 'button', 'aria-pressed': 'false' }, tanim.ad);
    if (tanim.ipucu) d.title = tanim.ipucu;
    if (!tanim.aktif) d.removeAttribute('aria-pressed');
    if (tanim.gorsel && !gorselAdresi) continue;
    d.addEventListener('click', () => (tanim.baglanti ? baglantiAc() : tanim.gorsel ? gorselAc() : tanim.komut(editor)));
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
    if (!IZINLI_ADRES.test(adres)) {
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

  // --- Görsel -------------------------------------------------------------------------
  function gorselHatasi(metin) {
    gorselHata.textContent = metin;
    gorselHata.hidden = false;
  }
  function gorselAc() {
    const secili = editor.isActive('gorsel');
    baglantiFormu.hidden = true;
    dosyaGirdisi.value = '';
    dosyaGirdisi.hidden = secili;
    altGirdisi.value = secili ? editor.getAttributes('gorsel').alt || '' : '';
    gorselEkle.textContent = secili ? 'Açıklamayı güncelle' : 'Görseli ekle';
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
    if (!alt) {
      gorselHatasi('Görselin ne gösterdiğini bir cümleyle yazın (ekran okuyucu kullananlar için).');
      altGirdisi.focus();
      return;
    }
    if (editor.isActive('gorsel')) {
      editor.chain().focus().updateAttributes('gorsel', { alt }).run();
      gorselKapat();
      return;
    }
    const dosya = dosyaGirdisi.files[0];
    if (!dosya) {
      gorselHatasi('Bir görsel dosyası seçin.');
      dosyaGirdisi.focus();
      return;
    }
    const veri = new FormData();
    veri.append('dosya', dosya);
    const csrf = alan.form?.querySelector('[name=csrfmiddlewaretoken]');
    gorselEkle.disabled = true;
    gorselEkle.textContent = 'Yükleniyor…';
    try {
      const yanit = await fetch(gorselAdresi, {
        method: 'POST',
        body: veri,
        headers: { 'X-CSRFToken': csrf ? csrf.value : '' },
        credentials: 'same-origin',
      });
      const sonuc = await yanit.json().catch(() => ({}));
      if (!yanit.ok || !sonuc.adres) {
        gorselHatasi(sonuc.hata || 'Görsel yüklenemedi; yeniden deneyin.');
        return;
      }
      editor.chain().focus().insertContent({ type: 'gorsel', attrs: { src: sonuc.adres, alt } }).run();
      gorselKapat();
    } catch {
      gorselHatasi('Görsel yüklenemedi; bağlantınızı kontrol edip yeniden deneyin.');
    } finally {
      gorselEkle.disabled = false;
      gorselEkle.textContent = 'Görseli ekle';
    }
  }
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
