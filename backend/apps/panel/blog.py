"""Blog ekranları (K-40). Kurallar apps.blog.servisler ve apps.onay.akis'tedir; burada yalnızca çağrılır.
Değişiklikler yalnızca POST ile yapılır (CSRF korumalı).
"""

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts import yetki
from apps.blog import servisler
from apps.blog.models import Durum, IstekDurumu, SilmeIstegi, Yazi
from apps.duyurular.temizle import BELGE_KLASORU, GORSEL_KLASORU, KOD_DILLERI
from apps.onay import akis

from .erisim import panel_gerekli
from .eposta import (
    duzeltme_epostasi_gonder,
    onay_epostasi_gonder,
    silme_istegi_epostasi_gonder,
    silme_karari_epostasi_gonder,
)
from .forms import DuzeltmeFormu, SilmeIstegiFormu, YaziFormu

goruntuleyen = panel_gerekli(yetki.icerigi_gorebilir_mi)
hazirlayan = panel_gerekli(yetki.icerik_hazirlayabilir_mi)
onaylayan = panel_gerekli(yetki.onaylayabilir_mi)
baskan_yardimcisi = panel_gerekli(yetki.baskan_veya_yardimcisi_mi)

TUR = "blog yazısı"
ADRES = "panel:blog_yazi"


def _hata_mesaji(request, hata: ValidationError) -> None:
    for m in hata.messages:
        messages.error(request, m)


@goruntuleyen
def liste(request):
    yazilar = Yazi.objects.select_related("olusturan")
    durum = request.GET.get("durum", "")
    if durum in Durum.values:
        yazilar = yazilar.filter(durum=durum)
    else:
        durum = ""
    return render(
        request,
        "panel/blog/liste.html",
        {
            "yazilar": yazilar,
            "durumlar": Durum.choices,
            "secili_durum": durum,
            "yeni_yazabilir": yetki.icerik_hazirlayabilir_mi(request.user),
        },
    )


def _baslangic(yazi: Yazi | None) -> dict:
    if yazi is None:
        return {}
    return {
        "baslik": yazi.baslik, "ozet": yazi.ozet, "govde": yazi.govde, "kapak_alt": yazi.kapak_alt,
        "yazar": yazi.yazar, "konular": ", ".join(yazi.konular),
        "makale_baslik": yazi.makale_baslik, "makale_yazarlar": yazi.makale_yazarlar, "makale_yer": yazi.makale_yer,
        "makale_yil": yazi.makale_yil, "makale_baglanti": yazi.makale_baglanti,
    }


def _kaydet_ve_ilerle(request, form, yazi):
    """Formu kaydeder; düğmeye göre onaya gönderir veya (YK) yayımlar. Yönlendirme döndürür."""
    islem = request.POST.get("islem", "kaydet")
    if islem == "yayimla" and not yetki.onaylayabilir_mi(request.user):
        raise PermissionDenied
    try:
        yazi = servisler.kaydet_yazi(
            request.user, form.yazi_verisi(), yazi,
            kapak=form.cleaned_data.get("kapak"), kapak_kaldir=form.cleaned_data.get("kapak_kaldir", False),
        )
    except ValidationError as hata:
        if hasattr(hata, "error_dict"):
            for alan, hatalar in hata.message_dict.items():
                form.add_error(alan if alan in form.fields else None, hatalar)
        else:
            form.add_error("kapak", hata)  # görsel okunamadı, çok büyük vb.
        return None
    try:
        if islem in ("onaya_gonder", "yayimla") and yazi.durum == Durum.TASLAK:
            yazi = akis.onaya_gonder(request.user, yazi)
            if islem == "yayimla":
                akis.onayla(request.user, yazi)
                messages.success(request, "Yazı yayımlandı. Site birkaç dakika içinde güncellenir.")
            else:
                onay_epostasi_gonder(yazi, gonderen=request.user, tur=TUR, adres_adi=ADRES)
                messages.success(request, "Yazı Yönetim Kurulu onayına gönderildi.")
        else:
            messages.success(request, "Kaydedildi.")
    except ValidationError as hata:
        messages.success(request, "Taslak kaydedildi.")
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=yazi.pk)


