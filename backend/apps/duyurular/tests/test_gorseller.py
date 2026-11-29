"""Duyuru kapak görseli, metin içi görsel ve PDF ekleri (PANEL.md §9, temizle.py)."""

import io

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import Rol
from apps.duyurular import servisler
from apps.duyurular.models import Durum, DuyuruEki, Etiket
from apps.duyurular.temizle import html_temizle
from apps.onay import akis

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF\n"
GORSEL = "/medya/duyurular/gorseller/" + "a" * 32 + ".jpg"


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


def jpeg(exif: bool = False) -> SimpleUploadedFile:
    tampon = io.BytesIO()
    g = Image.new("RGB", (2400, 1200), "white")
    if exif:
        bilgi = g.getexif()
        bilgi[0x010F] = "Sahte Kamera"  # Make
        g.save(tampon, format="JPEG", exif=bilgi)
    else:
        g.save(tampon, format="JPEG")
    return SimpleUploadedFile("kapak.jpg", tampon.getvalue(), content_type="image/jpeg")


def pdf() -> SimpleUploadedFile:
    return SimpleUploadedFile("program.pdf", PDF, content_type="application/pdf")


VERI = {"baslik": "Atölye", "etiket": Etiket.DUYURU, "ozet": "Özet", "govde": "<p>Metin</p>"}


# --- Temizleme -------------------------------------------------------------------


def test_yalnizca_kendi_gorselimiz_kalir():
    temiz = html_temizle(f'<p>a</p><img src="{GORSEL}" alt="Atölye" onerror="x()" width="9">')
    assert temiz == f'<p>a</p><img src="{GORSEL}" alt="Atölye">'


@pytest.mark.parametrize(
    "src",
    [
        "https://izleyici.example/piksel.gif",
        "data:image/png;base64,AAAA",
        "javascript:alert(1)",
        "/medya/ekip/" + "a" * 32 + ".jpg",
        "/medya/duyurular/gorseller/../../gizli.jpg",
        "/medya/duyurular/gorseller/" + "a" * 32 + ".svg",
        "//izleyici.example/medya/duyurular/gorseller/" + "a" * 32 + ".jpg",
    ],
)
def test_dis_veya_baska_yoldaki_gorsel_atilir(src):
    assert "<img" not in html_temizle(f'<p>a</p><img src="{src}" alt="x">')


def test_alt_metni_olmayan_gorsel_onaya_gitmez(editor):
    d = servisler.kaydet_duyuru(editor, {**VERI, "govde": f'<p>a</p><img src="{GORSEL}" alt=" ">'})
    with pytest.raises(ValidationError):
        akis.onaya_gonder(editor, d)
    d = servisler.kaydet_duyuru(editor, {"govde": f'<p>a</p><img src="{GORSEL}" alt="Salon">'}, d)
    akis.onaya_gonder(editor, d)


def test_metin_gorseli_yeniden_kodlanir_ve_temizlemeden_gecer(editor):
    adres = servisler.metin_gorseli_kaydet(editor, jpeg(exif=True))
    assert html_temizle(f'<img src="{adres}" alt="x">') == f'<img src="{adres}" alt="x">'
    from django.core.files.storage import default_storage

    yol = adres.removeprefix("/medya/")
    with default_storage.open(yol) as f, Image.open(f) as g:
        assert g.width == 1200 and not g.getexif()


def test_metin_gorseli_yetkisi(kullanici_yap):
    with pytest.raises(PermissionDenied):
        servisler.metin_gorseli_kaydet(kullanici_yap(Rol.DANISMAN), jpeg())


# --- Kapak -------------------------------------------------------------------------


def test_kapak_islenir_alt_ister_ve_kaldirilir(editor, django_capture_on_commit_callbacks):
    d = servisler.kaydet_duyuru(editor, VERI, kapak=jpeg(exif=True))
    with d.kapak_gorseli.open() as f, Image.open(f) as g:
        assert g.width == 1600 and not g.getexif()
    with pytest.raises(ValidationError):
        akis.onaya_gonder(editor, d)  # kapak var, alt metin yok
    d = servisler.kaydet_duyuru(editor, {"kapak_alt": "Atölyeden bir kare"}, d)
    depo, ad = d.kapak_gorseli.storage, d.kapak_gorseli.name
    with django_capture_on_commit_callbacks(execute=True):
        d = servisler.kaydet_duyuru(editor, {}, d, kapak_kaldir=True)
    assert not d.kapak_gorseli and d.kapak_alt == "" and not depo.exists(ad)


