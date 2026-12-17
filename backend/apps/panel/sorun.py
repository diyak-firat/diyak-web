"""Paneldeki "Sorun bildir" (A6). Her panel kullanıcısı, bulunduğu sayfadan teknik sorumlulara kısa bir
bildirim gönderir.

- Sayfa adresinin yalnızca yolu alınır; sorgu (ör. yanıt tablosunda aranan bir ad) atılır.
- Bildirim e-postayla gider: etkin Teknik sorumlulara ve ayarlıysa SORUN_BILDIRIM_EPOSTASI'na.
  Metin veritabanında saklanmaz; işlem kaydına yalnızca "sorun bildirildi" yazılır.
- Kişi başına saatte en fazla SORUN_BILDIRIM_SINIRI bildirim (Valkey sayacı).
"""

import logging

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone

from apps.accounts.models import Rol, RolAtamasi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .eposta import gonder
from .kota import Oncelik
from .erisim import panel_gerekli

kayitci = logging.getLogger(__name__)
PENCERE = 3600


class SorunFormu(forms.Form):
    metin = forms.CharField(
        label="Ne yapmaya çalışıyordunuz, ne oldu?",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text="Örn. “Formu onaya gönderince sayfa boş açıldı.” Hata mesajı çıktıysa aynen yazın.",
    )
    sayfa = forms.CharField(required=False, max_length=500, widget=forms.HiddenInput)


def guvenli_yol(deger: str) -> str:
    """Yalnızca panel içindeki yolu bırakır: sorgu ve parça atılır, başka siteye giden adres reddedilir."""
    yol = (deger or "").split("?", 1)[0].split("#", 1)[0].strip()
    if not yol.startswith("/") or yol.startswith("//") or "\\" in yol or len(yol) > 200:
        return ""
    return yol


def alicilar() -> list[str]:
    adresler = set(
        RolAtamasi.objects.etkin().filter(rol=Rol.TEKNIK, kullanici__is_active=True).values_list("kullanici__email", flat=True)
    )
    if settings.SORUN_BILDIRIM_EPOSTASI:
        adresler.add(settings.SORUN_BILDIRIM_EPOSTASI)
    return sorted(adresler)


def _sinira_ulasti(kullanici) -> bool:
    anahtar = f"sorun:{kullanici.pk}"
    try:
        cache.add(anahtar, 0, timeout=PENCERE)
        return cache.incr(anahtar) > settings.SORUN_BILDIRIM_SINIRI
    except Exception:  # noqa: BLE001 — sayaç yoksa bildirim yine gider
        kayitci.warning("Sorun bildirimi sayacına ulaşılamadı; sınır uygulanmadı.")
        return False


@panel_gerekli()
def sorun_bildir(request):
    form = SorunFormu(request.POST or None, initial={"sayfa": guvenli_yol(request.GET.get("sayfa", ""))})
    hedefler = alicilar()
    if request.method == "POST" and form.is_valid():
        yol = guvenli_yol(form.cleaned_data["sayfa"])
        if not hedefler:
            messages.error(request, "Şu an bildirimi alacak bir teknik sorumlu yok. Lütfen Başkan'a yazın.")
        elif _sinira_ulasti(request.user):
            messages.error(request, "Kısa sürede çok sayıda bildirim gönderdiniz. Bir saat sonra yeniden deneyin.")
        else:
            k = request.user
            metin = render_to_string(
                "panel/eposta/sorun_bildirimi.txt",
                {
                    "kisi": k.get_full_name() or k.email,
                    "eposta": k.email,
                    "sayfa": settings.PANEL_ADRESI + yol if yol else "—",
                    "zaman": timezone.localtime(),
                    "tarayici": request.headers.get("User-Agent", "")[:300],
                    "metin": form.cleaned_data["metin"].strip(),
                },
            )
            if gonder("DİYAK Panel: sorun bildirimi", metin, hedefler, Oncelik.ONEMLI):
                kaydet(Eylem.SORUN_BILDIRIMI, kullanici=k, ayrinti={"sayfa": yol})
                messages.success(request, "Bildiriminiz teknik sorumluya iletildi. Teşekkürler.")
                return redirect(yol or "panel:ana")
            messages.error(request, "E-posta şu an gönderilemedi, bildiriminiz iletilmedi. Lütfen Başkan'a yazın.")
    return render(request, "panel/sorun_bildir.html", {"form": form, "alici_var": bool(hedefler)})
