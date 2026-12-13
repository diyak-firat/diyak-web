"""Ortak görsel işleme (apps/gorsel.py): boyut, döndürme, kipler, piksel sınırı ve kilit."""

import io
import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps import gorsel
from apps.gorsel import gorsel_kucult


def dosya(boyut=(1200, 900), bicim="JPEG", kip="RGB", yon=None, **ayar):
    goruntu = Image.new(kip, boyut, 128 if kip in ("L", "P", "1") else (200, 30, 30, 128)[: len(kip)])
    if yon:
        exif = Image.Exif()
        exif[0x0112] = yon
        ayar["exif"] = exif
    tampon = io.BytesIO()
    goruntu.save(tampon, format=bicim, **ayar)
    return SimpleUploadedFile(f"x.{bicim.lower()}", tampon.getvalue())


def ac(icerik):
    return Image.open(io.BytesIO(icerik.read()))


@pytest.mark.parametrize("bicim", ["JPEG", "PNG", "WEBP"])
def test_genislige_kucultulur_oran_korunur(bicim):
    g = ac(gorsel_kucult(dosya((4000, 3000), bicim), genislik=1600))
    assert g.format == "JPEG" and g.size == (1600, 1200)


def test_kucuk_gorsel_buyutulmez():
    assert ac(gorsel_kucult(dosya((800, 600)), genislik=1600)).size == (800, 600)


@pytest.mark.parametrize(
    "boyut, yon, beklenen",
    [
        ((4000, 1000), 6, (1000, 4000)),  # yan yatmış dikey fotoğraf: çevrilince genişlik 1000, küçültülmez
        ((1000, 4000), 6, (1600, 400)),  # çevrilince genişlik 4000 → 1600
        ((4000, 1000), 3, (1600, 400)),  # 180°: boyut değişmez
    ],
)
def test_dondurme_bilgisi_genislige_gore_uygulanir(boyut, yon, beklenen):
    g = ac(gorsel_kucult(dosya(boyut, yon=yon), genislik=1600))
    assert g.size == beklenen and len(g.getexif()) == 0


@pytest.mark.parametrize("yon", [1, 6, 8])
def test_kare_kirpma_her_yonde_800(yon):
    assert ac(gorsel_kucult(dosya((3000, 1200), yon=yon), kare=800)).size == (800, 800)


def test_dikey_fotograf_cevrilir():
    # Üst yarısı kırmızı, alt yarısı mavi 600x1200 dikey görüntü, yan yatmış olarak (yon=6) kaydedilir.
    asil = Image.new("RGB", (600, 1200), (0, 0, 255))
    asil.paste((255, 0, 0), (0, 0, 600, 600))
    yatik = asil.transpose(Image.Transpose.ROTATE_90)  # 1200x600; yon=6 bunu geri çevirir
    exif = Image.Exif()
    exif[0x0112] = 6
    tampon = io.BytesIO()
    yatik.save(tampon, format="JPEG", exif=exif, quality=95)
    g = ac(gorsel_kucult(SimpleUploadedFile("x.jpg", tampon.getvalue()), genislik=1600)).convert("RGB")
    assert g.size == (600, 1200)
    ust, alt = g.getpixel((300, 100)), g.getpixel((300, 1100))
    assert ust[0] > 200 and ust[2] < 60 and alt[2] > 200 and alt[0] < 60


@pytest.mark.parametrize("kip", ["RGBA", "LA", "L", "P", "1"])
def test_her_kip_rgb_jpeg_olur(kip):
    g = ac(gorsel_kucult(dosya((2000, 1000), "PNG", kip), genislik=1600))
    assert g.mode == "RGB" and g.size == (1600, 800)


def test_25_megapikselden_buyuk_reddedilir():
    with pytest.raises(ValidationError, match="25 megapiksel"):
        gorsel_kucult(dosya((5000, 5001), "PNG", "1"), genislik=1600)


def test_buyuk_webp_reddedilir_kucugu_kabul_edilir():
    with pytest.raises(ValidationError, match="JPEG olarak kaydedip"):
        gorsel_kucult(dosya((4000, 3001), "WEBP", lossless=True), genislik=1600)
    assert ac(gorsel_kucult(dosya((4000, 3000), "WEBP"), genislik=1600)).size == (1600, 1200)


def test_24_megapiksel_telefon_fotografi_kabul_edilir():
    # iPhone 24 MP: 5712x4284
    assert ac(gorsel_kucult(dosya((5712, 4284), "PNG", "1"), genislik=1600)).size == (1600, 1200)


def test_ayni_anda_tek_gorsel_islenir(monkeypatch):
    """İkinci iş, birincisi kilidi bırakana kadar bekler."""
    olaylar = []

    def is_(ad):
        with gorsel.tek_seferde():
            olaylar.append(f"{ad} başladı")
            time.sleep(0.2)
            olaylar.append(f"{ad} bitti")

    a = threading.Thread(target=is_, args=("a",))
    a.start()
    time.sleep(0.05)
    b = threading.Thread(target=is_, args=("b",))
    b.start()
    a.join()
    b.join()
    assert olaylar == ["a başladı", "a bitti", "b başladı", "b bitti"]


def test_gorsel_isleme_kilidin_icinde_yapilir(monkeypatch):
    from contextlib import contextmanager

    girisler = []

    @contextmanager
    def kayitli():
        girisler.append(1)
        yield

    monkeypatch.setattr(gorsel, "tek_seferde", kayitli)
    gorsel_kucult(dosya(), genislik=1600)
    assert girisler == [1]
