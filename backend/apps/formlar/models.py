"""Formlar (PANEL.md §6, §7; K-29, K-30).

- ``AydinlatmaMetni`` sürümlüdür. Bir yanıt hangi metne onay verdiyse o kayıtlıdır; yanıt almış
  metnin içeriği ve saklama süresi değiştirilemez, yeni sürüm açılır.
- ``Form.alanlar`` her kayıtta ``sema.tanim_dogrula`` ile denetlenir. Yanıt gelmiş formda var olan
  alanlar silinemez ve türü değişemez (``sema.degisiklik_dogrula``).
- ``Yanit`` kişisel veri taşır. Form tek yanıt kabul ediyorsa aynı tekil değerle ikinci yanıt
  veritabanında reddedilir (``tekil_kilit``); varsayılan, birden çok yanıt kabul etmektir (K-33).
"""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.duyurular.models import turkce_slug

from . import sema


class AydinlatmaMetni(models.Model):
    baslik = models.CharField("başlık", max_length=200)
    metin = models.TextField("metin", help_text="Düz metin; boş satırlar paragraf olur.")
    surum = models.PositiveIntegerField("sürüm", unique=True)
    yururluk_tarihi = models.DateField("yürürlük tarihi")
    kaynak_adresi = models.URLField(
        "resmî metnin adresi", max_length=500, blank=True,
        help_text="İsteğe bağlı. Ör. üniversitenin açık rıza sistemindeki metin.",
    )
    saklama_gun = models.PositiveIntegerField(
        "saklama süresi (gün)", validators=[MinValueValidator(1)],
        help_text="Bu metinle toplanan yanıtlar en fazla bu kadar saklanır.",
    )
    olusturma = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "aydınlatma metni"
        verbose_name_plural = "aydınlatma metinleri"
        ordering = ["-surum"]

    def __str__(self) -> str:
        return f"{self.baslik} (sürüm {self.surum})"

    def kullanildi_mi(self) -> bool:
        return self.pk is not None and Yanit.objects.filter(aydinlatma_surumu=self).exists()

    def save(self, *args, **kwargs):
        if self.kullanildi_mi():
            eski = AydinlatmaMetni.objects.get(pk=self.pk)
            if (eski.baslik, eski.metin, eski.saklama_gun) != (self.baslik, self.metin, self.saklama_gun):
                raise ValidationError("Bu metne onay veren yanıtlar var; değiştirmek yerine yeni sürüm açın.")
        super().save(*args, **kwargs)

    @classmethod
    def guncel(cls):
        """Bugün yürürlükte olan en yeni sürüm."""
        return cls.objects.filter(yururluk_tarihi__lte=timezone.localdate()).order_by("-surum").first()


class FormDurumu(models.TextChoices):
    TASLAK = "taslak", "Taslak"
    ONAY_BEKLIYOR = "onay_bekliyor", "Onay bekliyor"
    ACIK = "acik", "Açık"
    KAPALI = "kapali", "Kapalı"
    ARSIV = "arsiv", "Arşiv"


class KayitUsulu(models.TextChoices):
    ILK_GELEN = "ilk_gelen", "İlk gelen (kontenjan dolunca yedek liste)"
    BASVURU = "basvuru", "Başvuru (kapanıştan sonra seçim)"


