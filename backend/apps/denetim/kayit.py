"""İşlem kaydı yazmak için tek giriş noktası."""

from django.db import models

from .models import Eylem, IslemKaydi

# Sitede görünen içeriği değiştiren işlemler: site yeniden derlenmeli (apps/site_derleme.py, K-39).
SITEYI_DEGISTIREN = frozenset({
    Eylem.ONAYLAMA, Eylem.YAYIMLAMA, Eylem.YAYINDAN_KALDIRMA, Eylem.SILME, Eylem.IPTAL,
    Eylem.SIRALAMA, Eylem.FORM_ACMA, Eylem.FORM_KAPAMA,
})


def kaydet(
    eylem: Eylem,
    kullanici=None,
    nesne: models.Model | None = None,
    ayrinti: dict | None = None,
) -> IslemKaydi:
    """Bir işlemi kaydeder.

    ``ayrinti`` yalnızca kimlikler, roller, tarihler gibi kişisel olmayan bilgiler içerir.
    Anonim kullanıcı (giriş yapmamış) ``None`` olarak kaydedilir.
    """
    if kullanici is not None and not getattr(kullanici, "is_authenticated", False):
        kullanici = None
    if eylem in SITEYI_DEGISTIREN:
        from apps import site_derleme

        site_derleme.iste()
    return IslemKaydi.objects.create(
        kullanici=kullanici,
        eylem=eylem,
        nesne_turu=nesne._meta.label_lower if nesne is not None else "",
        nesne_id=str(nesne.pk) if nesne is not None else "",
        ayrinti=ayrinti or {},
    )
