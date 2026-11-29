"""Kaynaklar (PANEL.md §6, K-36): sitedeki /kaynaklar sayfasının satırları.

Kaynak duyuruyla aynı onay akışından geçer (apps/onay/akis.py). Sıra yalnızca yayındaki kaynaklar
için anlamlıdır; editör sırayı ``SiraIstegi`` ile önerir, Yönetim Kurulu onaylar.
"""

from django.conf import settings
from django.db import models
from django.db.models import Max

from apps.duyurular.models import turkce_slug

from .dogrula import aciklama_dogrula, baglantilari_dogrula, bibtex_dogrula


class Tur(models.TextChoices):
    # Sitedeki adlarla aynı (frontend/src/lib/kaynakTurleri.ts); sıra da sitedeki bölüm sırasıdır.
    YAYIN = "yayin", "Yayın"
    VERI_KUMESI = "veri_kumesi", "Veri kümesi"
    ARAC = "arac", "Araç"


TUR_BASLIKLARI = {Tur.YAYIN: "Yayınlar", Tur.VERI_KUMESI: "Veri kümeleri", Tur.ARAC: "Araçlar"}


class Durum(models.TextChoices):
    TASLAK = "taslak", "Taslak"
    ONAY_BEKLIYOR = "onay_bekliyor", "Onay bekliyor"
    YAYINDA = "yayinda", "Yayında"
    KALDIRILDI = "kaldirildi", "Yayından kaldırıldı"


class Kaynak(models.Model):
    tur = models.CharField("tür", max_length=20, choices=Tur.choices, default=Tur.YAYIN)
    baslik = models.CharField("başlık", max_length=200)
    slug = models.SlugField("adres", max_length=90, unique=True, editable=False)
    bilgi = models.CharField("bilgi satırı", max_length=300, blank=True)
    aciklama = models.TextField(
        "açıklama", blank=True, help_text="Birkaç cümlelik özet; yalnızca /kaynaklar sayfasında görünür, ana sayfada görünmez."
    )
    baglantilar = models.JSONField("bağlantılar", default=list, blank=True)
    pdf = models.FileField("PDF", upload_to="kaynaklar/belgeler/", blank=True)
    pdf_adi = models.CharField("PDF bağlantısının adı", max_length=40, blank=True, default="PDF")
    bibtex = models.TextField("BibTeX", blank=True)
    sira = models.PositiveIntegerField("sıra", default=0)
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
        verbose_name = "kaynak"
        verbose_name_plural = "kaynaklar"
        ordering = ["tur", "sira", "pk"]

    def __str__(self) -> str:
        return self.baslik

    def save(self, *args, **kwargs):
        self.baglantilar = baglantilari_dogrula(self.baglantilar)
        self.bibtex = bibtex_dogrula(self.bibtex)
        self.aciklama = aciklama_dogrula(self.aciklama)
        self.pdf_adi = (self.pdf_adi or "").strip() or "PDF"
        if not self.slug:
            self.slug = self._benzersiz_slug()
        super().save(*args, **kwargs)

    def _benzersiz_slug(self) -> str:
        temel = turkce_slug(self.baslik, "kaynak")
        aday, n = temel, 2
        while Kaynak.objects.filter(slug=aday).exclude(pk=self.pk).exists():
            aday, n = f"{temel}-{n}", n + 1
        return aday

    def eksikler(self) -> list[str]:
        eksik = []
        if not self.baslik.strip():
            eksik.append("Başlık boş.")
        if not self.bilgi.strip():
            eksik.append("Bilgi satırı boş.")
        return eksik

    def onaylaninca(self, simdi) -> None:
        """Onay akışının son adımı: yayımla ve türün sonuna ekle."""
        self.durum = Durum.YAYINDA
        self.sira = sonraki_sira(self.tur, haric=self.pk)
        if self.yayin_tarihi is None:
            self.yayin_tarihi = simdi


def sonraki_sira(tur: str, haric=None) -> int:
    sorgu = Kaynak.objects.filter(tur=tur, durum=Durum.YAYINDA)
    if haric is not None:
        sorgu = sorgu.exclude(pk=haric)
    return (sorgu.aggregate(m=Max("sira"))["m"] or 0) + 1


class IstekDurumu(models.TextChoices):
    BEKLIYOR = "bekliyor", "Bekliyor"
    ONAYLANDI = "onaylandi", "Onaylandı"
    REDDEDILDI = "reddedildi", "Reddedildi"
    GECERSIZ = "gecersiz", "Geçersiz (liste değişti)"


class SiraIstegi(models.Model):
    """Editörün sıralama isteği. ``eski`` istek anındaki yayındaki sırayı tutar; onay anında liste
    hâlâ buysa ``yeni`` uygulanır, değilse istek geçersiz olur (okunmamış sıra onaylanmaz)."""

    tur = models.CharField("tür", max_length=20, choices=Tur.choices)
    eski = models.JSONField("istek anındaki sıra")
    yeni = models.JSONField("önerilen sıra")
    isteyen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    durum = models.CharField(max_length=20, choices=IstekDurumu.choices, default=IstekDurumu.BEKLIYOR)
    karar_veren = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    karar_notu = models.TextField("karar notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    karar_tarihi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "sıralama isteği"
        verbose_name_plural = "sıralama istekleri"
        ordering = ["-olusturma"]
        constraints = [
            models.UniqueConstraint(fields=["tur"], condition=models.Q(durum="bekliyor"), name="kaynak_tek_bekleyen_sira_istegi")
        ]

    def __str__(self) -> str:
        return f"{self.get_tur_display()} sırası"

    @property
    def olusturan(self):
        """Düzeltme e-postası (panel/eposta.py) isteyeni ``olusturan`` olarak arar."""
        return self.isteyen

    @property
    def baslik(self) -> str:
        return f"{TUR_BASLIKLARI[self.tur]} sırası"


class SilmeIstegi(models.Model):
    """Editörün silme isteği; Başkan veya Başkan Yardımcısı karar verir (K-32, K-36)."""

    kaynak = models.ForeignKey(Kaynak, on_delete=models.CASCADE, related_name="silme_istekleri")
    isteyen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    gerekce = models.TextField("gerekçe", max_length=1000)
    durum = models.CharField(max_length=20, choices=IstekDurumu.choices, default=IstekDurumu.BEKLIYOR)
    karar_veren = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    karar_notu = models.TextField("karar notu", blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)
    karar_tarihi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "kaynak silme isteği"
        verbose_name_plural = "kaynak silme istekleri"
        ordering = ["olusturma"]
        constraints = [
            models.UniqueConstraint(fields=["kaynak"], condition=models.Q(durum="bekliyor"), name="kaynak_tek_bekleyen_silme_istegi")
        ]
