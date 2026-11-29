"""Kaynak testleri için ortak yardımcılar. Yalnızca sahte veri kullanılır."""

from django.core.files.uploadedfile import SimpleUploadedFile

from apps.kaynaklar import servisler
from apps.kaynaklar.models import Tur
from apps.onay import akis

PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF\n"


def pdf_dosyasi(icerik: bytes = PDF, ad: str = "makale.pdf") -> SimpleUploadedFile:
    return SimpleUploadedFile(ad, icerik, content_type="application/pdf")


def veri(**alanlar) -> dict:
    return {
        "tur": Tur.YAYIN,
        "baslik": "Türkçe Haber Metinlerinde Varlık Tanıma",
        "bilgi": "Ayşe Yılmaz, Mehmet Demir · [Konferans], 2026",
        "baglantilar": [{"ad": "Kod", "url": "https://github.com/ornek/proje"}],
        "bibtex": "@inproceedings{ornek2026,\n  title = {Örnek}\n}",
        **alanlar,
    }


def yayimla(hazirlayan, yk, **alanlar):
    k = servisler.kaydet_kaynak(hazirlayan, veri(**alanlar))
    return akis.onayla(yk, akis.onaya_gonder(hazirlayan, k))
