"""Panelin gönderdiği e-postalar. İçerikte yalnızca gerekli bilgi bulunur.

Bütün gönderimler `gonder` üzerinden yapılır: SMTP sunucusuna ulaşılamazsa veya gönderim reddedilirse
hata yutulur, kayda (alıcı adresi olmadan) yazılır ve False döner. Gönderen adresinin gelen kutusu
yoktur; EPOSTA_YANIT_ADRESI tanımlıysa yanıtlar oraya gider (Reply-To). E-posta yalnızca bildirimdir; asıl
işlem (onaya gönderme, giriş, şifre değiştirme) e-posta gitmese de tamamlanır.
"""

import logging
import smtplib

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.urls import reverse


kayitci = logging.getLogger(__name__)


def gonder(konu: str, metin: str, alicilar: list[str]) -> bool:
    """E-postayı gönderir; gönderilemezse işlemi bozmadan False döner."""
    yanit = [settings.EPOSTA_YANIT_ADRESI] if settings.EPOSTA_YANIT_ADRESI else None
    try:
        EmailMessage(konu, metin, None, alicilar, reply_to=yanit).send()
    except (smtplib.SMTPException, OSError) as hata:
        # Hata metni alıcı adreslerini içerebilir; kayda yalnızca türü yazılır (PANEL.md §9).
        kayitci.error("E-posta gönderilemedi (%s): %s", type(hata).__name__, konu)
        return False
    return True


def davet_baglantisi(token: str) -> str:
    return settings.PANEL_ADRESI + reverse("panel:davet", args=[token])


def davet_epostasi_gonder(davet, token: str) -> bool:
    metin = render_to_string(
        "panel/eposta/davet.txt",
        {"davet": davet, "baglanti": davet_baglantisi(token), "son_gecerlilik": davet.son_gecerlilik},
    )
    return gonder("DİYAK Panel daveti", metin, [davet.eposta])


def sifre_baglantisi_epostasi_gonder(kayit, token: str) -> bool:
    metin = render_to_string(
        "panel/eposta/sifre_belirleme.txt",
        {
            "baglanti": settings.PANEL_ADRESI + reverse("panel:sifre_baglantisi", args=[token]),
            "son_gecerlilik": kayit.son_gecerlilik,
        },
    )
    return gonder("DİYAK Panel: şifre belirleme bağlantısı", metin, [kayit.kullanici.email])


def _yk_epostalari(haric=None) -> list[str]:
    from apps.accounts.models import Rol, RolAtamasi

    sorgu = RolAtamasi.objects.etkin().filter(rol=Rol.YONETIM_KURULU)
    if haric is not None:
        sorgu = sorgu.exclude(kullanici=haric)
    adresler = set(sorgu.values_list("kullanici__email", flat=True))
    return sorted(a for a in adresler if a.lower() not in settings.YK_BILDIRIMI_HARIC)


def onay_epostasi_gonder(nesne, gonderen=None, tur="duyuru", adres_adi="panel:duyuru", baslik=None) -> None:
    """Onaya gönderilen içerik için Yönetim Kurulu'na bildirim. Yalnızca başlık ve panel bağlantısı."""
    alicilar = _yk_epostalari(haric=gonderen)
    if not alicilar:
        return
    metin = render_to_string(
        "panel/eposta/onay_bekliyor.txt",
        {"tur": tur, "baslik": baslik or nesne.baslik, "baglanti": settings.PANEL_ADRESI + reverse(adres_adi, args=[nesne.pk])},
    )
    gonder(f"DİYAK Panel: onay bekleyen 1 {tur} var", metin, alicilar)


def duzeltme_epostasi_gonder(nesne, tur="duyuru", adres_adi="panel:duyuru", baslik=None, adres_arg=True) -> None:
    """Düzeltme istendiğinde hazırlayana bildirim. Notun kendisi panelde görünür."""
    if nesne.olusturan is None or not nesne.olusturan.is_active:
        return
    adres = reverse(adres_adi, args=[nesne.pk]) if adres_arg else reverse(adres_adi)
    metin = render_to_string(
        "panel/eposta/duzeltme_istendi.txt",
        {"tur": tur, "baslik": baslik or nesne.baslik, "baglanti": settings.PANEL_ADRESI + adres},
    )
    gonder(f"DİYAK Panel: {tur} için düzeltme istendi", metin, [nesne.olusturan.email])


def _baskan_ve_yardimci_epostalari(haric=None) -> list[str]:
    from apps.accounts.models import ATAMA_YETKILI_GOREVLER, Rol, RolAtamasi

    sorgu = RolAtamasi.objects.etkin().filter(rol=Rol.YONETIM_KURULU, gorev_adi__in=ATAMA_YETKILI_GOREVLER)
    if haric is not None:
        sorgu = sorgu.exclude(kullanici=haric)
    return sorted(set(sorgu.values_list("kullanici__email", flat=True)))


def silme_istegi_epostasi_gonder(istek, nesne=None, tur="duyuru", adres_adi="panel:duyuru") -> None:
    """Başkan ve Başkan Yardımcısı'na: yalnızca başlık ve panel bağlantısı (gerekçe panelde)."""
    alicilar = _baskan_ve_yardimci_epostalari(haric=istek.isteyen)
    if not alicilar:
        return
    nesne = nesne or istek.duyuru
    metin = render_to_string(
        "panel/eposta/silme_istegi.txt",
        {"tur": tur, "baslik": nesne.baslik, "baglanti": settings.PANEL_ADRESI + reverse(adres_adi, args=[nesne.pk])},
    )
    gonder("DİYAK Panel: onay bekleyen 1 silme isteği var", metin, alicilar)


def silme_karari_epostasi_gonder(isteyen, baslik: str, onaylandi: bool) -> None:
    if isteyen is None or not isteyen.is_active:
        return
    metin = render_to_string("panel/eposta/silme_karari.txt", {"baslik": baslik, "onaylandi": onaylandi})
    konu = "silme isteğiniz onaylandı" if onaylandi else "silme isteğiniz reddedildi"
    gonder(f"DİYAK Panel: {konu}", metin, [isteyen.email])


def sira_karari_epostasi_gonder(istek) -> None:
    """Sıralama isteği reddedildiğinde isteyene; notun kendisi panelde görünür."""
    if istek.isteyen is None or not istek.isteyen.is_active:
        return
    metin = render_to_string(
        "panel/eposta/sira_reddedildi.txt",
        {"baslik": istek.baslik, "baglanti": settings.PANEL_ADRESI + reverse("panel:kaynak_sira_istegi", args=[istek.pk])},
    )
    gonder("DİYAK Panel: sıralama isteğiniz reddedildi", metin, [istek.isteyen.email])
