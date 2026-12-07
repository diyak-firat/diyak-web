"""Blog yazısı (K-40): sitedeki /blog sayfası. Çoğunlukla bir makalenin teknik özeti; kod bloğu içerebilir.

Duyuruyla aynı onay akışından geçer (apps/onay/akis.py). Gövde her kayıtta ``html_temizle(kod=True)``
ile temizlenir; duyurudan farkı kod bloğu ve satır içi koda izin verilmesidir.
"""

import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models

from apps.duyurular.models import turkce_slug
from apps.duyurular.temizle import html_temizle

KONU_EN_FAZLA = 5
KONU_UZUNLUK = 30
_https = URLValidator(schemes=["https"])


def konulari_duzenle(konular) -> list[str]:
    """Virgülle ayrılmış metni veya listeyi konu listesine çevirir: boşluklar sadeleşir, tekrarlar atılır.

    Aynı konu farklı yazılırsa (``NLP`` / ``nlp``) ilk yazılış kalır.
    """
    if isinstance(konular, str):
        konular = konular.split(",")
    sonuc, gorulen = [], set()
    for konu in konular or []:
        konu = " ".join(str(konu).split())
        if not konu or konu.casefold() in gorulen:
            continue
        if len(konu) > KONU_UZUNLUK:
            raise ValidationError({"konular": f"Konu adı en fazla {KONU_UZUNLUK} karakter olabilir: “{konu[:40]}”."})
        if re.search(r"[<>\"]", konu):
            raise ValidationError({"konular": "Konu adlarında < > \" karakterleri kullanılamaz."})
        gorulen.add(konu.casefold())
        sonuc.append(konu)
    if len(sonuc) > KONU_EN_FAZLA:
        raise ValidationError({"konular": f"En fazla {KONU_EN_FAZLA} konu yazılabilir."})
    return sonuc


def makale_baglantisi_dogrula(adres: str) -> str:
    adres = (adres or "").strip()
    if adres:
        try:
            _https(adres)
        except ValidationError as hata:
            raise ValidationError({"makale_baglanti": "Makale bağlantısı https:// ile başlayan geçerli bir adres olmalı."}) from hata
    return adres


class Durum(models.TextChoices):
    TASLAK = "taslak", "Taslak"
    ONAY_BEKLIYOR = "onay_bekliyor", "Onay bekliyor"
    YAYINDA = "yayinda", "Yayında"
    KALDIRILDI = "kaldirildi", "Yayından kaldırıldı"


class Yazi(models.Model):
    baslik = models.CharField("başlık", max_length=160)
    slug = models.SlugField("adres", max_length=90, unique=True, editable=False)
    ozet = models.CharField("özet", max_length=300)
    govde = models.TextField("metin", blank=True)
    kapak_gorseli = models.FileField("kapak görseli", upload_to="blog/kapak/", blank=True)
    kapak_alt = models.CharField("kapak görselinin alt yazısı", max_length=200, blank=True)
    yazar = models.CharField(
        "yazar", max_length=120, blank=True,
        help_text="Sitede yazının başında görünür. Yalnızca kişinin onayıyla yazılır.",
    )
    konular = models.JSONField("konular", default=list, blank=True)
    # Özetlenen makalenin künyesi; hepsi isteğe bağlı, biri doluysa makale adı zorunlu (eksikler).
    makale_baslik = models.CharField("makalenin adı", max_length=300, blank=True)
    makale_yazarlar = models.CharField("makalenin yazarları", max_length=300, blank=True)
    makale_yer = models.CharField("yayımlandığı yer", max_length=150, blank=True)
    makale_yil = models.PositiveSmallIntegerField("yıl", null=True, blank=True)
    makale_baglanti = models.URLField("makale bağlantısı", max_length=500, blank=True)
    durum = models.CharField("durum", max_length=20, choices=Durum.choices, default=Durum.TASLAK, db_index=True)
    yayin_tarihi = models.DateTimeField("yayın tarihi", null=True, blank=True)
    olusturan = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="hazırlayan"
    )
    onaylayan = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    onay_notu = models.TextField("onay notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    guncelleme = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "blog yazısı"
        verbose_name_plural = "blog yazıları"
        ordering = ["-guncelleme"]

    def __str__(self) -> str:
        return self.baslik

    def save(self, *args, **kwargs):
        self.govde = html_temizle(self.govde, kod=True)
        self.konular = konulari_duzenle(self.konular)
        self.makale_baglanti = makale_baglantisi_dogrula(self.makale_baglanti)
        if not self.slug:
            self.slug = self._benzersiz_slug()
        super().save(*args, **kwargs)

    def _benzersiz_slug(self) -> str:
        temel = turkce_slug(self.baslik, "yazi")
        aday, n = temel, 2
        while Yazi.objects.filter(slug=aday).exclude(pk=self.pk).exists():
            aday, n = f"{temel}-{n}", n + 1
        return aday

    @property
    def makale(self) -> dict | None:
        """Özetlenen makalenin künyesi; makale adı yoksa ``None``."""
        if not self.makale_baslik.strip():
            return None
        return {
            "baslik": self.makale_baslik,
            "yazarlar": self.makale_yazarlar,
            "yer": self.makale_yer,
            "yil": self.makale_yil,
            "baglanti": self.makale_baglanti,
        }

    def eksikler(self) -> list[str]:
        """Onaya gönderilmeden önce tamamlanması gerekenler (boşsa gönderilebilir)."""
        eksik = []
        if not self.baslik.strip():
            eksik.append("Başlık boş.")
        if not self.ozet.strip():
            eksik.append("Özet boş.")
        if not self.govde.strip():
            eksik.append("Metin boş.")
        kunye = (self.makale_yazarlar, self.makale_yer, self.makale_baglanti, self.makale_yil)
        if any(kunye) and not self.makale_baslik.strip():
            eksik.append("Makale künyesinde makalenin adı boş.")
        return eksik

    def onaylaninca(self, simdi) -> None:
        """Onay akışının son adımı: yayımla. İlk yayın tarihi korunur."""
        self.durum = Durum.YAYINDA
        if self.yayin_tarihi is None:
            self.yayin_tarihi = simdi


class IstekDurumu(models.TextChoices):
    BEKLIYOR = "bekliyor", "Bekliyor"
    ONAYLANDI = "onaylandi", "Onaylandı"
    REDDEDILDI = "reddedildi", "Reddedildi"


class SilmeIstegi(models.Model):
    """Editörün silme isteği; Başkan veya Başkan Yardımcısı karar verir (K-32 kuralları)."""

    yazi = models.ForeignKey(Yazi, on_delete=models.CASCADE, related_name="silme_istekleri")
    isteyen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    gerekce = models.TextField("gerekçe", max_length=1000)
    durum = models.CharField(max_length=20, choices=IstekDurumu.choices, default=IstekDurumu.BEKLIYOR)
    karar_veren = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    karar_notu = models.TextField("karar notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    karar_tarihi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "blog silme isteği"
        verbose_name_plural = "blog silme istekleri"
        ordering = ["olusturma"]
        constraints = [
            models.UniqueConstraint(fields=["yazi"], condition=models.Q(durum="bekliyor"), name="blog_tek_bekleyen_silme_istegi")
        ]
