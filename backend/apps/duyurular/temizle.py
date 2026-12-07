"""Duyuru gövdesinin HTML temizliği (PANEL.md §9). Gövde kaydedilmeden önce her zaman buradan geçer.

İzin listesi: p, br, h2, h3, strong, em, a[href], ul, ol, li, blockquote, img[src, alt], figure,
figcaption. Görsel, alt yazısı varsa ``<figure><img alt=""><figcaption>…</figcaption></figure>`` olarak
saklanır (alt yazı ekranda görünür; ekran okuyucu iki kez okumasın diye ``alt`` boştur). Bağlantılar
``https:``, ``mailto:`` veya panelden yüklenmiş duyuru PDF'inin adresi
(``/medya/duyurular/belgeler/<32 hex>.pdf``) olabilir ve ``rel="noopener noreferrer"`` alır.

Görseller (``img``) yalnızca panelden yüklenmiş, sunucuda yeniden kodlanmış duyuru görselinin
adresini gösterebilir (``/medya/duyurular/gorseller/<32 hex>.jpg``). Dış adresli, ``data:`` veya
başka bir yoldaki görsel ``src``'siz kalır ve tamamen atılır; böylece metin dışarıdan görsel çekmez
(izleme pikseli, karışık içerik) ve yalnızca EXIF'i silinmiş dosyalar gösterilir.

Blog yazılarında (``kod=True``, K-40) ayrıca ``pre`` ve ``code`` serbesttir: kod bloğu
``<pre><code class="language-python">…</code></pre>``, satır içi kod ``<code>…</code>``. ``class`` yalnızca
``KOD_DILLERI``'ndeki bir dil için ``language-<dil>`` olabilir; başka sınıf atılır. Kod metni HTML olarak
kaçışlıdır; site derlenirken renklendirilir (frontend, Shiki).
"""

import re

import nh3
from django.conf import settings

ETIKETLER = frozenset(
    {"p", "br", "h2", "h3", "strong", "em", "a", "ul", "ol", "li", "blockquote", "img", "figure", "figcaption"}
)
KOD_ETIKETLERI = frozenset({"pre", "code"})
# Editördeki dil listesi (editor.js) ve sitedeki renklendirme (Shiki) bu adları kullanır.
KOD_DILLERI = {
    "python": "Python",
    "bash": "Bash",
    "json": "JSON",
    "yaml": "YAML",
    "sql": "SQL",
    "javascript": "JavaScript",
    "latex": "LaTeX",
    "plaintext": "Düz metin",
}
_KOD_SINIFI = re.compile(r"^language-([a-z]+)$")
IZINLI_ADRES_ONEKLERI = ("https://", "mailto:")
GORSEL_KLASORU = "duyurular/gorseller"
BELGE_KLASORU = "duyurular/belgeler"
ALT_EN_FAZLA = 200
_SRCSIZ_IMG = re.compile(r"<img(?![^>]*\ssrc=)[^>]*>")
# Görseli atılmış (veya hiç olmayan) figure, alt yazısıyla birlikte atılır.
_GORSELSIZ_FIGURE = re.compile(r"<figure>(?:(?!<img)[\s\S])*?</figure>")


def gorsel_adresi_deseni() -> re.Pattern:
    return re.compile(rf"^{re.escape(settings.MEDIA_URL)}{GORSEL_KLASORU}/[0-9a-f]{{32}}\.jpg$")


def belge_adresi_deseni() -> re.Pattern:
    return re.compile(rf"^{re.escape(settings.MEDIA_URL)}{BELGE_KLASORU}/[0-9a-f]{{32}}\.pdf$")


def _nitelik_suzgeci(etiket: str, nitelik: str, deger: str) -> str | None:
    if etiket == "a" and nitelik == "href":
        if deger.strip().lower().startswith(IZINLI_ADRES_ONEKLERI) or belge_adresi_deseni().match(deger):
            return deger
        return None
    if etiket == "img" and nitelik == "src":
        return deger if gorsel_adresi_deseni().match(deger) else None
    if etiket == "img" and nitelik == "alt":
        return " ".join(deger.split())[:ALT_EN_FAZLA]
    if etiket == "code" and nitelik == "class":
        eslesme = _KOD_SINIFI.match(deger.strip())
        return deger.strip() if eslesme and eslesme.group(1) in KOD_DILLERI else None
    return deger


def html_temizle(html: str, kod: bool = False) -> str:
    """``kod=True`` yalnızca blog yazılarında: kod bloğu ve satır içi koda izin verir."""
    nitelikler = {"a": {"href"}, "img": {"src", "alt"}}
    if kod:
        nitelikler["code"] = {"class"}
    temiz = nh3.clean(
        html or "",
        tags=set(ETIKETLER | KOD_ETIKETLERI) if kod else set(ETIKETLER),
        clean_content_tags={"script", "style"},
        attributes=nitelikler,
        url_schemes={"https", "mailto"},
        attribute_filter=_nitelik_suzgeci,
        link_rel="noopener noreferrer",
        strip_comments=True,
    )
    return _GORSELSIZ_FIGURE.sub("", _SRCSIZ_IMG.sub("", temiz)).strip()