class Form(models.Model):
    etkinlik = models.ForeignKey(
        "etkinlikler.Etkinlik", on_delete=models.PROTECT, null=True, blank=True,
        related_name="formlar", verbose_name="etkinlik",
    )
    baslik = models.CharField("başlık", max_length=200)
    aciklama = models.TextField("açıklama", max_length=2000, blank=True, help_text="Düz metin.")
    slug = models.SlugField("adres", max_length=90, unique=True, editable=False)
    durum = models.CharField("durum", max_length=20, choices=FormDurumu.choices, default=FormDurumu.TASLAK, db_index=True)
    acilis = models.DateTimeField("açılış", null=True, blank=True, help_text="Boşsa onaylanınca açılır.")
    kapanis = models.DateTimeField("kapanış", null=True, blank=True)
    kontenjan = models.PositiveIntegerField("kontenjan", null=True, blank=True, validators=[MinValueValidator(1)])
    kayit_usulu = models.CharField("kayıt usulü", max_length=20, choices=KayitUsulu.choices, default=KayitUsulu.ILK_GELEN)
    kapak_gorseli = models.FileField("kapak görseli", upload_to="formlar/kapak/", blank=True)
    alanlar = models.JSONField("alanlar", default=sema.varsayilan_tanim)
    tekil_alan = models.CharField("tekil alan", max_length=20, blank=True, default=sema.VARSAYILAN_TEKIL_ALAN)
    coklu_yanit = models.BooleanField(
        "aynı kişiden birden çok yanıt kabul et", default=True,
        help_text="Açıkken kişi yanlış doldurduğu formu yeniden gönderebilir; kontenjanda en son yanıtı sayılır. "
        "Kapalıyken tekil alandaki aynı değerle ikinci yanıt reddedilir.",
    )
    aydinlatma_metni = models.ForeignKey(
        AydinlatmaMetni, on_delete=models.PROTECT, related_name="formlar", verbose_name="aydınlatma metni"
    )
    tesekkur_mesaji = models.CharField(
        "kayıt sonrası mesaj", max_length=300, blank=True,
        help_text="Gönderimden sonra gösterilir, ör. “Üyelik kaydınızı yaptınız!”. Boşsa “Kaydınız alındı.”",
    )
    tesekkur_baglantisi = models.URLField(
        "kayıt sonrası bağlantı", max_length=500, blank=True,
        help_text="İsteğe bağlı, ör. WhatsApp grubu. Yalnızca formu gönderen kişiye gösterilir.",
    )
    acik_riza_gerekli = models.BooleanField("açık rıza gerekli", default=False)
    acik_riza_metni = models.TextField("açık rıza metni", blank=True)
    saklama_gun = models.PositiveIntegerField(
        "saklama süresi (gün)", validators=[MinValueValidator(1)],
        help_text="Aydınlatma metnindeki süreden uzun olamaz.",
    )
    silinme_tarihi = models.DateTimeField("yanıtların silineceği tarih", null=True, blank=True, editable=False)
    sahipler = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="sahip_oldugu_formlar", blank=True)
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
        verbose_name = "form"
        verbose_name_plural = "formlar"
        ordering = ["-guncelleme"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(acilis__isnull=True) | models.Q(kapanis__isnull=True)
                | models.Q(kapanis__gt=models.F("acilis")),
                name="form_kapanis_acilistan_sonra",
            ),
        ]

    def __str__(self) -> str:
        return self.baslik

    def save(self, *args, **kwargs):
        if self.saklama_gun is None and self.aydinlatma_metni_id:
            self.saklama_gun = self.aydinlatma_metni.saklama_gun
        self.dogrula()
        self.silinme_tarihi = self.silinme_tarihi_hesapla()
        if not self.slug:
            self.slug = self._benzersiz_slug()
        super().save(*args, **kwargs)

    def dogrula(self) -> None:
        """Hangi yoldan kaydedilirse kaydedilsin uyulması gereken kurallar (§7)."""
        self.alanlar = sema.tanim_dogrula(self.alanlar)
        sema.tekil_alan_dogrula(self.alanlar, self.tekil_alan)
        if self.tesekkur_baglantisi and not self.tesekkur_baglantisi.startswith("https://"):
            raise ValidationError({"tesekkur_baglantisi": "Bağlantı https:// ile başlamalı."})
        self.tesekkur_mesaji = " ".join((self.tesekkur_mesaji or "").split())
        if sema.HTML_DESENI.search(self.tesekkur_mesaji) or sema.BAGLANTI_DESENI.search(self.tesekkur_mesaji):
            raise ValidationError({"tesekkur_mesaji": "Mesaj HTML veya bağlantı içeremez; bağlantıyı ayrı alana yazın."})
        if self.saklama_gun is not None and self.aydinlatma_metni_id and self.saklama_gun > self.aydinlatma_metni.saklama_gun:
            raise ValidationError(
                {"saklama_gun": f"Saklama süresi aydınlatma metnindeki süreden ({self.aydinlatma_metni.saklama_gun} gün) uzun olamaz."}
            )
        if self.pk and self.yanitlar.exists():
            eski = Form.objects.only("alanlar", "coklu_yanit", "tekil_alan").get(pk=self.pk)
            sema.degisiklik_dogrula(eski.alanlar, self.alanlar)
            if (eski.coklu_yanit, eski.tekil_alan) != (self.coklu_yanit, self.tekil_alan):
                raise ValidationError("Yanıt geldikten sonra tekil alan ve birden çok yanıt ayarı değiştirilemez.")

    def silinme_tarihi_hesapla(self):
        """Etkinlik bitişi (yoksa kapanış, o da yoksa etkinlik başlangıcı) + saklama süresi (§6)."""
        etkinlik = self.etkinlik if self.etkinlik_id else None
        temel = (etkinlik and etkinlik.bitis) or self.kapanis or (etkinlik and etkinlik.baslangic)
        if temel is None or self.saklama_gun is None:
            return None
        return temel + timedelta(days=self.saklama_gun)

    def _benzersiz_slug(self) -> str:
        temel = turkce_slug(self.baslik) if self.baslik else "form"
        aday, n = temel, 2
        while Form.objects.filter(slug=aday).exclude(pk=self.pk).exists():
            aday, n = f"{temel}-{n}", n + 1
        return aday

    @property
    def eposta_alani(self) -> dict | None:
        """Onay e-postasının gideceği alan: tekil alan e-postaysa o, değilse ilk e-posta alanı."""
        eposta_alanlari = [a for a in self.alanlar.get("alanlar", []) if a["tur"] == sema.Tur.EPOSTA]
        return next((a for a in eposta_alanlari if a["id"] == self.tekil_alan), None) or next(iter(eposta_alanlari), None)

    def kayit_sayisi(self) -> int:
        """Kontenjan için kişi sayısı: aynı kişinin birden çok yanıtı tek sayılır (K-33)."""
        yanitlar = self.yanitlar.exclude(durum="ret")
        return (
            yanitlar.filter(tekil_deger__isnull=False).values("tekil_deger").distinct().count()
            + yanitlar.filter(tekil_deger__isnull=True).count()
        )

    @property
    def kayit_adresi(self) -> str:
        return settings.KAYIT_ADRESI + f"/kayit/{self.slug}/"

    def eksikler(self) -> list[str]:
        """Onaya gönderilmeden ve onaylanmadan önce tamamlanması gerekenler."""
        eksik = []
        if not self.baslik.strip():
            eksik.append("Başlık boş.")
        if not self.alanlar.get("alanlar"):
            eksik.append("Formda en az bir soru olmalı.")
        if self.kapanis is None:
            eksik.append("Kapanış tarihi girilmeli.")
        elif self.kapanis <= timezone.now():
            eksik.append("Kapanış tarihi geçmiş.")
        if self.acik_riza_gerekli and not self.acik_riza_metni.strip():
            eksik.append("Açık rıza istenecekse açık rıza metni yazılmalı.")
        if self.pk is None or not self.sahipler.exists():
            eksik.append("Formun en az bir sahibi olmalı.")
        return eksik

    def onaylaninca(self, simdi) -> None:
        """Onay akışının son adımı: form açılır (açılış tarihi gelince ziyaretçiye görünür)."""
        self.durum = FormDurumu.ACIK


