"""SMTP'ye ulaşılamazsa e-posta yalnızca gitmez; asıl işlem (giriş, davet, şifre) tamamlanır.

Hata kaydına alıcı adresi yazılmaz (PANEL.md §9).
"""

import logging
import smtplib
from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.messages import get_messages
from django.core.mail.backends.base import BaseEmailBackend
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.models import Davet, Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.panel.eposta import gonder
from apps.panel.kota import Oncelik
from conftest import SIFRE

from .yardimci import guncel_kod

pytestmark = pytest.mark.django_db


class BozukSunucu(BaseEmailBackend):
    """Bağlantısı kopan SMTP sunucusu; hata metninde alıcı adresi geçer."""

    def send_messages(self, email_messages):
        raise smtplib.SMTPRecipientsRefused({"ayse@ornek.org": (550, b"reddedildi")})


class UlasilamayanSunucu(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise TimeoutError("zaman aşımı")


@pytest.fixture(autouse=True)
def bozuk_smtp(settings):
    settings.EMAIL_BACKEND = f"{__name__}.BozukSunucu"


def mesajlar(yanit):
    return [str(m) for m in get_messages(yanit.wsgi_request)]


@pytest.mark.parametrize("sunucu", ["BozukSunucu", "UlasilamayanSunucu"])
def test_gonder_hatayi_yutar_ve_adresi_kaydetmez(settings, caplog, sunucu):
    settings.EMAIL_BACKEND = f"{__name__}.{sunucu}"
    with caplog.at_level(logging.ERROR, logger="apps.panel.eposta"):
        assert gonder("DİYAK Panel: deneme", "metin", ["ayse@ornek.org"], Oncelik.KRITIK) is False
    assert "E-posta gönderilemedi" in caplog.text
    assert "ornek.org" not in caplog.text


def test_yeni_cihazdan_giris_eposta_gitmese_de_tamamlanir(client, kullanici_yap):
    editor = kullanici_yap(Rol.EDITOR, email="editor@ornek.org")
    cihaz = TOTPDevice.objects.create(user=editor, name="Telefon", confirmed=True)
    client.post(reverse("panel:giris"), {"username": "editor@ornek.org", "password": SIFRE})
    client.post(reverse("panel:iki_adim"), {"kod": guncel_kod(cihaz)})
    assert client.get(reverse("panel:ana")).status_code == 200
    assert IslemKaydi.objects.filter(eylem=Eylem.YENI_CIHAZ_GIRISI, kullanici=editor).exists()


def test_davet_olusur_ve_eposta_gitmedigi_soylenir(client, tam_giris, baskan, donem_sonu):
    tam_giris(baskan)
    yanit = client.post(
        reverse("panel:kullanici_davet"),
        {"eposta": "yeni@ornek.org", "rol": Rol.EDITOR, "bitis": donem_sonu.isoformat()},
    )
    assert yanit["Location"] == reverse("panel:kullanicilar")
    assert Davet.objects.filter(eposta="yeni@ornek.org").exists()
    assert any("gönderilemedi" in m for m in mesajlar(yanit))


def test_sifre_degisir_eposta_gitmese_de(client, kullanici_yap, tam_giris):
    kisi = kullanici_yap(Rol.EDITOR, email="kisi@ornek.org")
    tam_giris(kisi)
    yeni = "Yepyeni-sifre-2026"
    yanit = client.post(
        reverse("panel:hesabim_sifre"),
        {"old_password": SIFRE, "new_password1": yeni, "new_password2": yeni},
    )
    assert yanit.status_code == 302
    kisi.refresh_from_db()
    assert kisi.check_password(yeni)


def test_sorun_bildirimi_gitmezse_basarili_denmez(client, kullanici_yap, tam_giris):
    kullanici_yap(Rol.TEKNIK, email="teknik@ornek.org")
    editor = kullanici_yap(Rol.EDITOR, email="editor@ornek.org")
    tam_giris(editor)
    yanit = client.post(reverse("panel:sorun_bildir"), {"metin": "Kaydet çalışmıyor."})
    assert yanit.status_code == 200
    assert any("gönderilemedi" in m for m in mesajlar(yanit))
    assert not IslemKaydi.objects.filter(eylem=Eylem.SORUN_BILDIRIMI).exists()


def test_ilk_yonetici_baglantiyi_yine_yazar():
    cikti, hata = StringIO(), StringIO()
    bitis = (timezone.localdate() + timedelta(days=200)).isoformat()
    call_command("ilk_yonetici", "baskan@ornek.org", "--bitis", bitis, stdout=cikti, stderr=hata)
    assert "gönderilemedi" in hata.getvalue()
    assert "/davet/" in cikti.getvalue()
    assert Davet.objects.filter(eposta="baskan@ornek.org").exists()
