"""E-posta kotası: SMTP sağlayıcısının günlük, aylık ve kredi sınırları içinde kalmak.

Sağlayıcı (SenderTR) krediyi alıcı başına düşer: bir e-posta 5 kişiye gidiyorsa 5 kredi. Gönderilen her
e-posta alıcı sayısı kadar ``EpostaSayaci``'na yazılır. Sınırlar ``.env``'den gelir (config/settings/base.py);
boş bırakılan sınır uygulanmaz.

Her e-postanın bir önceliği vardır. Bir sınır dolmaya yaklaştıkça önce düşük öncelikliler durur; böylece
davet ve güvenlik uyarıları için yer kalır:

    1 KRITIK   davet, şifre belirleme, yeni cihaz uyarısı, şifre değişti, kredi uyarıları  → sınırın %100'üne kadar
    2 ONEMLI   sorun bildirimi                                                          → %90'a kadar
    3 BILDIRIM akşam özeti, silme kararı, sıralama reddi                                → %70'e kadar
    4 DUSUK    rol bitiş hatırlatması                                                   → %50'ye kadar

Gönderilmeyen e-posta işlem kaydına (alıcı adresi olmadan) yazılır; bildirimlerin konusu panelin ana
ekranında zaten görünür.
"""

from datetime import date
from enum import IntEnum

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from .models import EpostaSayaci


class Oncelik(IntEnum):
    KRITIK = 1
    ONEMLI = 2
    BILDIRIM = 3
    DUSUK = 4


ESIK = {Oncelik.KRITIK: 1.0, Oncelik.ONEMLI: 0.9, Oncelik.BILDIRIM: 0.7, Oncelik.DUSUK: 0.5}
# Kredinin bu kadarı kullanılınca Teknik sorumlulara bir kez uyarı gider (bildirimler %70'te durur).
KREDI_UYARI_ORANI = 0.6


def _toplam(**filtre) -> int:
    return EpostaSayaci.objects.filter(**filtre).aggregate(t=Sum("adet"))["t"] or 0


def sinirlar(bugun: date | None = None) -> list[dict]:
    """Tanımlı her sınır için ad, sınır ve kullanılan. Tanımsız sınır listede yer almaz."""
    bugun = bugun or timezone.localdate()
    sonuc = []
    if settings.EPOSTA_GUNLUK_SINIR is not None:
        sonuc.append({"ad": "günlük", "sinir": settings.EPOSTA_GUNLUK_SINIR, "kullanilan": _toplam(tarih=bugun)})
    if settings.EPOSTA_AYLIK_SINIR is not None:
        sonuc.append({
            "ad": "aylık",
            "sinir": settings.EPOSTA_AYLIK_SINIR,
            "kullanilan": _toplam(tarih__gte=bugun.replace(day=1), tarih__lte=bugun),
        })
    if settings.EPOSTA_KREDI is not None and settings.EPOSTA_KREDI_TARIHI is not None:
        sonuc.append({
            "ad": "kredi",
            "sinir": settings.EPOSTA_KREDI,
            "kullanilan": _toplam(tarih__gte=settings.EPOSTA_KREDI_TARIHI),
        })
    return sonuc


def asilan_sinir(oncelik: Oncelik, adet: int, bugun: date | None = None) -> str | None:
    """Bu öncelikte ``adet`` e-posta gönderilirse aşılacak ilk sınırın adı; aşılmıyorsa None."""
    for s in sinirlar(bugun):
        if s["kullanilan"] + adet > int(s["sinir"] * ESIK[oncelik]):
            return s["ad"]
    return None


def say(adet: int, bugun: date | None = None) -> None:
    bugun = bugun or timezone.localdate()
    with transaction.atomic():
        sayac, _ = EpostaSayaci.objects.select_for_update().get_or_create(tarih=bugun)
        EpostaSayaci.objects.filter(pk=sayac.pk).update(adet=F("adet") + adet)


def durum(bugun: date | None = None) -> list[dict]:
    """Ana ekran için (Teknik sorumlu): her sınırın kullanımı ve yüzdesi."""
    sonuc = []
    for s in sinirlar(bugun):
        s["kalan"] = max(s["sinir"] - s["kullanilan"], 0)
        s["yuzde"] = round(100 * s["kullanilan"] / s["sinir"]) if s["sinir"] else 100
        s["bildirimler_durdu"] = s["kullanilan"] >= int(s["sinir"] * ESIK[Oncelik.BILDIRIM])
        sonuc.append(s)
    return sonuc


def _uyari_verildi_mi(tur: str, anahtar: str) -> bool:
    from apps.denetim.models import Eylem, IslemKaydi

    return IslemKaydi.objects.filter(
        eylem=Eylem.EPOSTA_KREDI_UYARISI, ayrinti__tur=tur, ayrinti__anahtar=anahtar
    ).exists()


def _uyar(tur: str, anahtar: str, sablon: str, konu: str, baglam: dict) -> bool:
    """Teknik sorumlulara bir kez gider; kayıt e-postadan önce yazılır (iki kez gitmesin)."""
    from django.template.loader import render_to_string

    from apps.denetim.kayit import kaydet
    from apps.denetim.models import Eylem

    from .eposta import gonder, teknik_epostalari

    if _uyari_verildi_mi(tur, anahtar):
        return False
    alicilar = teknik_epostalari()
    if not alicilar:
        return False
    kaydet(Eylem.EPOSTA_KREDI_UYARISI, ayrinti={"tur": tur, "anahtar": anahtar})
    metin = render_to_string(sablon, {**baglam, "panel_adresi": settings.PANEL_ADRESI})
    return gonder(konu, metin, alicilar, Oncelik.KRITIK)


def kredi_azaldiysa_uyar(bugun: date | None = None) -> bool:
    """Kredinin KREDI_UYARI_ORANI'ı kullanılınca bir kez (her kredi tarihi için) uyarır."""
    kredi = next((s for s in sinirlar(bugun) if s["ad"] == "kredi"), None)
    if kredi is None or kredi["kullanilan"] < kredi["sinir"] * KREDI_UYARI_ORANI:
        return False
    return _uyar(
        "azaldi",
        settings.EPOSTA_KREDI_TARIHI.isoformat(),
        "panel/eposta/kredi_azaldi.txt",
        "DİYAK Panel: e-posta kredisi azalıyor",
        {"kalan": max(kredi["sinir"] - kredi["kullanilan"], 0), "toplam": kredi["sinir"]},
    )


def kredi_hatirlatmasi(bugun: date | None = None) -> bool:
    """EPOSTA_KREDI_HATIRLATMA günü (o gün kaçırılırsa sonraki ilk gece) bir kez. Gece görevi çağırır."""
    bugun = bugun or timezone.localdate()
    gun = settings.EPOSTA_KREDI_HATIRLATMA
    if gun is None or bugun < gun:
        return False
    kredi = next((s for s in sinirlar(bugun) if s["ad"] == "kredi"), None)
    return _uyar(
        "hatirlatma",
        gun.isoformat(),
        "panel/eposta/kredi_hatirlatma.txt",
        "DİYAK Panel: e-posta kredisi alınmalı",
        {"kalan": max(kredi["sinir"] - kredi["kullanilan"], 0) if kredi else None},
    )
