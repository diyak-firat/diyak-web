"""Ekip fotoğrafı işleme (PANEL.md §9, K-27).

Fotoğraf ortadan kare kırpılır, 800×800'e küçültülür ve JPEG olarak yeniden kodlanır (EXIF silinir).
Doğrulama, bellek sınırları ve yeniden kodlama ortak modülde: ``apps/gorsel.py``. Kaydedilen her
fotoğraf yeni bir dosyadır (onaylı sürüm eski fotoğrafı göstermeye devam edebilsin diye).
"""

from django.core.files.base import ContentFile

from apps.gorsel import gorsel_kucult

BOYUT = 800


def foto_isle(dosya) -> ContentFile:
    return gorsel_kucult(dosya, kare=BOYUT, ad="fotoğraf")
