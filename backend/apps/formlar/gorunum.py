"""Form tanımını şablonda göstermek için hazırlar (panel önizlemesi, onay ekranı, kayıt sayfası)."""

from django.core.files.storage import default_storage

from .sema import SECIMLI_TURLER, Tur


def alanlari_hazirla(tanim: dict, ekler=(), ek_adresi=None) -> list[dict]:
    """``ekler``: formun FormEki'leri; onay sorusuna bağlı belge bağlantı olarak eklenir.

    ``ek_adresi(ek)``: belgenin indirme adresi (panelde panel adresi, kayıt sayfasında herkese açık adres).
    """
    ek_haritasi = {e.pk: e for e in ekler}
    alanlar = []
    for alan in tanim.get("alanlar", []):
        a = dict(alan)
        if alan["tur"] == Tur.OLCEK:
            a["olcek_degerleri"] = list(range(alan["en_az"], alan["en_cok"] + 1))
        if alan.get("gorsel"):
            a["gorsel_adresi"] = default_storage.url(alan["gorsel"])
        a["secimli"] = alan["tur"] in SECIMLI_TURLER
        if (ek := ek_haritasi.get(alan.get("ek"))) is not None:
            a["belge"] = {"ad": ek.ad, "adres": ek_adresi(ek) if ek_adresi else ""}
        alanlar.append(a)
    return alanlar


def bagimsiz_ekler(form) -> list:
    """Hiçbir onay sorusuna bağlanmamış PDF'ler formun başında indirme bağlantısı olarak gösterilir."""
    bagli = {a.get("ek") for a in form.alanlar.get("alanlar", [])}
    return [e for e in form.ekler.all() if e.pk not in bagli]
