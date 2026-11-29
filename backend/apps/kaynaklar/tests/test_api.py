"""/api/kaynaklar/ (K-36): yalnızca yayındakiler, sitenin şeması, PDF yalnızca yayındaysa."""

import pytest
from django.urls import reverse

from apps.kaynaklar import servisler
from apps.kaynaklar.models import Tur
from apps.onay import akis

from .yardimci import pdf_dosyasi, veri, yayimla

pytestmark = pytest.mark.django_db
LISTE = reverse("api_kaynaklar")


def test_yalnizca_yayindakiler_site_semasiyla_doner(client, editor, yk):
    arac = yayimla(editor, yk, tur=Tur.ARAC, baslik="Araç", bibtex="")
    yayin = yayimla(editor, yk, baslik="Yayın")
    servisler.kaydet_kaynak(editor, veri(baslik="Taslak"))
    akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri(baslik="Bekleyen")))
    servisler.yayindan_kaldir(yk, yayimla(editor, yk, baslik="Kaldırılan"))

    yanit = client.get(LISTE)
    assert yanit.status_code == 200
    satirlar = yanit.json()
    # Türler sitedeki sırayla: önce Yayın, sonra Araç; sira baştan sona numaralı.
    assert [s["baslik"] for s in satirlar] == ["Yayın", "Araç"]
    assert satirlar[0] == {
        "id": yayin.slug,
        "sira": 1,
        "tur": "Yayın",
        "baslik": "Yayın",
        "alt": yayin.bilgi,
        "baglantilar": [{"ad": "Kod", "url": "https://github.com/ornek/proje"}],
        "bibtex": yayin.bibtex,
    }
    assert satirlar[1]["sira"] == 2 and satirlar[1]["tur"] == "Araç" and "bibtex" not in satirlar[1]
    assert arac.slug == satirlar[1]["id"]


def test_panel_ici_alanlar_donmez(client, editor, yk):
    yayimla(editor, yk)
    satir = client.get(LISTE).json()[0]
    for alan in ("olusturan", "onaylayan", "onay_notu", "durum", "pdf", "olusturma"):
        assert alan not in satir


def test_pdf_baglantisi_basta_ve_indirme_olarak(client, editor, yk):
    k = servisler.kaydet_kaynak(editor, veri(pdf_adi="Makale"), pdf=pdf_dosyasi())
    akis.onayla(yk, akis.onaya_gonder(editor, k))
    satir = client.get(LISTE).json()[0]
    adres = reverse("api_kaynak_pdf", args=[k.slug])
    assert satir["baglantilar"][0] == {"ad": "Makale", "url": f"http://testserver{adres}"}
    yanit = client.get(adres)
    assert yanit.status_code == 200
    assert yanit["Content-Disposition"].startswith("attachment")
    assert yanit["X-Content-Type-Options"] == "nosniff"


def test_yayinda_olmayan_kaynagin_pdfi_verilmez(client, editor, yk):
    k = servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi())
    adres = reverse("api_kaynak_pdf", args=[k.slug])
    assert client.get(adres).status_code == 404
    akis.onayla(yk, akis.onaya_gonder(editor, k))
    assert client.get(adres).status_code == 200
    servisler.yayindan_kaldir(yk, k)
    assert client.get(adres).status_code == 404


def test_aciklama_yalnizca_doluysa_doner(client, editor, yk):
    yayimla(editor, yk, baslik="Açıklamalı", aciklama="Birinci paragraf.\n\nİkinci paragraf.")
    yayimla(editor, yk, baslik="Açıklamasız")
    satirlar = {s["baslik"]: s for s in client.get(LISTE).json()}
    assert satirlar["Açıklamalı"]["aciklama"] == "Birinci paragraf.\n\nİkinci paragraf."
    assert "aciklama" not in satirlar["Açıklamasız"]
