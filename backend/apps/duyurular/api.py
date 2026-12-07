"""/api/duyurular/ (PANEL.md §11, K-23). Astro derleme sırasında okur.

Yalnızca yayımlanmış duyurular döner. Alanlar tek tek yazılır; hazırlayan, onaylayan, onay notu
gibi panel içi bilgiler API'de yoktur. Salt okunurdur, giriş gerektirmez.
"""

from django.conf import settings
from django.db.models import F, Q
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from apps.etkinlikler.models import Etkinlik

from .models import Durum, Duyuru


class EtkinlikSerializer(serializers.ModelSerializer):
    kayit = serializers.SerializerMethodField()

    class Meta:
        model = Etkinlik
        fields = ["baslangic", "bitis", "yer", "cevrim_ici", "harita_baglantisi", "kayit"]

    def get_kayit(self, etkinlik) -> dict | None:
        """Sitede duyurunun altındaki düğme: yalnızca şu an kayıt alan form (yoksa null)."""
        from apps.formlar.models import Form, FormDurumu, KayitUsulu

        simdi = timezone.now()
        form = (
            Form.objects.filter(etkinlik=etkinlik, durum=FormDurumu.ACIK)
            .filter(Q(kapanis__isnull=True) | Q(kapanis__gt=simdi))
            .exclude(kayit_usulu=KayitUsulu.ANKET)  # anket sitede düğme çıkarmaz (K-35)
            .filter(Q(acilis__isnull=True) | Q(acilis__lte=simdi))
            .order_by(F("kapanis").asc(nulls_last=True))
            .first()
        )
        if form is None:
            return None
        if form.kayit_usulu == KayitUsulu.BASVURU:
            dugme, yedek = "Başvur", False
        else:
            yedek = form.kontenjan_doldu()
            dugme = "Yedek listeye kaydol" if yedek else "Kayıt ol"
        return {"adres": form.kayit_adresi, "dugme": dugme, "yedek_liste": yedek, "kapanis": form.kapanis}


def tam_adresli_govde(request, govde: str) -> str:
    """Metindeki görseller ve PDF'ler göreli adresle saklanır; site derlenirken bulabilsin diye tam adres verilir."""
    tam = request.build_absolute_uri(settings.MEDIA_URL)
    govde = govde.replace(f'src="{settings.MEDIA_URL}', f'src="{tam}')
    return govde.replace(f'href="{settings.MEDIA_URL}', f'href="{tam}')


class DuyuruSerializer(serializers.ModelSerializer):
    # Sitedeki etiket adlarıyla aynı: "Etkinlik", "Duyuru", "Çağrı", "Yayın" (frontend/src/lib/etiketler.ts)
    etiket = serializers.CharField(source="get_etiket_display")
    etkinlik = EtkinlikSerializer(allow_null=True)
    govde = serializers.SerializerMethodField()
    kapak = serializers.SerializerMethodField()

    class Meta:
        model = Duyuru
        fields = ["slug", "baslik", "etiket", "ozet", "govde", "kapak", "yayin_tarihi", "etkinlik"]

    def _tam_adres(self, adres: str) -> str:
        return self.context["request"].build_absolute_uri(adres)

    def get_govde(self, duyuru) -> str:
        return tam_adresli_govde(self.context["request"], duyuru.govde)

    def get_kapak(self, duyuru) -> dict | None:
        if not duyuru.kapak_gorseli:
            return None
        # alt_yazi görselin altında görünür (panel önizlemesindeki gibi); boşsa alt yazı yok.
        return {"adres": self._tam_adres(duyuru.kapak_gorseli.url), "alt_yazi": duyuru.kapak_alt}


def _yayimlananlar():
    return (
        Duyuru.objects.filter(durum=Durum.YAYINDA)
        .select_related("etkinlik")
        .order_by("-yayin_tarihi", "-pk")
    )


class DuyuruListesi(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DuyuruSerializer
    pagination_class = None

    def get_queryset(self):
        return _yayimlananlar()


class DuyuruAyrintisi(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = DuyuruSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return _yayimlananlar()