def test_gorsel_olmayan_kapak_reddedilir(editor):
    with pytest.raises(ValidationError):
        servisler.kaydet_duyuru(editor, VERI, kapak=SimpleUploadedFile("x.jpg", b"<svg onload=alert(1)>"))


# --- PDF ekleri ----------------------------------------------------------------------


def test_ek_eklenir_surum_degisir_ve_yalnizca_duzenleyebilen_ekler(editor, yk, kullanici_yap):
    d = servisler.kaydet_duyuru(editor, VERI)
    once = akis.surum(d)
    ek = servisler.ek_ekle(editor, d, pdf(), "Program")
    d.refresh_from_db()
    assert akis.surum(d) != once and ek.ad == "Program"
    with pytest.raises(PermissionDenied):
        servisler.ek_ekle(kullanici_yap(Rol.DANISMAN), d, pdf(), "x")
    akis.onaya_gonder(editor, d)
    with pytest.raises(PermissionDenied):  # onay bekleyen duyuruya ek eklenmez
        servisler.ek_ekle(editor, d, pdf(), "Yeni")
    with pytest.raises(PermissionDenied):
        servisler.ek_sil(editor, ek)


def test_pdf_olmayan_ek_ve_sinir(editor, settings):
    d = servisler.kaydet_duyuru(editor, VERI)
    with pytest.raises(ValidationError):
        servisler.ek_ekle(editor, d, SimpleUploadedFile("x.pdf", b"<html>"), "X")
    with pytest.raises(ValidationError):
        servisler.ek_ekle(editor, d, pdf(), "  ")
    for i in range(servisler.EN_FAZLA_EK):
        servisler.ek_ekle(editor, d, pdf(), f"Ek {i}")
    with pytest.raises(ValidationError):
        servisler.ek_ekle(editor, d, pdf(), "Fazla")


def test_silinen_duyurunun_dosyalari_silinir(editor, baskan, django_capture_on_commit_callbacks):
    d = servisler.kaydet_duyuru(editor, {**VERI, "kapak_alt": "x"}, kapak=jpeg())
    ek = servisler.ek_ekle(editor, d, pdf(), "Program")
    dosyalar = [(d.kapak_gorseli.storage, d.kapak_gorseli.name), (ek.dosya.storage, ek.dosya.name)]
    with django_capture_on_commit_callbacks(execute=True):
        servisler.sil(baskan, d)
    assert not any(depo.exists(ad) for depo, ad in dosyalar)
    assert not DuyuruEki.objects.exists()


# --- API -----------------------------------------------------------------------------------


def test_api_kapak_ekler_ve_tam_gorsel_adresi(client, editor, yk):
    adres = servisler.metin_gorseli_kaydet(editor, jpeg())
    d = servisler.kaydet_duyuru(
        editor, {**VERI, "kapak_alt": "Salon", "govde": f'<p>a</p><img src="{adres}" alt="Salon">'}, kapak=jpeg()
    )
    ek = servisler.ek_ekle(editor, d, pdf(), "Program")
    ek_adresi = reverse("api_duyuru_eki", args=[d.slug, ek.pk])
    assert client.get(ek_adresi).status_code == 404  # taslağın eki herkese açık değil
    akis.onayla(yk, akis.onaya_gonder(editor, d))
    veri = client.get(reverse("api_duyurular")).json()[0]
    assert veri["kapak"] == {"adres": f"http://testserver{d.kapak_gorseli.url}", "alt": "Salon"}
    assert f'src="http://testserver{adres}"' in veri["govde"]
    assert veri["ekler"] == [{"ad": "Program", "adres": f"http://testserver{ek_adresi}"}]
    yanit = client.get(ek_adresi)
    assert yanit.status_code == 200 and yanit["Content-Disposition"].startswith("attachment")
    servisler.yayindan_kaldir(yk, d)
    assert client.get(ek_adresi).status_code == 404
    d.refresh_from_db()
    assert d.durum == Durum.KALDIRILDI
