"""Duyuru kapak görseli, metin içi görsel ve metin içi PDF (PANEL.md §9, temizle.py)."""

import io

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import Rol
from apps.duyurular import servisler
from apps.duyurular.models import Durum, Etiket
from apps.duyurular.temizle import html_temizle
from apps.onay import akis

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF\n"
GORSEL = "/medya/duyurular/gorseller/" + "a" * 32 + ".jpg"
BELGE = "/medya/duyurular/belgeler/" + "b" * 32 + ".pdf"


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


def test_alt_yazili_gorsel_figure_olarak_kalir():
    html = f'<figure><img src="{GORSEL}" alt=""><figcaption>Atölyeden bir kare</figcaption></figure>'
    assert html_temizle(html) == html


def test_gorseli_atilan_figure_alt_yazisiyla_gider():
    html = '<p>a</p><figure><img src="https://izleyici.example/p.gif" alt=""><figcaption>Yazı</figcaption></figure><p>b</p>'
    assert html_temizle(html) == "<p>a</p><p>b</p>"
    assert html_temizle("<figure><figcaption>Yalnız yazı</figcaption></figure>") == ""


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


def test_alt_metni_olmayan_gorsel_ve_kapak_onaya_gidebilir(editor):
    """Alt metin isteğe bağlı (kullanıcı kararı, 2026-11-29)."""
    d = servisler.kaydet_duyuru(editor, {**VERI, "govde": f'<p>a</p><img src="{GORSEL}">'}, kapak=jpeg())
    akis.onaya_gonder(editor, d)


def test_kendi_pdfimize_baglanti_kalir_digerleri_atilir():
    assert html_temizle(f'<p><a href="{BELGE}">Program</a></p>') == f'<p><a href="{BELGE}" rel="noopener noreferrer">Program</a></p>'
    for adres in ("/medya/formlar/ekler/" + "b" * 32 + ".pdf", "/medya/duyurular/belgeler/x.pdf", "/admin/", "javascript:alert(1)"):
        assert "href" not in html_temizle(f'<p><a href="{adres}">x</a></p>'), adres


def test_metin_pdfi_dogrulanir_ve_temizlemeden_gecer(editor, kullanici_yap):
    adres = servisler.metin_belgesi_kaydet(editor, pdf())
    assert f'href="{adres}"' in html_temizle(f'<a href="{adres}">Program</a>')
    with pytest.raises(ValidationError):
        servisler.metin_belgesi_kaydet(editor, SimpleUploadedFile("x.pdf", b"<html>"))
    with pytest.raises(ValidationError):
        servisler.metin_belgesi_kaydet(editor, SimpleUploadedFile("x.pdf", b"%PDF-1.4\n/JavaScript (x)\n%%EOF\n"))
    with pytest.raises(PermissionDenied):
        servisler.metin_belgesi_kaydet(kullanici_yap(Rol.DANISMAN), pdf())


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


def test_kapak_islenir_ve_kaldirilir(editor, django_capture_on_commit_callbacks):
    d = servisler.kaydet_duyuru(editor, VERI, kapak=jpeg(exif=True))
    with d.kapak_gorseli.open() as f, Image.open(f) as g:
        assert g.width == 1600 and not g.getexif()
    d = servisler.kaydet_duyuru(editor, {"kapak_alt": "Atölyeden bir kare"}, d)
    depo, ad = d.kapak_gorseli.storage, d.kapak_gorseli.name
    with django_capture_on_commit_callbacks(execute=True):
        d = servisler.kaydet_duyuru(editor, {}, d, kapak_kaldir=True)
    assert not d.kapak_gorseli and d.kapak_alt == "" and not depo.exists(ad)


def test_gorsel_olmayan_kapak_reddedilir(editor):
    with pytest.raises(ValidationError):
        servisler.kaydet_duyuru(editor, VERI, kapak=SimpleUploadedFile("x.jpg", b"<svg onload=alert(1)>"))


def test_silinen_duyurunun_dosyalari_silinir(editor, baskan, django_capture_on_commit_callbacks):
    d = servisler.kaydet_duyuru(editor, {**VERI, "kapak_alt": "x"}, kapak=jpeg())
    depo, ad = d.kapak_gorseli.storage, d.kapak_gorseli.name
    with django_capture_on_commit_callbacks(execute=True):
        servisler.sil(baskan, d)
    assert not depo.exists(ad)


# --- API -----------------------------------------------------------------------------------


def test_api_kapak_ve_tam_gorsel_ve_pdf_adresi(client, editor, yk):
    gorsel = servisler.metin_gorseli_kaydet(editor, jpeg())
    belge = servisler.metin_belgesi_kaydet(editor, pdf())
    d = servisler.kaydet_duyuru(
        editor,
        {**VERI, "kapak_alt": "Salon", "govde": f'<p><a href="{belge}">Program</a></p><img src="{gorsel}" alt="Salon">'},
        kapak=jpeg(),
    )
    akis.onayla(yk, akis.onaya_gonder(editor, d))
    veri = client.get(reverse("api_duyurular")).json()[0]
    assert veri["kapak"] == {"adres": f"http://testserver{d.kapak_gorseli.url}", "alt_yazi": "Salon"}
    assert f'src="http://testserver{gorsel}"' in veri["govde"]
    assert f'href="http://testserver{belge}"' in veri["govde"]
    assert "ekler" not in veri
    d.refresh_from_db()
    assert d.durum == Durum.YAYINDA
