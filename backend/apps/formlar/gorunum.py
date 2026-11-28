"""Form tanımını şablonda göstermek için hazırlar (panel önizlemesi, onay ekranı, kayıt sayfası)."""

from django.core.files.storage import default_storage

from .sema import SECIMLI_TURLER, Tur


def alanlari_hazirla(tanim: dict) -> list[dict]:
    alanlar = []
    for alan in tanim.get("alanlar", []):
        a = dict(alan)
        if alan["tur"] == Tur.OLCEK:
            a["olcek_degerleri"] = list(range(alan["en_az"], alan["en_cok"] + 1))
        if alan.get("gorsel"):
            a["gorsel_adresi"] = default_storage.url(alan["gorsel"])
        a["secimli"] = alan["tur"] in SECIMLI_TURLER
        alanlar.append(a)
    return alanlar
