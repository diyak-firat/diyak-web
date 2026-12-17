"""Panelin gönderdiği e-postalar. İçerikte yalnızca gerekli bilgi bulunur.

Bütün gönderimler `gonder` üzerinden yapılır: SMTP sunucusuna ulaşılamazsa veya gönderim reddedilirse
hata yutulur, kayda (alıcı adresi olmadan) yazılır ve False döner. Gönderen adresinin gelen kutusu
yoktur; EPOSTA_YANIT_ADRESI tanımlıysa yanıtlar oraya gider (Reply-To). E-posta yalnızca bildirimdir; asıl
işlem (onaya gönderme, giriş, şifre değiştirme) e-posta gitmese de tamamlanır.

Her e-postanın bir önceliği vardır; kota dolmaya yaklaşınca düşük öncelikliler gönderilmez (kota.py).
Onay bekleyen işler, silme istekleri ve düzeltme istekleri anında değil, akşam özetinde gider (ozet.py).
"""

import logging
import smtplib

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.urls import reverse

from . import kota
from .kota import Oncelik

kayitci = logging.getLogger(__name__)


def gonder(konu: str, metin: str, alicilar: list[str], oncelik: Oncelik) -> bool:
    """E-postayı gönderir; kota izin vermezse veya gönderilemezse işlemi bozmadan False döner."""
    alicilar = sorted(set(alicilar))
    if not alicilar:
        return False
    if sinir := kota.asilan_sinir(oncelik, len(alicilar)):
        from apps.denetim.kayit import kaydet
        from apps.denetim.models import Eylem

        # Alıcı adresi yazılmaz; konu kişisel veri içermez.
        kaydet(Eylem.EPOSTA_ATLANDI, ayrinti={"konu": konu, "alici_sayisi": len(alicilar), "oncelik": int(oncelik), "sinir": sinir})
        kayitci.warning("E-posta kota nedeniyle gönderilmedi (%s sınırı, öncelik %s): %s", sinir, int(oncelik), konu)
        return False
    yanit = [settings.EPOSTA_YANIT_ADRESI] if settings.EPOSTA_YANIT_ADRESI else None
    try:
        EmailMessage(konu, metin, None, alicilar, reply_to=yanit).send()
    except (smtplib.SMTPException, OSError) as hata:
        # Hata metni alıcı adreslerini içerebilir; kayda yalnızca türü yazılır (PANEL.md §9).
        kayitci.error("E-posta gönderilemedi (%s): %s", type(hata).__name__, konu)
        return False
    kota.say(len(alicilar))
    kota.kredi_azaldiysa_uyar()
    return True


def teknik_epostalari() -> list[str]:
    from apps.accounts.models import Rol, RolAtamasi

    return sorted(set(
        RolAtamasi.objects.etkin().filter(rol=Rol.TEKNIK, kullanici__is_active=True).values_list("kullanici__email", flat=True)
    ))


def davet_baglantisi(token: str) -> str:
    return settings.PANEL_ADRESI + reverse("panel:davet", args=[token])


def davet_epostasi_gonder(davet, token: str) -> bool:
    metin = render_to_string(
        "panel/eposta/davet.txt",
        {"davet": davet, "baglanti": davet_baglantisi(token), "son_gecerlilik": davet.son_gecerlilik},
    )
    return gonder("DİYAK Panel daveti", metin, [davet.eposta], Oncelik.KRITIK)


def sifre_baglantisi_epostasi_gonder(kayit, token: str) -> bool:
    metin = render_to_string(
        "panel/eposta/sifre_belirleme.txt",
        {
            "baglanti": settings.PANEL_ADRESI + reverse("panel:sifre_baglantisi", args=[token]),
            "son_gecerlilik": kayit.son_gecerlilik,
        },
    )
    return gonder("DİYAK Panel: şifre belirleme bağlantısı", metin, [kayit.kullanici.email], Oncelik.KRITIK)


def silme_karari_epostasi_gonder(isteyen, baslik: str, onaylandi: bool) -> None:
    if isteyen is None or not isteyen.is_active:
        return
    metin = render_to_string("panel/eposta/silme_karari.txt", {"baslik": baslik, "onaylandi": onaylandi})
    konu = "silme isteğiniz onaylandı" if onaylandi else "silme isteğiniz reddedildi"
    gonder(f"DİYAK Panel: {konu}", metin, [isteyen.email], Oncelik.BILDIRIM)


def sira_karari_epostasi_gonder(istek) -> None:
    """Sıralama isteği reddedildiğinde isteyene; notun kendisi panelde görünür."""
    if istek.isteyen is None or not istek.isteyen.is_active:
        return
    metin = render_to_string(
        "panel/eposta/sira_reddedildi.txt",
        {"baslik": istek.baslik, "baglanti": settings.PANEL_ADRESI + reverse("panel:kaynak_sira_istegi", args=[istek.pk])},
    )
    gonder("DİYAK Panel: sıralama isteğiniz reddedildi", metin, [istek.isteyen.email], Oncelik.BILDIRIM)
