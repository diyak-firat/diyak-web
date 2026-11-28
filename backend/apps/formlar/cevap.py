"""Yanıt doğrulaması (PANEL.md §7): kurallar form tanımından sunucu tarafında üretilir.

Tarayıcıdaki doğrulama yalnızca kolaylıktır; kayıt sayfası gönderilen veriyi ``cevaplari_dogrula``
ile denetler. Gönderilen veride şu anahtarlar okunur:

- ``<alan_id>``: alanın değeri (çoklu seçimde birden çok değer)
- ``<alan_id>__diger``: "Diğer" seçildiyse yazılan metin
- ``aydinlatma_onayi``: her formda zorunlu, kaldırılamaz
- ``acik_riza``: form açık rıza istiyorsa zorunlu

Tanımda olmayan anahtarlar yok sayılır. Kaydedilen ``cevaplar`` tanımdaki her alanı içerir
(boş bırakılan isteğe bağlı alan ``None``, boş çoklu seçim ``[]``, işaretsiz onay ``False``).
"""

import re
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .sema import DIGER, SECIMLI_TURLER, Tur, alan_bul, tarih_coz

AYDINLATMA_ANAHTARI = "aydinlatma_onayi"
ACIK_RIZA_ANAHTARI = "acik_riza"
DIGER_DEGERI = "__diger__"
DIGER_EKI = "__diger"

KISA_METIN_SINIRI = 200
UZUN_METIN_SINIRI = 2000
DIGER_SINIRI = 150
EPOSTA_SINIRI = 254

_KONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
_TELEFON = re.compile(r"^[0-9 +()\-]+$")
_ISARETLI = {"on", "1", "true", "evet"}
_TURKCE_KUCUK = str.maketrans({"I": "ı", "İ": "i"})


@dataclass
class Sonuc:
    cevaplar: dict
    tekil_deger: str | None
    acik_riza: bool


def _degerler(veri, anahtar: str) -> list:
    if hasattr(veri, "getlist"):
        return veri.getlist(anahtar)
    deger = veri.get(anahtar)
    if deger is None:
        return []
    return list(deger) if isinstance(deger, (list, tuple)) else [deger]


def _metin(veri, anahtar: str) -> str:
    degerler = _degerler(veri, anahtar)
    deger = degerler[0] if degerler else ""
    return deger if isinstance(deger, str) else str(deger)


def _isaretli(veri, anahtar: str) -> bool:
    deger = _metin(veri, anahtar).strip().lower()
    return deger in _ISARETLI


def _tek_satir(metin: str) -> str:
    return " ".join(_KONTROL.sub(" ", metin).split())


def _cok_satir(metin: str) -> str:
    metin = metin.replace("\r\n", "\n").replace("\r", "\n")
    return _KONTROL.sub("", metin).strip()


def _kisa_metin(alan: dict, metin: str) -> str:
    metin = _tek_satir(metin)
    if len(metin) > KISA_METIN_SINIRI:
        raise ValidationError(f"En fazla {KISA_METIN_SINIRI} karakter yazabilirsiniz.")
    bicim = alan.get("bicim")
    if metin and bicim == "ogrenci_no" and not re.fullmatch(r"\d{5,15}", metin):
        raise ValidationError("Öğrenci numarası yalnızca rakamlardan oluşmalı (5–15 hane).")
    if metin and bicim == "telefon":
        rakam = sum(c.isdigit() for c in metin)
        if not _TELEFON.match(metin) or not 10 <= rakam <= 15:
            raise ValidationError("Geçerli bir telefon numarası yazın (ör. 0555 123 45 67).")
    return metin


def _secim(alan: dict, veri, secilen: str):
    """Tek seçim ve açılır liste: (değer, diğer metni)."""
    if alan.get("diger") and secilen == DIGER_DEGERI:
        diger = _tek_satir(_metin(veri, alan["id"] + DIGER_EKI))
        if not diger:
            raise ValidationError("“Diğer” seçtiyseniz açıklamasını yazın.")
        if len(diger) > DIGER_SINIRI:
            raise ValidationError(f"“Diğer” açıklaması en fazla {DIGER_SINIRI} karakter olabilir.")
        return DIGER, diger
    if secilen not in alan["secenekler"]:
        raise ValidationError("Listedeki seçeneklerden birini seçin.")
    return secilen, None


