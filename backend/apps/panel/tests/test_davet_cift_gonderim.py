"""Davet formunun iki kez gönderilmesi ve kayıtlarda davet anahtarının gizlenmesi."""

import logging
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts import servisler
from apps.accounts.models import Rol
from config.kayit import GizliYolSuzgeci, GunicornKayitci, gizle

pytestmark = pytest.mark.django_db

SIFRE = "uzun-ve-ozgun-bir-sifre-2026"


def _davet(kurucu):
    return servisler.davet_olustur(kurucu, "ayse@ornek.org", Rol.YONETIM_KURULU, timezone.localdate() + timedelta(days=200))


def test_ikinci_gonderim_hesabi_acilmis_kisiyi_girise_yonlendirir(client, baskan):
    _, token = _davet(baskan)
    client.get(reverse("panel:davet", args=[token]))
    eski_oturum = client.cookies["sessionid"].value
    veri = {"ad": "Ayşe", "soyad": "Yılmaz", "sifre1": SIFRE, "sifre2": SIFRE}

    ilk = client.post(reverse("panel:davet_kabul"), veri)
    assert ilk.status_code == 302 and ilk.url == reverse("panel:kurulum")

    # Tarayıcı ilk yanıtı beklemeden aynı (eski) oturumla yeniden gönderir.
    client.cookies["sessionid"] = eski_oturum
    ikinci = client.post(reverse("panel:davet_kabul"), veri)
    assert ikinci.status_code == 404
    icerik = ikinci.content.decode()
    assert "Şifrenizi az önce belirlediyseniz hesabınız açılmıştır" in icerik
    assert reverse("panel:giris") in icerik


def test_giris_sayfalari_tek_gonderim_betigini_yukler(client):
    assert "panel/tek_gonderim.js" in client.get(reverse("panel:giris")).content.decode()


def test_davet_anahtari_gizlenir():
    assert gizle("GET /davet/abcDEF_123-x/ HTTP/1.1") == "GET /davet/***/ HTTP/1.1"
    assert gizle("/davet/") == "/davet/"
    assert gizle("/kayit/uyelik-kaydi/") == "/kayit/uyelik-kaydi/"


def test_django_uyarisinda_anahtar_gizlenir():
    kayit = logging.LogRecord("django.request", logging.WARNING, __file__, 1, "Not Found: %s", ("/davet/gizli123/",), None)
    assert GizliYolSuzgeci().filter(kayit)
    assert kayit.getMessage() == "Not Found: /davet/***/"


def test_gunicorn_istek_kaydinda_anahtar_gizlenir():
    from types import SimpleNamespace

    from gunicorn.config import Config

    kayitci = GunicornKayitci(Config())
    yanit = SimpleNamespace(status="404 Not Found", sent=10, headers=[])
    ortam = {"REQUEST_METHOD": "GET", "RAW_URI": "/davet/gizli123/", "SERVER_PROTOCOL": "HTTP/1.1",
             "PATH_INFO": "/davet/gizli123/", "HTTP_REFERER": "https://panel.ornek.org/davet/gizli123/"}
    atomlar = kayitci.atoms(yanit, SimpleNamespace(headers=[]), ortam, timedelta(seconds=0))
    assert "gizli123" not in atomlar["r"] + atomlar["U"] + atomlar["f"]
