"""Sorun bildir (A6): erişim, e-posta içeriği, sorgunun atılması, yönlendirme güvenliği, sınır."""

from datetime import timedelta

import pytest
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi

pytestmark = pytest.mark.django_db
ADRES = reverse("panel:sorun_bildir")


@pytest.fixture(autouse=True)
def temiz_sayac():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org", first_name="Ayşe", last_name="Yılmaz")


@pytest.fixture
def teknik(kullanici_yap):
    return kullanici_yap(Rol.TEKNIK, email="teknik@ornek.org")


def test_giris_yapmamis_yonlendirilir(client):
    assert client.get(ADRES)["Location"].startswith(reverse("panel:giris"))
    assert client.post(ADRES, {"metin": "x"})["Location"].startswith(reverse("panel:giris"))
    assert not mail.outbox


def test_rolsuz_ve_suresi_dolmus_rol_gonderemez(client, kullanici_yap, tam_giris, teknik):
    gecmis = timezone.localdate() - timedelta(days=1)
    for kisi in (kullanici_yap(None), kullanici_yap(Rol.EDITOR, bitis=gecmis, baslangic=gecmis - timedelta(days=30))):
        tam_giris(kisi)
        assert client.post(ADRES, {"metin": "x"}).status_code == 403
    assert not mail.outbox


@pytest.mark.parametrize("rol", [Rol.EDITOR, Rol.YONETIM_KURULU, Rol.DANISMAN, Rol.TEKNIK])
def test_her_panel_rolu_bildirebilir(client, kullanici_yap, tam_giris, teknik, rol):
    tam_giris(kullanici_yap(rol, "Sayman" if rol == Rol.YONETIM_KURULU else ""))
    assert client.get(ADRES).status_code == 200
    client.post(ADRES, {"metin": "Kaydet çalışmıyor.", "sayfa": "/duyurular/"})
    assert len(mail.outbox) == 1 and "teknik@ornek.org" in mail.outbox[0].to


def test_eposta_icerigi_ve_sorgu_atilir(client, tam_giris, editor, teknik, settings):
    settings.SORUN_BILDIRIM_EPOSTASI = "ortak@ornek.org"
    tam_giris(editor)
    sayfa = client.get(ADRES + "?sayfa=/formlar/5/yanitlar/%3Fara%3DMehmet").content.decode()
    assert 'value="/formlar/5/yanitlar/"' in sayfa and "Mehmet" not in sayfa
    yanit = client.post(ADRES, {"metin": "Tablo açılmıyor.", "sayfa": "/formlar/5/yanitlar/?ara=Mehmet"},
                        HTTP_USER_AGENT="Firefox/140")
    assert yanit["Location"] == "/formlar/5/yanitlar/"
    eposta = mail.outbox[0]
    assert sorted(eposta.to) == ["ortak@ornek.org", "teknik@ornek.org"]
    assert "Ayşe Yılmaz <editor@ornek.org>" in eposta.body and "Tablo açılmıyor." in eposta.body
    assert "/formlar/5/yanitlar/" in eposta.body and "Mehmet" not in eposta.body and "Firefox/140" in eposta.body
    kayit = IslemKaydi.objects.get(eylem=Eylem.SORUN_BILDIRIMI)
    assert kayit.kullanici == editor and kayit.ayrinti == {"sayfa": "/formlar/5/yanitlar/"}  # metin kayda girmez


@pytest.mark.parametrize("sayfa", ["https://kotu.example/", "//kotu.example/x", "/\\kotu.example", "javascript:alert(1)"])
def test_baska_siteye_yonlendirmez(client, tam_giris, editor, teknik, sayfa):
    tam_giris(editor)
    yanit = client.post(ADRES, {"metin": "x", "sayfa": sayfa})
    assert yanit["Location"] == reverse("panel:ana")
    assert "Sayfa: —" in mail.outbox[0].body


def test_teknik_sorumlu_yoksa_soylenir(client, tam_giris, editor):
    tam_giris(editor)
    assert "bildirimi alacak bir teknik sorumlu yok" in client.get(ADRES).content.decode()
    yanit = client.post(ADRES, {"metin": "x"}, follow=True)
    assert "Başkan'a yazın" in yanit.content.decode() and not mail.outbox


def test_saatlik_sinir(client, tam_giris, editor, teknik, settings):
    settings.SORUN_BILDIRIM_SINIRI = 2
    tam_giris(editor)
    for _ in range(3):
        client.post(ADRES, {"metin": "x"})
    assert len(mail.outbox) == 2


def test_bos_metin_gonderilmez(client, tam_giris, editor, teknik):
    tam_giris(editor)
    assert client.post(ADRES, {"metin": "  "}).status_code == 200
    assert not mail.outbox


def test_menude_bulundugu_sayfayla_baglanti(client, tam_giris, editor):
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyurular")).content.decode()
    assert f'href="{ADRES}?sayfa=/duyurular/"' in sayfa