def _alan_cevabi(alan: dict, veri) -> dict:
    """Bir alanın temizlenmiş cevabı ``{anahtar: değer}``; hata varsa ``ValidationError``."""
    kimlik, tur, zorunlu = alan["id"], alan["tur"], alan["zorunlu"]
    bos_hata = ValidationError("Bu alan zorunlu.")

    if tur == Tur.COKLU_SECIM:
        secilenler = list(dict.fromkeys(s for s in _degerler(veri, kimlik) if isinstance(s, str) and s))
        if not secilenler:
            if zorunlu:
                raise bos_hata
            return {kimlik: []}
        diger = None
        if DIGER_DEGERI in secilenler and alan.get("diger"):
            _, diger = _secim(alan, veri, DIGER_DEGERI)
        if any(s not in alan["secenekler"] and s != DIGER_DEGERI for s in secilenler) or (
            DIGER_DEGERI in secilenler and not alan.get("diger")
        ):
            raise ValidationError("Listedeki seçeneklerden seçin.")
        if (en_fazla := alan.get("en_fazla")) and len(secilenler) > en_fazla:
            raise ValidationError(f"En fazla {en_fazla} seçenek seçebilirsiniz.")
        # Seçenekler formdaki sırayla kaydedilir; "Diğer" sona.
        deger = [s for s in alan["secenekler"] if s in secilenler] + ([DIGER] if diger else [])
        return {kimlik: deger, **({kimlik + DIGER_EKI: diger} if diger else {})}

    if tur == Tur.ONAY:
        isaretli = _isaretli(veri, kimlik)
        if zorunlu and not isaretli:
            raise ValidationError("Devam etmek için bu kutuyu işaretleyin.")
        return {kimlik: isaretli}

    metin = _metin(veri, kimlik)
    if tur == Tur.UZUN_METIN:
        metin = _cok_satir(metin)
    elif tur != Tur.KISA_METIN:
        metin = metin.strip()
    if not _tek_satir(metin):
        if zorunlu:
            raise bos_hata
        return {kimlik: None}

    if tur == Tur.KISA_METIN:
        return {kimlik: _kisa_metin(alan, metin)}
    if tur == Tur.UZUN_METIN:
        if len(metin) > UZUN_METIN_SINIRI:
            raise ValidationError(f"En fazla {UZUN_METIN_SINIRI} karakter yazabilirsiniz.")
        return {kimlik: metin}
    if tur == Tur.EPOSTA:
        if len(metin) > EPOSTA_SINIRI:
            raise ValidationError("E-posta adresi çok uzun.")
        validate_email(metin)
        return {kimlik: metin}
    if tur in SECIMLI_TURLER:
        deger, diger = _secim(alan, veri, metin)
        return {kimlik: deger, **({kimlik + DIGER_EKI: diger} if diger else {})}
    if tur == Tur.TARIH:
        try:
            tarih = tarih_coz(metin, alan["kip"])
        except ValueError:
            raise ValidationError("Geçerli bir tarih girin.") from None
        if (en_erken := alan.get("en_erken")) and tarih < tarih_coz(en_erken, alan["kip"]):
            raise ValidationError("Tarih izin verilen aralığın dışında (çok erken).")
        if (en_gec := alan.get("en_gec")) and tarih > tarih_coz(en_gec, alan["kip"]):
            raise ValidationError("Tarih izin verilen aralığın dışında (çok geç).")
        return {kimlik: metin}
    if tur == Tur.OLCEK:
        if not re.fullmatch(r"\d{1,2}", metin) or not alan["en_az"] <= int(metin) <= alan["en_cok"]:
            raise ValidationError(f"{alan['en_az']} ile {alan['en_cok']} arasında bir değer seçin.")
        return {kimlik: int(metin)}
    raise ValidationError("Bilinmeyen alan türü.")  # tanım şemadan geçtiği için buraya gelinmez


def tekil_normalize(alan: dict, deger) -> str | None:
    """Tekil karşılaştırma için değer: aynı kişinin farklı yazımları aynı sonucu verir."""
    if not isinstance(deger, str) or not deger.strip():
        return None
    if alan["tur"] == Tur.EPOSTA:
        return deger.strip().lower()
    bicim = alan.get("bicim")
    if bicim == "ogrenci_no":
        return deger.strip()
    if bicim == "telefon":
        rakam = "".join(c for c in deger if c.isdigit())
        # 0555…, +90 555… ve 555… aynı numaradır.
        if len(rakam) == 12 and rakam.startswith("90"):
            rakam = rakam[2:]
        elif len(rakam) == 11 and rakam.startswith("0"):
            rakam = rakam[1:]
        return rakam
    return " ".join(deger.translate(_TURKCE_KUCUK).lower().split())


def cevaplari_dogrula(form, veri) -> Sonuc:
    """Gönderilen veriyi formun tanımına göre denetler. Hata varsa ``ValidationError({anahtar: [...]})``."""
    tanim = form.alanlar
    cevaplar, hatalar = {}, {}
    for alan in tanim["alanlar"]:
        try:
            cevaplar.update(_alan_cevabi(alan, veri))
        except ValidationError as hata:
            hatalar[alan["id"]] = hata.messages
    if not _isaretli(veri, AYDINLATMA_ANAHTARI):
        hatalar[AYDINLATMA_ANAHTARI] = ["Devam etmek için aydınlatma metnini okuduğunuzu onaylayın."]
    acik_riza = _isaretli(veri, ACIK_RIZA_ANAHTARI) if form.acik_riza_gerekli else False
    if form.acik_riza_gerekli and not acik_riza:
        hatalar[ACIK_RIZA_ANAHTARI] = ["Bu form açık rızanız olmadan gönderilemez."]
    if hatalar:
        raise ValidationError(hatalar)
    tekil = None
    if form.tekil_alan and (alan := alan_bul(tanim, form.tekil_alan)):
        tekil = tekil_normalize(alan, cevaplar.get(alan["id"]))
    return Sonuc(cevaplar=cevaplar, tekil_deger=tekil, acik_riza=acik_riza)
