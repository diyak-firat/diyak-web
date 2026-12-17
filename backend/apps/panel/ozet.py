"""Akşam özeti: onay bekleyen işler, silme istekleri ve düzeltme istekleri her gün ``OZET_SAATI``'nde
(varsayılan 18:00) kişi başına tek e-postada (gece_zamanlayici çalıştırır).

Anında e-posta yerine özet: e-posta kotası korunur ve onaya gönderilip kısa sürede geri çekilen içerik
Yönetim Kurulu'nu rahatsız etmez. Özet o anki duruma bakar: geri çekilen veya karara bağlanan iş girmez.

- Son 24 saatte bekleyen hale gelen işler listelenir; önceki günlerden kalanlar yalnızca sayı olarak
  eklenir (ana ekranda zaten görünür). Kişinin kendi gönderdiği iş kendisine bildirilmez.
- Son 24 saatte düzeltmesi istenen ve hâlâ düzeltme bekleyen içerik hazırlayanına bildirilir.
- Yeni bir şey yoksa e-posta gitmez.
"""

from datetime import timedelta

from django.apps import apps as django_apps
from django.conf import settings
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .bekleyenler import _satir, onay_satirlari
from .eposta import gonder
from .kota import Oncelik

PENCERE = timedelta(hours=24)

# İşlem kaydındaki nesne türü → özette görünen ad ve panel adresi.
DUZELTME_TURLERI = {
    "duyurular.duyuru": ("Duyuru", lambda n: reverse("panel:duyuru", args=[n.pk])),
    "formlar.form": ("Form", lambda n: reverse("panel:form", args=[n.pk])),
    "kaynaklar.kaynak": ("Kaynak", lambda n: reverse("panel:kaynak", args=[n.pk])),
    "blog.yazi": ("Blog yazısı", lambda n: reverse("panel:blog_yazi", args=[n.pk])),
    "ekip.degisiklik": ("Ekip değişikliği", lambda n: reverse("panel:ekip")),
}


def _duzeltmeler(baslangic) -> dict[int, list[dict]]:
    """Son pencerede düzeltmesi istenip hâlâ taslakta duran içerikler, hazırlayana göre."""
    from apps.denetim.models import Eylem, IslemKaydi

    sonuc: dict[int, list[dict]] = {}
    gorulen = set()
    kayitlar = IslemKaydi.objects.filter(eylem=Eylem.DUZELTME_ISTEME, zaman__gt=baslangic).order_by("zaman")
    for kayit in kayitlar:
        if kayit.nesne_turu not in DUZELTME_TURLERI or (kayit.nesne_turu, kayit.nesne_id) in gorulen:
            continue
        gorulen.add((kayit.nesne_turu, kayit.nesne_id))
        model = django_apps.get_model(kayit.nesne_turu)
        nesne = model.objects.filter(pk=kayit.nesne_id).select_related("olusturan").first()
        if nesne is None or nesne.durum != "taslak" or nesne.olusturan is None or not nesne.olusturan.is_active:
            continue
        tur, adres = DUZELTME_TURLERI[kayit.nesne_turu]
        baslik = getattr(nesne, "baslik", None) or getattr(nesne, "ozet", "")
        sonuc.setdefault(nesne.olusturan_id, []).append(_satir(tur, baslik, adres(nesne), None, kayit.zaman))
    return sonuc


def ozet_gonder(simdi=None) -> int:
    """Özetleri gönderir; gönderilen e-posta sayısını döndürür."""
    from apps.accounts.models import Kullanici, RolAtamasi

    simdi = simdi or timezone.now()
    baslangic = simdi - PENCERE
    duzeltmeler = _duzeltmeler(baslangic)
    kisiler = Kullanici.objects.filter(is_active=True, pk__in=RolAtamasi.objects.etkin().values("kullanici")).order_by("pk")
    gonderilen = 0
    for k in kisiler:
        bekleyen = [r for r in onay_satirlari(k) or [] if r["kisi"] != k]
        if k.email.lower() in settings.YK_BILDIRIMI_HARIC:
            # Onay bildirimini almayanlar yalnızca silme isteklerini alır (Başkan ve Yardımcısı).
            bekleyen = [r for r in bekleyen if r["tur"].startswith("Silme isteği")]
        yeni = [r for r in bekleyen if r["zaman"] > baslangic]
        duz = duzeltmeler.get(k.pk, [])
        if not yeni and not duz:
            continue
        metin = render_to_string(
            "panel/eposta/aksam_ozeti.txt",
            {"yeni": yeni, "duzeltmeler": duz, "eski_sayisi": len(bekleyen) - len(yeni), "panel_adresi": settings.PANEL_ADRESI},
        )
        sayi = len(yeni) + len(duz)
        if gonder(f"DİYAK Panel: sizi bekleyen {sayi} iş", metin, [k.email], Oncelik.BILDIRIM):
            gonderilen += 1
    return gonderilen
