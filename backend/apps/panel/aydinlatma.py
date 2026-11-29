"""Aydınlatma metni ekranları (A6). Kurallar apps.formlar.aydinlatma'dadır; burada yalnızca çağrılır."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts import yetki
from apps.formlar import aydinlatma as kurallar
from apps.formlar.models import AydinlatmaMetni

from .erisim import panel_gerekli
from .forms import AydinlatmaFormu

goruntuleyen = panel_gerekli(yetki.icerigi_gorebilir_mi)
yoneten = panel_gerekli(kurallar.yonetebilir_mi)


def _baslangic(metin: AydinlatmaMetni | None) -> dict:
    if metin is None:
        return {"yururluk_tarihi": timezone.localdate()}
    return {
        "baslik": metin.baslik,
        "metin": metin.metin,
        "yururluk_tarihi": metin.yururluk_tarihi,
        "kaynak_adresi": metin.kaynak_adresi,
        "saklama_gun": metin.saklama_gun,
    }


def _hatalari_forma_yaz(form, hata: ValidationError) -> None:
    if hasattr(hata, "error_dict"):
        for alan, mesajlar in hata.message_dict.items():
            form.add_error(alan if alan in form.fields else None, mesajlar)
    else:
        form.add_error(None, hata)


@goruntuleyen
def liste(request):
    from apps.formlar.models import Yanit

    yanitlar = dict(Yanit.objects.values_list("aydinlatma_surumu").annotate(n=Count("pk")).values_list("aydinlatma_surumu", "n"))
    metinler = list(AydinlatmaMetni.objects.annotate(form_sayisi=Count("formlar")))
    for m in metinler:
        m.yanit_sayisi = yanitlar.get(m.pk, 0)
    return render(
        request,
        "panel/aydinlatma/liste.html",
        {"metinler": metinler, "guncel": AydinlatmaMetni.guncel(), "yonetebilir": kurallar.yonetebilir_mi(request.user)},
    )


@yoneten
def yeni(request):
    # Yeni sürüm, yürürlükteki sürümün kopyasıyla başlar; yalnızca değişen yer düzeltilir.
    form = AydinlatmaFormu(request.POST or None, initial={**_baslangic(AydinlatmaMetni.guncel()), "yururluk_tarihi": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        try:
            metin = kurallar.yeni_surum(request.user, form.cleaned_data)
        except ValidationError as hata:
            _hatalari_forma_yaz(form, hata)
        else:
            messages.success(request, f"Sürüm {metin.surum} kaydedildi.")
            return redirect("panel:form_aydinlatma_metni", pk=metin.pk)
    return render(request, "panel/aydinlatma/duzenle.html", {"form": form, "metin": None})


@goruntuleyen
def detay(request, pk: int):
    metin = get_object_or_404(AydinlatmaMetni, pk=pk)
    yonetebilir = kurallar.yonetebilir_mi(request.user)
    duzenlenebilir = yonetebilir and kurallar.duzenlenebilir_mi(metin)
    if request.method == "POST" and not duzenlenebilir:
        raise PermissionDenied
    form = AydinlatmaFormu(request.POST or None, initial=_baslangic(metin)) if duzenlenebilir else None
    if form is not None and request.method == "POST" and form.is_valid():
        try:
            kurallar.duzenle(request.user, metin, form.cleaned_data)
        except ValidationError as hata:
            _hatalari_forma_yaz(form, hata)
        else:
            messages.success(request, "Kaydedildi.")
            return redirect("panel:form_aydinlatma_metni", pk=pk)
    return render(
        request,
        "panel/aydinlatma/duzenle.html",
        {
            "form": form,
            "metin": metin,
            "yonetebilir": yonetebilir,
            "silinebilir": yonetebilir and kurallar.silinebilir_mi(metin),
            "formlar": metin.formlar.order_by("-guncelleme")[:20],
            "guncel": AydinlatmaMetni.guncel(),
        },
    )


@yoneten
def sil(request, pk: int):
    metin = get_object_or_404(AydinlatmaMetni, pk=pk)
    if not kurallar.silinebilir_mi(metin):
        raise PermissionDenied
    if request.method == "POST":
        kurallar.sil(request.user, metin)
        messages.success(request, f"Sürüm {metin.surum} silindi.")
        return redirect("panel:form_aydinlatma")
    return render(request, "panel/aydinlatma/sil.html", {"metin": metin})
