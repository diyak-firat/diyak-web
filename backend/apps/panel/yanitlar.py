"""Yanıtlar ekranı (PANEL.md §5, §8, §9). Kurallar apps.formlar.yanitlar'dadır; burada yalnızca çağrılır.

Görmeye yetkisi olmayan kişi (başka formun sahibi, teknik sorumlu, süresi dolmuş rol) 403 alır.
Sayfa tarayıcı önbelleğine alınmaz (kişisel veri).
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import TextField
from django.db.models.functions import Cast
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.accounts import yetki
from apps.formlar import yanitlar as kurallar
from apps.formlar.models import Form, Katilim, KayitUsulu, Yanit, YanitDurumu

from .erisim import panel_gerekli

panelde = panel_gerekli(yetki.panel_kullanicisi_mi)
SAYFA_BOYU = 100


def _form(request, pk: int) -> Form:
    form = get_object_or_404(Form.objects.select_related("etkinlik"), pk=pk)
    if not kurallar.goruntuleyebilir_mi(request.user, form):
        raise PermissionDenied
    return form


def _durum_secenekleri(form: Form):
    if form.kayit_usulu == KayitUsulu.ANKET:
        return []
    secenekler = list(YanitDurumu.choices)
    if form.kayit_usulu == KayitUsulu.ILK_GELEN:
        secenekler = [s for s in secenekler if s[0] != YanitDurumu.BASVURDU]
    return secenekler


@never_cache
@panelde
def liste(request, pk: int):
    form = _form(request, pk)
    yonetebilir = kurallar.yonetebilir_mi(request.user, form)

    if request.method == "POST":
        if not yonetebilir:
            raise PermissionDenied
        degisiklikler = {}
        for anahtar, deger in request.POST.items():
            ad, _, kimlik = anahtar.rpartition("_")
            if ad in ("durum", "katilim") and kimlik.isdigit():
                degisiklikler.setdefault(int(kimlik), {})[ad] = deger
        sayi = kurallar.isaretle(request.user, form, degisiklikler)
        messages.success(request, f"{sayi} yanıt güncellendi." if sayi else "Değişiklik yok.")
        return redirect(request.get_full_path())

    kurallar.goruntulendi(request.user, form)
    # Numara geliş sırasıdır; tablo ve CSV numaraya göre sıralanır (gönderim saati aynı sırayı verir).
    sorgu = form.yanitlar.select_related("aydinlatma_surumu").order_by("sira")
    ara = request.GET.get("ara", "").strip()[:100]
    if ara:
        sorgu = sorgu.annotate(metin=Cast("cevaplar", TextField())).filter(metin__icontains=ara)
    durum = request.GET.get("durum", "")
    if durum in YanitDurumu.values:
        sorgu = sorgu.filter(durum=durum)
    else:
        durum = ""
    sayfa = Paginator(sorgu, SAYFA_BOYU).get_page(request.GET.get("sayfa"))
    return render(
        request,
        "panel/formlar/yanitlar.html",
        {
            "form": form,
            "alanlar": form.alanlar["alanlar"],
            "satirlar": kurallar.satirlar(form, sayfa.object_list),
            "sayfa": sayfa,
            "sayilar": kurallar.sayilar(form),
            "ara": ara,
            "secili_durum": durum,
            "durum_secenekleri": _durum_secenekleri(form),
            "katilim_secenekleri": Katilim.choices,
            "yonetebilir": yonetebilir,
            "silebilir": kurallar.silebilir_mi(request.user),
            "etkinlik_gecti": form.etkinlik_id is not None and form.etkinlik.baslangic <= timezone.now(),
        },
    )


@never_cache
@panelde
def csv_indir(request, pk: int):
    form = _form(request, pk)
    icerik = kurallar.csv_uret(request.user, form)
    yanit = HttpResponse(icerik, content_type="text/csv; charset=utf-8")
    ad = f"yanitlar-{form.slug}-{timezone.localdate():%Y%m%d}.csv"
    yanit["Content-Disposition"] = f'attachment; filename="{ad}"'
    yanit["X-Content-Type-Options"] = "nosniff"
    return yanit


@require_POST
@panelde
def sil(request, pk: int, yanit_pk: int):
    form = _form(request, pk)
    yanit = get_object_or_404(Yanit, pk=yanit_pk, form=form)
    numara = yanit.sira
    kurallar.yanit_sil(request.user, yanit)
    messages.success(request, f"Yanıt #{numara} silindi ve işlem kaydına yazıldı.")
    return redirect(reverse("panel:form_yanitlar", args=[form.pk]))
