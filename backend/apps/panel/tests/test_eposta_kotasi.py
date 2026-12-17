"""E-posta kotası (apps/panel/kota.py): sayaç, öncelik eşikleri, kredi uyarıları, ana ekran."""

import smtplib
from datetime import date, timedelta
from io import StringIO

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.panel import kota
from apps.panel.eposta import gonder
from apps.panel.kota import Oncelik
from apps.panel.models import EpostaSayaci
from config.settings.ortam import env_sayi, env_tarih

pytestmark = pytest.mark.django_db


def bugun():
    return timezone.localdate()


def sayac(adet, gun=None):
    EpostaSayaci.objects.update_or_create(tarih=gun or bugun(), defaults={"adet": adet})


def gonderilen():
    return sum(EpostaSayaci.objects.values_list("adet", flat=True))


class BozukSunucu(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise smtplib.SMTPServerDisconnected("koptu")


def test_sinir_yoksa_engellenmez_ama_alici_basina_sayilir(mailoutbox):
    assert gonder("Konu", "metin", ["a@ornek.org", "b@ornek.org", "a@ornek.org"], Oncelik.DUSUK)
    assert mailoutbox[0].to == ["a@ornek.org", "b@ornek.org"]  # aynı adres bir kez
    assert gonderilen() == 2
    assert kota.durum() == []


def test_gonderilemeyen_eposta_sayilmaz(settings):
    settings.EMAIL_BACKEND = f"{__name__}.BozukSunucu"
    assert not gonder("Konu", "metin", ["a@ornek.org"], Oncelik.KRITIK)
    assert gonderilen() == 0


@pytest.mark.parametrize(
    ("kullanilan", "gidenler"),
    [
        (4, {Oncelik.KRITIK, Oncelik.ONEMLI, Oncelik.BILDIRIM, Oncelik.DUSUK}),
        (5, {Oncelik.KRITIK, Oncelik.ONEMLI, Oncelik.BILDIRIM}),  # %50: rol hatırlatması durur
        (7, {Oncelik.KRITIK, Oncelik.ONEMLI}),  # %70: özet ve bildirimler durur
        (9, {Oncelik.KRITIK}),  # %90: sorun bildirimi durur
        (10, set()),  # sınır doldu
    ],
)
def test_oncelik_esikleri(settings, kullanilan, gidenler):
    settings.EPOSTA_GUNLUK_SINIR = 10
    sayac(kullanilan)
    assert {o for o in Oncelik if kota.asilan_sinir(o, 1) is None} == gidenler


def test_cok_alicili_eposta_esigi_tumuyle_asmamali(settings):
    settings.EPOSTA_GUNLUK_SINIR = 10
    sayac(5)
    assert kota.asilan_sinir(Oncelik.BILDIRIM, 2) is None
    assert kota.asilan_sinir(Oncelik.BILDIRIM, 3) == "günlük"


def test_atlanan_eposta_kayda_adressiz_yazilir(settings, mailoutbox):
    settings.EPOSTA_GUNLUK_SINIR = 10
    sayac(7)
    assert not gonder("DİYAK Panel: sizi bekleyen 1 iş", "metin", ["gizli@ornek.org"], Oncelik.BILDIRIM)
    assert mailoutbox == [] and gonderilen() == 7
    kayit = IslemKaydi.objects.get(eylem=Eylem.EPOSTA_ATLANDI)
    assert kayit.ayrinti == {"konu": "DİYAK Panel: sizi bekleyen 1 iş", "alici_sayisi": 1, "oncelik": 3, "sinir": "günlük"}
    assert "gizli" not in str(kayit.ayrinti)
    assert gonder("DİYAK Panel daveti", "metin", ["gizli@ornek.org"], Oncelik.KRITIK)


def test_aylik_sinir_yalnizca_bu_ayi_sayar(settings):
    settings.EPOSTA_AYLIK_SINIR = 100
    sayac(60, date(2026, 12, 31))  # geçen ay
    sayac(30, date(2027, 1, 1))
    sayac(10, date(2027, 1, 15))
    assert [(s["ad"], s["kullanilan"]) for s in kota.sinirlar(date(2027, 1, 15))] == [("aylık", 40)]


def test_kredi_tarihten_beri_gonderilenleri_duser(settings):
    settings.EPOSTA_KREDI = 100
    settings.EPOSTA_KREDI_TARIHI = bugun() - timedelta(days=2)
    sayac(50, bugun() - timedelta(days=3))  # kredi sayılmadan önce
    sayac(20, bugun() - timedelta(days=2))
    sayac(5)
    [kredi] = kota.durum()
    assert (kredi["ad"], kredi["kullanilan"], kredi["kalan"], kredi["yuzde"]) == ("kredi", 25, 75, 25)
    assert not kredi["bildirimler_durdu"]


def test_kredi_azalinca_teknik_sorumluya_bir_kez_uyari(settings, mailoutbox, teknik, kullanici_yap):
    kullanici_yap(Rol.EDITOR, email="editor@ornek.org")
    settings.EPOSTA_KREDI = 100
    settings.EPOSTA_KREDI_TARIHI = bugun()
    sayac(58)
    gonder("Konu", "metin", ["editor@ornek.org"], Oncelik.KRITIK)  # 59
    assert len(mailoutbox) == 1
    gonder("Konu", "metin", ["editor@ornek.org"], Oncelik.KRITIK)  # 60 → uyarı
    assert [m.to for m in mailoutbox[1:]] == [["editor@ornek.org"], ["teknik@ornek.org"]]
    assert "kredi" in mailoutbox[-1].subject and "40 / 100" in mailoutbox[-1].body
    gonder("Konu", "metin", ["editor@ornek.org"], Oncelik.KRITIK)
    assert len(mailoutbox) == 4  # ikinci uyarı yok
    assert IslemKaydi.objects.filter(eylem=Eylem.EPOSTA_KREDI_UYARISI).count() == 1
    # Kredi alınıp tarih güncellenince yeni dönem için yeniden uyarabilir.
    settings.EPOSTA_KREDI_TARIHI = bugun() - timedelta(days=1)
    assert kota.kredi_azaldiysa_uyar()


def test_kredi_hatirlatmasi_gununde_bir_kez(settings, mailoutbox, teknik):
    gun = bugun() + timedelta(days=1)
    settings.EPOSTA_KREDI_HATIRLATMA = gun
    assert not kota.kredi_hatirlatmasi(bugun())
    assert kota.kredi_hatirlatmasi(gun)
    assert mailoutbox[-1].to == ["teknik@ornek.org"] and "kredisi alınmalı" in mailoutbox[-1].subject
    assert not kota.kredi_hatirlatmasi(gun + timedelta(days=1))
    assert len(mailoutbox) == 1


def test_kacirilan_hatirlatma_sonraki_gece_gider(settings, mailoutbox, teknik):
    settings.EPOSTA_KREDI_HATIRLATMA = bugun() - timedelta(days=3)
    assert kota.kredi_hatirlatmasi()


def test_hatirlatma_tanimsizsa_gitmez(mailoutbox, teknik):
    assert not kota.kredi_hatirlatmasi()
    assert mailoutbox == []


def test_gece_gorevleri_hatirlatmayi_calistirir(settings, mailoutbox, teknik):
    settings.EPOSTA_KREDI_HATIRLATMA = bugun()
    cikti = StringIO()
    call_command("gece_gorevleri", stdout=cikti)
    assert "kredi hatırlatması: 1" in cikti.getvalue()
    assert mailoutbox[-1].to == ["teknik@ornek.org"]


def test_ana_ekranda_kota_yalnizca_teknik_sorumluya(settings, client, tam_giris, teknik, kullanici_yap):
    settings.EPOSTA_GUNLUK_SINIR = 100
    settings.EPOSTA_AYLIK_SINIR = 3000
    sayac(72)
    tam_giris(teknik)
    yanit = client.get(reverse("panel:ana"))
    assert [s["ad"] for s in yanit.context["eposta_kotasi"]] == ["günlük", "aylık"]
    sayfa = yanit.content.decode()
    assert "E-posta kotası" in sayfa and "72 / 100" in sayfa and "bildirimler durdu" in sayfa
    for rol in (Rol.YONETIM_KURULU, Rol.EDITOR):
        tam_giris(kullanici_yap(rol))
        yanit = client.get(reverse("panel:ana"))
        assert yanit.context["eposta_kotasi"] is None and "E-posta kotası" not in yanit.content.decode()


def test_ana_ekranda_sinir_yoksa(client, tam_giris, teknik):
    tam_giris(teknik)
    assert "E-posta için sınır tanımlı değil" in client.get(reverse("panel:ana")).content.decode()


def test_ortam_degerleri(monkeypatch):
    monkeypatch.setenv("SAYI", " 100 ")
    monkeypatch.setenv("BOS", "")
    monkeypatch.setenv("TARIH", "2027-03-06")
    assert env_sayi("SAYI") == 100 and env_sayi("BOS") is None and env_sayi("YOK_BOYLE") is None
    assert env_tarih("TARIH").isoformat() == "2027-03-06" and env_tarih("BOS") is None
    for ad, deger, okuyucu in [("SAYI", "yüz", env_sayi), ("SAYI", "-1", env_sayi), ("TARIH", "06.03.2027", env_tarih)]:
        monkeypatch.setenv(ad, deger)
        with pytest.raises(ImproperlyConfigured):
            okuyucu(ad)
