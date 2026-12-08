"""Hiçbir kayıtta geçmeyen yüklenmiş dosyaların silinmesi (gece görevi).

Dosyalar kayıttan bağımsız kalabilir: editöre yüklenip metinden çıkarılan görsel, değiştirilen kapak veya
fotoğraf, silinen duyurunun PDF'i. Bir dosya ancak şu üç koşulun hepsi sağlanırsa silinir:

- Aşağıdaki klasörlerden birindedir (başka klasöre dokunulmaz).
- Hiçbir kaydın dosya alanında yoktur ve adı hiçbir kaydın metninde, JSON verisinde geçmez (duyuru ve
  blog gövdesi, formun soru görselleri, ekip değişikliğinin dondurulmuş hali dahil). Tarama geneldir:
  yeni bir model eklense de dosyası korunur.
- ``EN_AZ_YAS``'tan eskidir. Editöre yeni yüklenmiş ama metni henüz kaydedilmemiş görsel silinmez.

Dosya hemen silinmez: ``SILINENLER/<tarih>/<eski yolu>``'na taşınır ve ``BEKLEME`` sonra silinir. Veritabanı
eski bir yedekten geri yüklenirse geri gelen kaydın dosyası oradan alınır (OPERASYON.md §9). Bu klasör
dışarıya sunulmaz (Caddyfile).

Bir veritabanı hatası veya yanlış veritabanına bağlanma bütün dosyaları "kullanılmıyor" gösterebilir;
bu yüzden dosyaların yarısından fazlası taşınacaksa hiçbir şeye dokunulmaz (``zorla`` ile aşılır).
"""

import json
import logging
from datetime import date, timedelta
from urllib.parse import quote

from django.apps import apps
from django.core.files.storage import default_storage
from django.db import models
from django.utils import timezone

kayitci = logging.getLogger(__name__)

TEMIZLENEN_KLASORLER = ("duyurular", "blog", "ekip", "formlar", "kaynaklar")
EN_AZ_YAS = timedelta(days=7)
SILINENLER = "_silinenler"
BEKLEME = timedelta(days=30)
# İşlem kaydı ve form yanıtları dosya adresi tutmaz; taranmaz (yanıtlar kişisel veridir).
TARANMAYAN = {"denetim.islemkaydi", "formlar.yanit"}
GUVENLIK_ESIGI = 20  # bu kadar dosyanın altında oran denetimi yapılmaz


class FazlaSilme(Exception):
    """Dosyaların yarısından fazlası kullanılmıyor görünüyor; büyük olasılıkla bir yanlışlık var."""


def _kullanilanlar() -> tuple[set[str], str]:
    """Dosya alanlarındaki adlar ve bütün metin/JSON alanlarının birleşik metni."""
    adlar: set[str] = set()
    parcalar: list[str] = []
    for model in apps.get_models():
        if not model.__module__.startswith("apps.") or model._meta.label_lower in TARANMAYAN:
            continue
        dosya_alanlari = [a.name for a in model._meta.concrete_fields if isinstance(a, models.FileField)]
        metin_alanlari = [
            a.name
            for a in model._meta.concrete_fields
            if isinstance(a, (models.CharField, models.TextField, models.JSONField)) and not isinstance(a, models.FileField)
        ]
        if dosya_alanlari:
            for satir in model._default_manager.values_list(*dosya_alanlari):
                adlar.update(ad for ad in satir if ad)
        if metin_alanlari:
            for satir in model._default_manager.values_list(*metin_alanlari):
                for deger in satir:
                    if isinstance(deger, (dict, list)):
                        parcalar.append(json.dumps(deger, ensure_ascii=False))
                    elif deger:
                        parcalar.append(str(deger))
    return adlar, "\n".join(parcalar)


def _dosyalar(klasor: str):
    try:
        alt_klasorler, dosyalar = default_storage.listdir(klasor)
    except FileNotFoundError:
        return
    for ad in dosyalar:
        yield f"{klasor}/{ad}"
    for alt in alt_klasorler:
        yield from _dosyalar(f"{klasor}/{alt}")