def _duzenleme_baglami(request, form, yazi):
    return {
        "form": form,
        "yazi": yazi,
        "yk": yetki.onaylayabilir_mi(request.user),
        "simdi": timezone.now(),
        "gorsel_oneki": f"{settings.MEDIA_URL}{GORSEL_KLASORU}/",
        "belge_oneki": f"{settings.MEDIA_URL}{BELGE_KLASORU}/",
        "kod_dilleri": KOD_DILLERI,
        "konu_onerileri": servisler.mevcut_konular(),
        **(_silme_baglami(request, yazi) if yazi else {}),
    }


@hazirlayan
def yeni(request):
    form = YaziFormu(request.POST or None, request.FILES or None, initial=_baslangic(None))
    if request.method == "POST" and form.is_valid():
        if (yanit := _kaydet_ve_ilerle(request, form, None)) is not None:
            return yanit
    return render(request, "panel/blog/duzenle.html", _duzenleme_baglami(request, form, None))


@goruntuleyen
def detay(request, pk: int):
    yazi = get_object_or_404(Yazi.objects.select_related("olusturan", "onaylayan"), pk=pk)
    if servisler.duzenleyebilir_mi(request.user, yazi):
        form = YaziFormu(request.POST or None, request.FILES or None, initial=_baslangic(yazi))
        if request.method == "POST" and form.is_valid():
            if (yanit := _kaydet_ve_ilerle(request, form, yazi)) is not None:
                return yanit
        return render(request, "panel/blog/duzenle.html", _duzenleme_baglami(request, form, yazi))
    if request.method == "POST":
        raise PermissionDenied
    k = request.user
    return render(
        request,
        "panel/blog/goruntule.html",
        {
            "yazi": yazi,
            "onaylayabilir": yazi.durum == Durum.ONAY_BEKLIYOR and yetki.onaylayabilir_mi(k),
            "geri_cekebilir": yazi.durum == Durum.ONAY_BEKLIYOR
            and (yetki.onaylayabilir_mi(k) or (yazi.olusturan_id == k.pk and yetki.icerik_hazirlayabilir_mi(k))),
            "duzeltme_formu": DuzeltmeFormu(),
            "surum": akis.surum(yazi),
            **_silme_baglami(request, yazi),
        },
    )


