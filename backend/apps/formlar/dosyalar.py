"""Form görselleri ve PDF ekleri (PANEL.md §7, K-27, K-30). Yalnızca 2FA ile giriş yapmış editörler yükler.

- Görseller Pillow ile açılıp doğrulanır, döndürme bilgisine göre çevrilir, küçültülür ve JPEG olarak
  **yeniden kodlanır**; EXIF ve dosyaya gizlenmiş ek veri atılır. Her yükleme yeni bir dosyadır.
- PDF yeniden kodlanamaz. Türü içerikten doğrulanır, boyutu sınırlıdır, betik veya gömülü dosya
  içerenler reddedilir; ziyaretçiye yalnızca indirme olarak sunulur.
"""

import io
import re
import uuid

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps, UnidentifiedImageError

EN_FAZLA_BAYT = 10 * 1024 * 1024
EN_FAZLA_PIKSEL = 50_000_000
IZINLI_BICIMLER = {"JPEG", "PNG", "WEBP"}
KAPAK_GENISLIGI = 1600
SORU_GORSELI_GENISLIGI = 1000
SORU_GORSELI_KLASORU = "formlar/gorseller"

# PDF içinde betik, otomatik eylem veya gömülü dosya işaretleri. Sıkıştırılmış nesnelerde
# gizlenmiş olabilecekleri yakalamaz; asıl koruma dosyanın yalnızca indirme olarak sunulmasıdır.
_PDF_YASAK = re.compile(rb"/(JavaScript|JS|Launch|EmbeddedFile|OpenAction|AA|RichMedia|XFA)\b")


def gorsel_isle(dosya, genislik: int) -> ContentFile:
    if dosya.size > EN_FAZLA_BAYT:
        raise ValidationError("Görsel en fazla 10 MB olabilir.")
    try:
        with Image.open(dosya) as goruntu:
            goruntu.verify()
        dosya.seek(0)
        goruntu = Image.open(dosya)
        if goruntu.format not in IZINLI_BICIMLER:
            raise ValidationError("Görsel JPEG, PNG veya WebP olmalı.")
        if goruntu.width * goruntu.height > EN_FAZLA_PIKSEL:
            raise ValidationError("Görsel çok büyük; daha küçük bir görüntü yükleyin.")
        goruntu = ImageOps.exif_transpose(goruntu).convert("RGB")
        if goruntu.width > genislik:
            goruntu = goruntu.resize((genislik, round(goruntu.height * genislik / goruntu.width)), Image.Resampling.LANCZOS)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as hata:
        raise ValidationError("Dosya okunamadı; geçerli bir görsel yükleyin.") from hata
    cikti = io.BytesIO()
    goruntu.save(cikti, format="JPEG", quality=85, optimize=True, progressive=True)
    return ContentFile(cikti.getvalue(), name=f"{uuid.uuid4().hex}.jpg")


def soru_gorseli_kaydet(dosya) -> str:
    """İşlenmiş soru görselini kaydeder; form tanımındaki ``gorsel`` değerini döndürür."""
    icerik = gorsel_isle(dosya, SORU_GORSELI_GENISLIGI)
    return default_storage.save(f"{SORU_GORSELI_KLASORU}/{icerik.name}", icerik)


def pdf_dogrula(dosya) -> ContentFile:
    if dosya.size > EN_FAZLA_BAYT:
        raise ValidationError("PDF en fazla 10 MB olabilir.")
    icerik = dosya.read()
    if not icerik.startswith(b"%PDF-") or b"%%EOF" not in icerik[-2048:]:
        raise ValidationError("Dosya PDF değil.")
    if _PDF_YASAK.search(icerik):
        raise ValidationError("Bu PDF betik, otomatik eylem veya gömülü dosya içeriyor; düz bir PDF olarak yeniden kaydedin.")
    return ContentFile(icerik, name=f"{uuid.uuid4().hex}.pdf")


def ek_yaniti(ek):
    """PDF eki her zaman indirme olarak, görünen adıyla verilir; tarayıcıda açılmaz (K-30)."""
    return pdf_yaniti(ek.dosya, ek.ad, "ek")


def pdf_yaniti(dosya, ad: str, varsayilan: str = "belge"):
    """PDF'i indirme olarak verir (form ekleri, kaynak PDF'leri)."""
    from django.http import FileResponse

    ad = " ".join(ad.replace("/", " ").replace("\\", " ").split())[:150] or varsayilan
    yanit = FileResponse(dosya.open("rb"), as_attachment=True, filename=f"{ad}.pdf", content_type="application/pdf")
    yanit["X-Content-Type-Options"] = "nosniff"
    yanit["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return yanit
