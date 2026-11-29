"""Duyuru gövdesinin HTML temizliği (PANEL.md §9). Gövde kaydedilmeden önce her zaman buradan geçer.

İzin listesi: p, br, h2, h3, strong, em, a[href], ul, ol, li, blockquote, img[src, alt]. Bağlantılar
yalnızca ``https:`` ve ``mailto:`` olabilir ve ``rel="noopener noreferrer"`` alır.

Görseller (``img``) yalnızca panelden yüklenmiş, sunucuda yeniden kodlanmış duyuru görselinin
adresini gösterebilir (``/medya/duyurular/gorseller/<32 hex>.jpg``). Dış adresli, ``data:`` veya
başka bir yoldaki görsel ``src``'siz kalır ve tamamen atılır; böylece metin dışarıdan görsel çekmez
(izleme pikseli, karışık içerik) ve yalnızca EXIF'i silinmiş dosyalar gösterilir.
"""

import re

import nh3
from django.conf import settings

ETIKETLER = frozenset({"p", "br", "h2", "h3", "strong", "em", "a", "ul", "ol", "li", "blockquote", "img"})
IZINLI_ADRES_ONEKLERI = ("https://", "mailto:")
GORSEL_KLASORU = "duyurular/gorseller"
ALT_EN_FAZLA = 200
_SRCSIZ_IMG = re.compile(r"<img(?![^>]*\ssrc=)[^>]*>")


def gorsel_adresi_deseni() -> re.Pattern:
    return re.compile(rf"^{re.escape(settings.MEDIA_URL)}{GORSEL_KLASORU}/[0-9a-f]{{32}}\.jpg$")


def _nitelik_suzgeci(etiket: str, nitelik: str, deger: str) -> str | None:
    if etiket == "a" and nitelik == "href":
        return deger if deger.strip().lower().startswith(IZINLI_ADRES_ONEKLERI) else None
    if etiket == "img" and nitelik == "src":
        return deger if gorsel_adresi_deseni().match(deger) else None
    if etiket == "img" and nitelik == "alt":
        return " ".join(deger.split())[:ALT_EN_FAZLA]
    return deger


def html_temizle(html: str) -> str:
    temiz = nh3.clean(
        html or "",
        tags=set(ETIKETLER),
        clean_content_tags={"script", "style"},
        attributes={"a": {"href"}, "img": {"src", "alt"}},
        url_schemes={"https", "mailto"},
        attribute_filter=_nitelik_suzgeci,
        link_rel="noopener noreferrer",
        strip_comments=True,
    )
    return _SRCSIZ_IMG.sub("", temiz).strip()


def altsiz_gorsel_var_mi(html: str) -> bool:
    """Alt metni boş görsel var mı (erişilebilirlik; onaya gönderme engeli)."""
    return bool(re.search(r'<img(?![^>]*\salt="[^"]*\S[^"]*")[^>]*>', html or ""))