class FormEki(models.Model):
    """Forma eklenen PDF (ör. katılım koşulları). Yalnızca editör yükler; ziyaretçiye indirme olarak sunulur."""

    form = models.ForeignKey(Form, on_delete=models.CASCADE, related_name="ekler")
    ad = models.CharField("görünen ad", max_length=150)
    dosya = models.FileField("dosya", upload_to="formlar/ekler/")
    sira = models.PositiveSmallIntegerField(default=0)
    olusturma = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "form eki"
        verbose_name_plural = "form ekleri"
        ordering = ["sira", "pk"]

    def __str__(self) -> str:
        return self.ad


class YanitDurumu(models.TextChoices):
    BASVURDU = "basvurdu", "Başvurdu"
    KABUL = "kabul", "Kabul"
    YEDEK = "yedek", "Yedek"
    RET = "ret", "Ret"


class Katilim(models.TextChoices):
    BILINMIYOR = "bilinmiyor", "Bilinmiyor"
    KATILDI = "katildi", "Katıldı"
    KATILMADI = "katilmadi", "Katılmadı"


class Yanit(models.Model):
    form = models.ForeignKey(Form, on_delete=models.PROTECT, related_name="yanitlar")
    cevaplar = models.JSONField("cevaplar")
    tekil_deger = models.CharField("tekil değer", max_length=254, null=True, blank=True)
    # Form tek yanıt kabul ediyorsa tekil_deger'in kopyası; veritabanı aynı kişinin ikinci yanıtını reddeder.
    # Birden çok yanıt kabul eden formda boştur (K-33).
    tekil_kilit = models.CharField(max_length=254, null=True, blank=True, editable=False)
    aydinlatma_surumu = models.ForeignKey(
        AydinlatmaMetni, on_delete=models.PROTECT, related_name="+", verbose_name="onaylanan aydınlatma metni"
    )
    acik_riza = models.BooleanField("açık rıza", default=False)
    gonderim = models.DateTimeField("gönderim", default=timezone.now, db_index=True)
    durum = models.CharField("durum", max_length=20, choices=YanitDurumu.choices, default=YanitDurumu.BASVURDU)
    katilim = models.CharField("katılım", max_length=20, choices=Katilim.choices, default=Katilim.BILINMIYOR)

    class Meta:
        verbose_name = "yanıt"
        verbose_name_plural = "yanıtlar"
        ordering = ["gonderim", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["form", "tekil_kilit"], condition=models.Q(tekil_kilit__isnull=False), name="yanit_tekil_kilit"
            ),
        ]
        indexes = [models.Index(fields=["tekil_deger", "katilim"], name="yanit_tekil_katilim")]

    def save(self, *args, **kwargs):
        self.tekil_kilit = None if self.form.coklu_yanit else self.tekil_deger
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        # Kişisel veri içermez (Admin, işlem kaydı, hata iletileri).
        return f"Yanıt #{self.pk}"