def kullanilmayan_dosyalar(simdi=None) -> tuple[list[str], int]:
    """Silinebilecek dosyalar ve taranan toplam dosya sayısı."""
    simdi = simdi or timezone.now()
    adlar, metin = _kullanilanlar()
    adaylar, toplam = [], 0
    for klasor in TEMIZLENEN_KLASORLER:
        for ad in _dosyalar(klasor):
            toplam += 1
            if ad in adlar or ad in metin or quote(ad) in metin:
                continue
            if default_storage.get_modified_time(ad) > simdi - EN_AZ_YAS:
                continue
            adaylar.append(ad)
    return sorted(adaylar), toplam


def _tasi(ad: str, gun: date) -> None:
    hedef = f"{SILINENLER}/{gun.isoformat()}/{ad}"
    with default_storage.open(ad, "rb") as kaynak:
        default_storage.save(hedef, kaynak)
    default_storage.delete(ad)


def _eski_silinenleri_bosalt(bugun: date) -> int:
    """``BEKLEME``'den eski taşıma günlerinin klasörlerini kalıcı olarak siler."""
    try:
        gunler, _ = default_storage.listdir(SILINENLER)
    except FileNotFoundError:
        return 0
    sayi = 0
    for gun in gunler:
        try:
            tarih = date.fromisoformat(gun)
        except ValueError:
            continue
        if tarih <= bugun - BEKLEME:
            for ad in _dosyalar(f"{SILINENLER}/{gun}"):
                default_storage.delete(ad)
                sayi += 1
    return sayi


def kullanilmayan_dosyalari_sil(simdi=None, zorla: bool = False) -> list[str]:
    """Kullanılmayan dosyaları silinenler klasörüne taşır, ``BEKLEME``'yi dolduranları kalıcı siler."""
    simdi = simdi or timezone.now()
    bugun = timezone.localdate(simdi)
    adaylar, toplam = kullanilmayan_dosyalar(simdi)
    if not zorla and toplam >= GUVENLIK_ESIGI and len(adaylar) * 2 > toplam:
        raise FazlaSilme(f"{toplam} dosyanın {len(adaylar)} tanesi kullanılmıyor görünüyor; hiçbirine dokunulmadı.")
    for ad in adaylar:
        _tasi(ad, bugun)
    kalici = _eski_silinenleri_bosalt(bugun)
    if adaylar or kalici:
        kayitci.info("Kullanılmayan %s dosya silinenlere taşındı, %s dosya kalıcı silindi.", len(adaylar), kalici)
    return adaylar


def geri_alinabilecekler() -> list[tuple[str, str]]:
    """Silinenler klasöründe olup bir kayıtta yeniden geçen dosyalar: ``(silinenlerdeki ad, asıl yolu)``.

    Veritabanı eski bir yedekten geri yüklendiğinde geri gelen kayıtların dosyalarını bulur. Aynı dosya
    birden çok gün taşınmışsa en yenisi alınır; asıl yolunda dosya varsa dokunulmaz.
    """
    adlar, metin = _kullanilanlar()
    bulunan: dict[str, str] = {}
    for ad in sorted(_dosyalar(SILINENLER)):
        _, _gun, asil = ad.split("/", 2)
        if asil in adlar or asil in metin or quote(asil) in metin:
            bulunan[asil] = ad  # sıralı gezildiği için en yeni gün en son yazılır
    return [(ad, asil) for asil, ad in sorted(bulunan.items()) if not default_storage.exists(asil)]


def geri_al() -> list[str]:
    geri = []
    for ad, asil in geri_alinabilecekler():
        with default_storage.open(ad, "rb") as kaynak:
            kaydedilen = default_storage.save(asil, kaynak)
        if kaydedilen != asil:  # aynı anda başka bir dosya oluştuysa
            default_storage.delete(kaydedilen)
            continue
        default_storage.delete(ad)
        geri.append(asil)
    return geri
