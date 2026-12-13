"""Panelden yüklenen görsellerin ortak işlenmesi (K-27, K-37): ekip fotoğrafı, kapak, metin ve soru görselleri.

Görsel Pillow ile açılıp doğrulanır, küçültülür, telefonun döndürme bilgisine göre çevrilir ve JPEG olarak
**yeniden kodlanır**: EXIF (konum, cihaz bilgisi) ve dosyaya gizlenmiş her türlü ek veri atılır. Her yükleme
yeni bir dosyadır; var olan dosyanın üzerine yazılmaz.

Bellek (sunucu 2 GB, K-19): Açılmış bir görsel piksel başına 3–4 bayt tutar ve dosya boyutundan bağımsızdır
(3,8 MB'lık 49 MP bir WebP, eski kodda 949 MB kullandı). Üç önlem birlikte uygulanır:
- Piksel sınırı 25 MP (WebP'de 12 MP): telefonların 24 MP'lik fotoğrafları geçer.
- JPEG baştan küçültülerek açılır (``draft``); küçültme ve kırpma, ara kopya üretmeden tek adımda yapılır,
  döndürme ve renk dönüşümü küçük görsele uygulanır.
- Sunucuda aynı anda tek görsel işlenir (dosya kilidi; gunicorn worker'ları arasında da geçerlidir).
  İşlem bir saniyeden kısa sürer; aynı anda yüklenen ikinci görsel o kadar bekler.
"""

import fcntl
import io
import os
import tempfile
import uuid
from contextlib import contextmanager

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, UnidentifiedImageError

EN_FAZLA_BAYT = 10 * 1024 * 1024
EN_FAZLA_PIKSEL = 25_000_000  # sıkıştırma bombasına ve bellek taşmasına karşı
# Pillow'un WebP çözücüsü açarken görüntüyü birkaç kez kopyalar (24 MP → ~370 MB); telefonlar WebP üretmez.
EN_FAZLA_PIKSEL_WEBP = 12_000_000
IZINLI_BICIMLER = {"JPEG", "PNG", "WEBP"}
KILIT_DOSYASI = os.path.join(tempfile.gettempdir(), "diyak-gorsel.kilit")

# EXIF Orientation → uygulanacak çevirme (ImageOps.exif_transpose ile aynı tablo)
_CEVIRME = {
    2: Image.Transpose.FLIP_LEFT_RIGHT,
    3: Image.Transpose.ROTATE_180,
    4: Image.Transpose.FLIP_TOP_BOTTOM,
    5: Image.Transpose.TRANSPOSE,
    6: Image.Transpose.ROTATE_270,
    7: Image.Transpose.TRANSVERSE,
    8: Image.Transpose.ROTATE_90,
}
_YAN_DONEN = {5, 6, 7, 8}  # genişlik ile yükseklik yer değiştirir


@contextmanager
def tek_seferde():
    """Sunucuda aynı anda tek görsel işlensin. Süreç ölürse çekirdek kilidi kendiliğinden bırakır."""
    with open(KILIT_DOSYASI, "a") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(kilit, fcntl.LOCK_UN)


def gorsel_kucult(dosya, *, kare: int | None = None, genislik: int | None = None, ad: str = "görsel") -> ContentFile:
    """Görseli doğrular ve küçültülmüş JPEG olarak döndürür.

    ``kare``: ortadan kare kırpılır, kenar bu boyuta getirilir (ekip fotoğrafı).
    ``genislik``: (çevrildikten sonraki) genişlik bundan büyükse oranı korunarak küçültülür; büyütülmez.
    """
    if dosya.size > EN_FAZLA_BAYT:
        raise ValidationError(f"{ad.capitalize()} en fazla 10 MB olabilir.")
    try:
        with tek_seferde():
            with Image.open(dosya) as goruntu:
                goruntu.verify()
            dosya.seek(0)
            with Image.open(dosya) as goruntu:
                if goruntu.format not in IZINLI_BICIMLER:
                    raise ValidationError(f"{ad.capitalize()} JPEG, PNG veya WebP olmalı.")
                piksel = goruntu.width * goruntu.height
                if goruntu.format == "WEBP" and piksel > EN_FAZLA_PIKSEL_WEBP:
                    raise ValidationError(
                        f"{ad.capitalize()} WebP olarak çok büyük (en fazla 12 megapiksel); JPEG olarak kaydedip yükleyin."
                    )
                if piksel > EN_FAZLA_PIKSEL:
                    raise ValidationError(
                        f"{ad.capitalize()} çok büyük (en fazla 25 megapiksel); daha küçük bir görüntü yükleyin."
                    )
                cikti = io.BytesIO()
                # Küçültme gerekmeyen görsel tembel açılmış olabilir: dosya kapanmadan kaydedilir.
                _kucult(goruntu, kare, genislik).save(cikti, format="JPEG", quality=85, optimize=True, progressive=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as hata:
        raise ValidationError(f"Dosya okunamadı; geçerli bir {ad} yükleyin.") from hata
    return ContentFile(cikti.getvalue(), name=f"{uuid.uuid4().hex}.jpg")


def _kucult(goruntu: Image.Image, kare: int | None, genislik: int | None) -> Image.Image:
    yon = goruntu.getexif().get(0x0112, 1)
    yan = yon in _YAN_DONEN
    hedef = kare or genislik
    if goruntu.format == "JPEG" and hedef:
        # Çözücü 1/2, 1/4 veya 1/8 ölçekte açar; iki kenar da hedeften küçük kalmaz (dönse bile yeter).
        goruntu.draft("RGB", (hedef, hedef))
    if goruntu.mode not in ("RGB", "RGBA", "L", "LA"):
        goruntu = goruntu.convert("RGB")  # palet, 1 bit, 16 bit vb. (küçültme bu kiplerde kaliteli olmaz)

    g, y = goruntu.size
    if kare:
        kenar = min(g, y)
        kutu = ((g - kenar) / 2, (y - kenar) / 2, (g + kenar) / 2, (y + kenar) / 2)
        goruntu = goruntu.resize((kare, kare), Image.Resampling.LANCZOS, box=kutu, reducing_gap=2.0)
    else:
        son_genislik = y if yan else g
        if genislik and son_genislik > genislik:
            oran = genislik / son_genislik
            goruntu = goruntu.resize((round(g * oran), round(y * oran)), Image.Resampling.LANCZOS, reducing_gap=2.0)
    if yon in _CEVIRME:
        goruntu = goruntu.transpose(_CEVIRME[yon])
    return goruntu if goruntu.mode == "RGB" else goruntu.convert("RGB")
