"""/api/duyurular/ (PANEL.md §11, K-23). Astro derleme sırasında okur.

Yalnızca yayımlanmış duyurular döner. Alanlar tek tek yazılır; hazırlayan, onaylayan, onay notu
gibi panel içi bilgiler API'de yoktur. Salt okunurdur, giriş gerektirmez.
"""

from django.conf import settings
from django.db.models import F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from apps.etkinlikler.models import Etkinlik

from .models import Durum, Duyuru, DuyuruEki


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


class DuyuruSerializer(serializers.ModelSerializer):
    # Sitedeki etiket adlarıyla aynı: "Etkinlik", "Duyuru", "Çağrı", "Yayın" (frontend/src/lib/etiketler.ts)
    etiket = serializers.CharField(source="get_etiket_display")
    etkinlik = EtkinlikSerializer(allow_null=True)
    govde = serializers.SerializerMethodField()
    kapak = serializers.SerializerMethodField()
    ekler = serializers.SerializerMethodField()

    class Meta:
        model = Duyuru
        fields = ["slug", "baslik", "etiket", "ozet", "govde", "kapak", "ekler", "yayin_tarihi", "etkinlik"]

    def _tam_adres(self, adres: str) -> str:
        return self.context["request"].build_absolute_uri(adres)

    def get_govde(self, duyuru) -> str:
        """Metindeki görseller göreli adresle saklanır; site derlenirken bulabilsin diye tam adres verilir."""
        onek = f'src="{settings.MEDIA_URL}'
        return duyuru.govde.replace(onek, f'src="{self._tam_adres(settings.MEDIA_URL)}')

    def get_kapak(self, duyuru) -> dict | None:
        if not duyuru.kapak_gorseli:
            return None
        return {"adres": self._tam_adres(duyuru.kapak_gorseli.url), "alt": duyuru.kapak_alt}

    def get_ekler(self, duyuru) -> list[dict]:
        return [
            {"ad": ek.ad, "adres": self._tam_adres(reverse("api_duyuru_eki", args=[duyuru.slug, ek.pk]))}
            for ek in duyuru.ekler.all()
        ]


def _yayimlananlar():
    return (
        Duyuru.objects.filter(durum=Durum.YAYINDA)
        .select_related("etkinlik")
        .prefetch_related("ekler")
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


def ek(request, slug: str, pk: int):
    """Yayındaki duyurunun PDF eki, her zaman indirme olarak."""
    from apps.formlar.dosyalar import ek_yaniti

    ek = get_object_or_404(DuyuruEki, pk=pk, duyuru__slug=slug, duyuru__durum=Durum.YAYINDA)
    if not ek.dosya:
        raise Http404
    return ek_yaniti(ek)
