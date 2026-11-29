"""Kaynak alanlarının doğrulaması. Model her kayıtta çağırır; hangi yoldan gelirse gelsin (panel,
Admin) geçersiz bağlantı veya BibTeX veritabanına girmez.

Alanlarda HTML yoktur; sitede ve panelde her şey kaçışlanarak gösterilir.
"""

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

EN_FAZLA_BAGLANTI = 6
BAGLANTI_ADI_EN_FAZLA = 40
URL_EN_FAZLA = 500
BIBTEX_EN_FAZLA = 5000
ACIKLAMA_EN_FAZLA = 1500

_https = URLValidator(schemes=["https"])


def baglantilari_dogrula(baglantilar) -> list[dict]:
    """``[{ad, url}]`` listesini doğrular ve boşlukları kırpılmış halini döndürür."""
    if not isinstance(baglantilar, list):
        raise ValidationError("Bağlantılar bir liste olmalı.")
    if len(baglantilar) > EN_FAZLA_BAGLANTI:
        raise ValidationError(f"En fazla {EN_FAZLA_BAGLANTI} bağlantı eklenebilir.")
    temiz = []
    for b in baglantilar:
        if not isinstance(b, dict) or set(b) != {"ad", "url"}:
            raise ValidationError("Her bağlantının bir adı ve adresi olmalı.")
        ad, url = str(b["ad"]).strip(), str(b["url"]).strip()
        if not ad or not url:
            raise ValidationError("Her bağlantının bir adı ve adresi olmalı.")
        if len(ad) > BAGLANTI_ADI_EN_FAZLA:
            raise ValidationError(f"Bağlantı adı en fazla {BAGLANTI_ADI_EN_FAZLA} karakter olabilir.")
        if len(url) > URL_EN_FAZLA:
            raise ValidationError(f"Bağlantı adresi en fazla {URL_EN_FAZLA} karakter olabilir.")
        try:
            _https(url)
        except ValidationError as hata:
            raise ValidationError(f"“{ad}” bağlantısı geçerli bir https:// adresi olmalı.") from hata
        temiz.append({"ad": ad, "url": url})
    return temiz


def aciklama_dogrula(metin: str) -> str:
    """Düz metin; paragraflar boş satırla ayrılır. Satır sonları sadeleştirilir, en çok iki ardışık."""
    metin = (metin or "").replace("\r\n", "\n").strip()
    paragraflar = [" ".join(p.split()) for p in metin.split("\n\n")]
    metin = "\n\n".join(p for p in paragraflar if p)
    if len(metin) > ACIKLAMA_EN_FAZLA:
        raise ValidationError(f"Açıklama en fazla {ACIKLAMA_EN_FAZLA} karakter olabilir.")
    return metin


def bibtex_dogrula(metin: str) -> str:
    """Boş olabilir. Doluysa "@" ile başlamalı ve süslü parantezleri dengeli olmalı."""
    metin = (metin or "").strip().replace("\r\n", "\n")
    if not metin:
        return ""
    if len(metin) > BIBTEX_EN_FAZLA:
        raise ValidationError(f"BibTeX en fazla {BIBTEX_EN_FAZLA} karakter olabilir.")
    if not metin.startswith("@"):
        raise ValidationError("BibTeX kaydı “@” ile başlamalı (ör. @inproceedings{…}).")
    derinlik = 0
    for harf in metin:
        if harf == "{":
            derinlik += 1
        elif harf == "}":
            derinlik -= 1
            if derinlik < 0:
                break
    if derinlik != 0:
        raise ValidationError("BibTeX kaydındaki süslü parantezler dengeli değil; kaydı yeniden kopyalayın.")
    return metin
