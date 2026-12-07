"""/api/blog/ (K-40). Astro derleme sırasında okur.

Yalnızca yayındaki yazılar döner. Hazırlayan, onaylayan, onay notu gibi panel içi bilgiler API'de
yoktur. ``govde`` nh3 ile temizlenmiş HTML'dir; kod blokları ``<pre><code class="language-…">`` olarak
gelir ve site derlenirken renklendirilir. Salt okunurdur, giriş gerektirmez.
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.duyurular.api import tam_adresli_govde

from .models import Durum, Yazi


def _yazi(request, yazi: Yazi) -> dict:
    kapak = None
    if yazi.kapak_gorseli:
        kapak = {"adres": request.build_absolute_uri(yazi.kapak_gorseli.url), "alt_yazi": yazi.kapak_alt}
    return {
        "slug": yazi.slug,
        "baslik": yazi.baslik,
        "ozet": yazi.ozet,
        "govde": tam_adresli_govde(request, yazi.govde),
        "kapak": kapak,
        "yayin_tarihi": yazi.yayin_tarihi.isoformat() if yazi.yayin_tarihi else None,
        "yazar": yazi.yazar,
        "konular": list(yazi.konular),
        "makale": yazi.makale,
    }


@api_view(["GET"])
@permission_classes([AllowAny])
def yazilar(request):
    yayindakiler = Yazi.objects.filter(durum=Durum.YAYINDA).order_by("-yayin_tarihi", "-pk")
    return Response([_yazi(request, y) for y in yayindakiler])