@goruntuleyen
def onizleme(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    return render(request, "panel/blog/onizleme.html", {"yazi": yazi})


# --- Onay akışı ---------------------------------------------------------------


@require_POST
@hazirlayan
def onaya_gonder(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    try:
        yazi = akis.onaya_gonder(request.user, yazi)
        onay_epostasi_gonder(yazi, gonderen=request.user, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Yazı Yönetim Kurulu onayına gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@onaylayan
def onayla(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    try:
        akis.onayla(request.user, yazi, okunan_surum=request.POST.get("surum"))
        messages.success(request, "Onaylandı ve yayımlandı. Site birkaç dakika içinde güncellenir.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@onaylayan
def duzeltme_iste(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    form = DuzeltmeFormu(request.POST)
    if not form.is_valid():
        messages.error(request, "Neyin düzeltilmesi gerektiğini yazın.")
        return redirect(ADRES, pk=pk)
    try:
        yazi = akis.duzeltme_iste(request.user, yazi, form.cleaned_data["not_"])
        duzeltme_epostasi_gonder(yazi, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Yazı düzeltme notuyla hazırlayana geri gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@goruntuleyen
def geri_cek(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    try:
        akis.geri_cek(request.user, yazi)
        messages.success(request, "Onay isteği geri çekildi. Yazı taslağa döndü; düzenleyip yeniden onaya gönderebilirsiniz.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@onaylayan
def yayindan_kaldir(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk, durum=Durum.YAYINDA)
    if request.method == "POST":
        servisler.yayindan_kaldir(request.user, yazi)
        messages.success(request, "Yazı yayından kaldırıldı. Site birkaç dakika içinde güncellenir.")
        return redirect(ADRES, pk=pk)
    return render(
        request,
        "panel/blog/onay_adimi.html",
        {
            "yazi": yazi,
            "baslik": "Yayından kaldır",
            "metin": "Yazı sitedeki blogdan kalkar. Daha sonra düzenleyip yeniden onaya gönderebilirsiniz.",
            "dugme": "Yayından kaldır",
        },
    )


# --- Silme --------------------------------------------------------------------


def _silme_baglami(request, yazi: Yazi) -> dict:
    k = request.user
    istek = servisler.bekleyen_silme_istegi(yazi)
    karar = istek is not None and yetki.baskan_veya_yardimcisi_mi(k)
    return {
        "silme_adresi": reverse("panel:blog_silme_onayla", args=[yazi.pk, istek.pk]) if karar
        else reverse("panel:blog_sil", args=[yazi.pk]),
        "silebilir": servisler.dogrudan_silebilir_mi(k, yazi),
        "silme_istegi_gonderebilir": servisler.silme_istegi_gonderebilir_mi(k, yazi),
        "bekleyen_silme": istek,
        "silme_karari_verebilir": karar,
    }


@hazirlayan
def sil(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    if not servisler.dogrudan_silebilir_mi(request.user, yazi):
        raise PermissionDenied
    if request.method == "POST":
        istek = servisler.bekleyen_silme_istegi(yazi)
        servisler.sil(request.user, yazi)
        if istek is not None:
            silme_karari_epostasi_gonder(istek.isteyen, yazi.baslik, onaylandi=True)
        messages.success(request, "Silindi.")
        return redirect("panel:blog")
    # JavaScript kapalıysa onay penceresi yerine bu sayfa açılır.
    return render(request, "panel/blog/silme_onayi.html", {"yazi": yazi, **_silme_baglami(request, yazi)})


@hazirlayan
def silme_istegi(request, pk: int):
    yazi = get_object_or_404(Yazi, pk=pk)
    if not servisler.silme_istegi_gonderebilir_mi(request.user, yazi):
        raise PermissionDenied
    form = SilmeIstegiFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        istek = servisler.silme_istegi_gonder(request.user, yazi, form.cleaned_data["gerekce"])
        silme_istegi_epostasi_gonder(istek, nesne=yazi, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Silme isteği Başkan ve Başkan Yardımcısı'na gönderildi.")
        return redirect(ADRES, pk=pk)
    return render(request, "panel/blog/silme_istegi.html", {"yazi": yazi, "form": form})


@require_POST
@baskan_yardimcisi
def silme_istegini_onayla(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi.objects.select_related("yazi", "isteyen"), pk=istek_pk, yazi_id=pk)
    isteyen, baslik = istek.isteyen, istek.yazi.baslik
    try:
        servisler.silme_istegini_onayla(request.user, istek)
    except ValidationError as hata:
        _hata_mesaji(request, hata)
        return redirect(ADRES, pk=pk)
    silme_karari_epostasi_gonder(isteyen, baslik, onaylandi=True)
    messages.success(request, "Silindi.")
    return redirect("panel:blog")


@require_POST
@baskan_yardimcisi
def silme_istegini_reddet(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi, pk=istek_pk, yazi_id=pk)
    try:
        istek = servisler.silme_istegini_reddet(request.user, istek, request.POST.get("not", ""))
        silme_karari_epostasi_gonder(istek.isteyen, istek.yazi.baslik, onaylandi=False)
        messages.success(request, "Silme isteği reddedildi; isteyen kişiye bildirildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


def ana_ekran_ozeti(k) -> dict:
    """Ana ekrandaki "Onay bekleyenler" ve "Taslaklarım" için blog satırları."""
    return {
        "blog_bekleyenler": Yazi.objects.filter(durum=Durum.ONAY_BEKLIYOR).select_related("olusturan").order_by("guncelleme")
        if yetki.onaylayabilir_mi(k) else [],
        "blog_silme_istekleri": SilmeIstegi.objects.filter(durum=IstekDurumu.BEKLIYOR).select_related("yazi", "isteyen")
        if yetki.baskan_veya_yardimcisi_mi(k) else [],
        "blog_taslaklarim": Yazi.objects.filter(olusturan=k, durum__in=[Durum.TASLAK, Durum.ONAY_BEKLIYOR]).order_by("-guncelleme")
        if yetki.icerik_hazirlayabilir_mi(k) else [],
    }
