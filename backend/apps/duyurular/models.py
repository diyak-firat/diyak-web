"""Duyuru (PANEL.md §6). Sitedeki gündem gönderisinin karşılığıdır.

Gövde her kayıtta ``html_temizle`` ile temizlenir; hangi yoldan gelirse gelsin (panel, Admin,
aktarım komutu) temizlenmemiş HTML veritabanına girmez.
"""

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from .temizle import altsiz_gorsel_var_mi, html_temizle

_TURKCE = str.maketrans({"ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i", "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u", "â": "a", "î": "i", "û": "u"})


def turkce_slug(metin: str, varsayilan: str = "duyuru") -> str:
    return slugify(metin.translate(_TURKCE))[:80].strip("-") or varsayilan


class Etiket(models.TextChoices):
    ETKINLIK = "etkinlik", "Etkinlik"
    DUYURU = "duyuru", "Duyuru"
    CAGRI = "cagri", "Çağrı"
    YAYIN = "yayin", "Yayın"


class Durum(models.TextChoices):
    TASLAK = "taslak", "Taslak"
    ONAY_BEKLIYOR = "onay_bekliyor", "Onay bekliyor"
    YAYINDA = "yayinda", "Yayında"
    KALDIRILDI = "kaldirildi", "Yayından kaldırıldı"
    IPTAL = "iptal", "İptal edildi"


class Duyuru(models.Model):
    baslik = models.CharField("başlık", max_length=140)
    slug = models.SlugField("adres", max_length=90, unique=True, editable=False)
    etiket = models.CharField("etiket", max_length=20, choices=Etiket.choices, default=Etiket.DUYURU)
    ozet = models.CharField("özet", max_length=300)
    govde = models.TextField("metin", blank=True)
    kapak_gorseli = models.FileField("kapak görseli", upload_to="duyurular/kapak/", blank=True)
    kapak_alt = models.CharField(
        "kapak görselinin açıklaması", max_length=200, blank=True,
        help_text="Görseli göremeyenler için bir cümle (ekran okuyucu). Kapak görseli varsa zorunlu.",
    )
    etkinlik = models.ForeignKey(
        "etkinlikler.Etkinlik",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="duyurular",
        verbose_name="bağlı etkinlik",
    )
    durum = models.CharField("durum", max_length=20, choices=Durum.choices, default=Durum.TASLAK, db_index=True)
    yayin_tarihi = models.DateTimeField("yayın tarihi", null=True, blank=True)
    olusturan = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="hazırlayan"
    )
    onaylayan = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    onay_notu = models.TextField("onay notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    guncelleme = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "duyuru"
        verbose_name_plural = "duyurular"
        ordering = ["-guncelleme"]

    def __str__(self) -> str:
        return self.baslik

    def save(self, *args, **kwargs):
        self.govde = html_temizle(self.govde)
        if not self.slug:
            self.slug = self._benzersiz_slug()
        super().save(*args, **kwargs)

    def _benzersiz_slug(self) -> str:
        temel = turkce_slug(self.baslik)
        aday, n = temel, 2
        while Duyuru.objects.filter(slug=aday).exclude(pk=self.pk).exists():
            aday, n = f"{temel}-{n}", n + 1
        return aday

    def eksikler(self) -> list[str]:
        """Onaya gönderilmeden önce tamamlanması gerekenler (boşsa gönderilebilir)."""
        eksik = []
        if not self.baslik.strip():
            eksik.append("Başlık boş.")
        if not self.ozet.strip():
            eksik.append("Özet boş.")
        if not self.govde.strip():
            eksik.append("Metin boş.")
        if self.kapak_gorseli and not self.kapak_alt.strip():
            eksik.append("Kapak görselinin açıklaması (alt metin) boş.")
        if altsiz_gorsel_var_mi(self.govde):
            eksik.append("Metindeki her görselin bir açıklaması (alt metin) olmalı.")
        if self.etiket == Etiket.ETKINLIK and self.etkinlik_id is None:
            eksik.append("Etkinlik etiketli duyurunun etkinlik zamanı ve yeri girilmeli.")
        return eksik

    def onaylaninca(self, simdi) -> None:
        """Onay akışının son adımı: yayımla. İlk yayın tarihi korunur."""
        self.durum = Durum.YAYINDA
        if self.yayin_tarihi is None:
            self.yayin_tarihi = simdi


class DuyuruEki(models.Model):
    """Duyuruya eklenen PDF (ör. program, afiş). Yalnızca editör yükler; ziyaretçiye indirme olarak
    sunulur ve yalnızca duyuru yayındayken herkese açıktır."""

    duyuru = models.ForeignKey(Duyuru, on_delete=models.CASCADE, related_name="ekler")
    ad = models.CharField("görünen ad", max_length=150)
    dosya = models.FileField("dosya", upload_to="duyurular/ekler/")
    sira = models.PositiveSmallIntegerField(default=0)
    olusturma = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "duyuru eki"
        verbose_name_plural = "duyuru ekleri"
        ordering = ["sira", "pk"]

    def __str__(self) -> str:
        return self.ad


class SilmeIstegiDurumu(models.TextChoices):
    BEKLIYOR = "bekliyor", "Bekliyor"
    ONAYLANDI = "onaylandi", "Onaylandı"
    REDDEDILDI = "reddedildi", "Reddedildi"


class SilmeIstegi(models.Model):
    """Editörün silme isteği; Başkan veya Başkan Yardımcısı onaylar (K-32).

    Duyuru silinince istek de silinir; kim istedi, kim onayladı işlem kaydında kalır.
    """

    duyuru = models.ForeignKey(Duyuru, on_delete=models.CASCADE, related_name="silme_istekleri")
    isteyen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    gerekce = models.TextField("gerekçe", max_length=1000)
    durum = models.CharField(max_length=20, choices=SilmeIstegiDurumu.choices, default=SilmeIstegiDurumu.BEKLIYOR)
    karar_veren = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    karar_notu = models.TextField("karar notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    karar_tarihi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "silme isteği"
        verbose_name_plural = "silme istekleri"
        ordering = ["olusturma"]
        constraints = [
            models.UniqueConstraint(
                fields=["duyuru"], condition=models.Q(durum="bekliyor"), name="duyuru_tek_bekleyen_silme_istegi"
            )
        ]
