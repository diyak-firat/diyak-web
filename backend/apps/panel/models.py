"""Panelin kendi kayıtları."""

from django.db import models


class EpostaSayaci(models.Model):
    """Bir günde gönderilen e-posta sayısı, alıcı başına (SMTP sağlayıcısı krediyi alıcı başına düşer).

    Kota denetimi bu sayılarla yapılır (apps/panel/kota.py). Kişisel veri içermez.
    """

    tarih = models.DateField("tarih", unique=True)
    adet = models.PositiveIntegerField("gönderilen", default=0)

    class Meta:
        verbose_name = "e-posta sayacı"
        verbose_name_plural = "e-posta sayaçları"
        ordering = ["-tarih"]

    def __str__(self) -> str:
        return f"{self.tarih:%d.%m.%Y}: {self.adet}"
