"""/api/kaynaklar/ (PANEL.md §11, K-36). Astro derleme sırasında okur.

Yalnızca yayındaki kaynaklar döner; alanlar sitenin ``kaynaklar.json`` şemasıyla aynıdır
(frontend/src/content.config.ts). ``aciklama`` paragrafları boş satırla ayrılmış düz metindir. ``sira`` türlerin sitedeki
sırasına göre (Yayın, Veri kümesi, Araç) baştan sona numaralanır. Hazırlayan, onaylayan gibi panel
içi bilgiler API'de yoktur.
"""

from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.formlar.dosyalar import pdf_yaniti

from .models import Durum, Kaynak, Tur

_TUR_SIRASI = {t: i for i, t in enumerate(Tur.values)}


def _satir(request, kaynak: Kaynak, sira: int) -> dict:
    baglantilar = list(kaynak.baglantilar)
    if kaynak.pdf:
        adres = request.build_absolute_uri(reverse("api_kaynak_pdf", args=[kaynak.slug]))
        baglantilar.insert(0, {"ad": kaynak.pdf_adi, "url": adres})
    satir = {
        "id": kaynak.slug,
        "sira": sira,
        "tur": kaynak.get_tur_display(),
        "baslik": kaynak.baslik,
        "alt": kaynak.bilgi,
        "baglantilar": baglantilar,
    }
    if kaynak.aciklama:
        satir["aciklama"] = kaynak.aciklama  # yalnızca /kaynaklar sayfasında gösterilir
    if kaynak.bibtex:
        satir["bibtex"] = kaynak.bibtex
    return satir


@api_view(["GET"])
@permission_classes([AllowAny])
def kaynaklar(request):
    yayindakiler = sorted(
        Kaynak.objects.filter(durum=Durum.YAYINDA), key=lambda k: (_TUR_SIRASI[k.tur], k.sira, k.pk)
    )
    return Response([_satir(request, k, i) for i, k in enumerate(yayindakiler, start=1)])


def pdf(request, slug: str):
    """Yayındaki kaynağın PDF'i, her zaman indirme olarak."""
    kaynak = get_object_or_404(Kaynak, slug=slug, durum=Durum.YAYINDA)
    if not kaynak.pdf:
        raise Http404
    return pdf_yaniti(kaynak.pdf, kaynak.slug, "kaynak")
