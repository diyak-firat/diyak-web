"""Duyuru görseli yükleme, kapak ve PDF eki ekranları: yetkisiz erişim ve akış."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.duyurular import servisler
from apps.duyurular.models import Duyuru, DuyuruEki, Etiket
from apps.duyurular.tests.test_gorseller import VERI, jpeg, pdf
from apps.onay import akis

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def taslak(editor):
    d = servisler.kaydet_duyuru(editor, VERI)
    servisler.ek_ekle(editor, d, pdf(), "Program")
    return d


def adresler(d):
    ek = d.ekler.get()
    return {
        "gorsel": ("post", reverse("panel:duyuru_gorsel")),
        "ek_ekle": ("post", reverse("panel:duyuru_ek_ekle", args=[d.pk])),
        "ek_sil": ("post", reverse("panel:duyuru_ek_sil", args=[d.pk, ek.pk])),
        "ek_indir": ("get", reverse("panel:duyuru_ek_indir", args=[d.pk, ek.pk])),
    }


def test_giris_yapmamis_yonlendirilir(client, taslak):
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres)["Location"].startswith(reverse("panel:giris")), ad
    assert DuyuruEki.objects.count() == 1


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_yetkisiz_roller(client, kullanici_yap, tam_giris, taslak, rol):
    tam_giris(kullanici_yap(rol))
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres, {"dosya": jpeg()} if ad == "gorsel" else {}).status_code == 403, ad
    assert DuyuruEki.objects.count() == 1


def test_danisman_eki_indirir_ama_degistiremez(client, kullanici_yap, tam_giris, taslak):
    tam_giris(kullanici_yap(Rol.DANISMAN))
    a = adresler(taslak)
    assert client.get(a["ek_indir"][1]).status_code == 200
    assert client.post(a["gorsel"][1], {"dosya": jpeg()}).status_code == 403
    assert client.post(a["ek_ekle"][1], {"ad": "X", "dosya": pdf()}).status_code == 403
    assert client.post(a["ek_sil"][1]).status_code == 403
    assert DuyuruEki.objects.count() == 1


def test_suresi_dolmus_rol(client, kullanici_yap, tam_giris, taslak):
    gecmis = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.EDITOR, bitis=gecmis, baslangic=gecmis - timedelta(days=30)))
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres).status_code == 403, ad


def test_editor_yayindaki_duyurunun_ekini_degistiremez(client, tam_giris, editor, yk, taslak):
    akis.onayla(yk, akis.onaya_gonder(editor, taslak))
    tam_giris(editor)
    a = adresler(taslak)
    assert client.post(a["ek_ekle"][1], {"ad": "Yeni", "dosya": pdf()}).status_code == 403
    assert client.post(a["ek_sil"][1]).status_code == 403
    assert DuyuruEki.objects.count() == 1


def test_baska_duyurunun_eki_adresle_kullanilamaz(client, tam_giris, editor, taslak):
    baska = servisler.kaydet_duyuru(editor, {**VERI, "baslik": "Başka"})
    ek = taslak.ekler.get()
    tam_giris(editor)
    assert client.post(reverse("panel:duyuru_ek_sil", args=[baska.pk, ek.pk])).status_code == 404
    assert client.get(reverse("panel:duyuru_ek_indir", args=[baska.pk, ek.pk])).status_code == 404


def test_gorsel_yukleme_json_doner(client, tam_giris, editor):
    tam_giris(editor)
    yanit = client.post(reverse("panel:duyuru_gorsel"), {"dosya": jpeg()})
    assert yanit.status_code == 200 and yanit.json()["adres"].startswith("/medya/duyurular/gorseller/")
    hata = client.post(reverse("panel:duyuru_gorsel"), {"dosya": pdf()})
    assert hata.status_code == 400 and "hata" in hata.json()
    assert client.get(reverse("panel:duyuru_gorsel")).status_code == 405


def test_kapak_formdan_yuklenir_ve_onizlemede_gorunur(client, tam_giris, editor):
    tam_giris(editor)
    veri = {"baslik": "Atölye", "etiket": Etiket.DUYURU, "ozet": "Özet", "govde": "<p>x</p>", "islem": "kaydet",
            "kapak_alt": "Atölyeden bir kare", "etkinlik_bicimi": "yuz_yuze"}
    yanit = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": jpeg()})
    d = Duyuru.objects.get()
    assert yanit["Location"] == reverse("panel:duyuru", args=[d.pk]) and d.kapak_gorseli
    sayfa = client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    assert d.kapak_gorseli.url in sayfa and 'alt="Atölyeden bir kare"' in sayfa
    hatali = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": pdf()})
    assert hatali.status_code == 200 and "form-hata" in hatali.content.decode()
    assert Duyuru.objects.count() == 1


def test_ek_ekranindan_eklenir_ve_kaldirilir(client, tam_giris, editor):
    d = servisler.kaydet_duyuru(editor, VERI)
    tam_giris(editor)
    client.post(reverse("panel:duyuru_ek_ekle", args=[d.pk]), {"ad": "Program", "dosya": pdf()})
    ek = d.ekler.get()
    assert "Program" in client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    client.post(reverse("panel:duyuru_ek_sil", args=[d.pk, ek.pk]))
    assert not d.ekler.exists()
