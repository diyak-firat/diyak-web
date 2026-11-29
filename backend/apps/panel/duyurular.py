"""Duyurular ekranları (PANEL.md §5, §8). Kurallar apps.duyurular.servisler ve apps.onay.akis'tedir;
burada yalnızca çağrılır. Onay işlemleri yalnızca POST ile yapılır (CSRF korumalı).
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts import yetki
from apps.duyurular import servisler
from apps.duyurular.models import Durum, Duyuru, DuyuruEki, Etiket, SilmeIstegi
from apps.onay import akis

from .erisim import panel_gerekli
from .eposta import (
    duzeltme_epostasi_gonder,
    onay_epostasi_gonder,
    silme_istegi_epostasi_gonder,
    silme_karari_epostasi_gonder,
)
from .forms import DuyuruEkiFormu, DuyuruFormu, DuzeltmeFormu, SilmeIstegiFormu

goruntuleyen = panel_gerekli(yetki.icerigi_gorebilir_mi)
hazirlayan = panel_gerekli(yetki.icerik_hazirlayabilir_mi)
onaylayan = panel_gerekli(yetki.onaylayabilir_mi)


ZAMAN_SECENEKLERI = [("yaklasan", "Yaklaşan etkinlikler"), ("gecmis", "Geçmiş etkinlikler")]


def _hata_mesaji(request, hata: ValidationError) -> None:
    for m in hata.messages:
        messages.error(request, m)


@goruntuleyen
def liste(request):
    duyurular = Duyuru.objects.select_related("olusturan", "etkinlik")
    durum = request.GET.get("durum", "")
    zaman = request.GET.get("zaman", "")
    etiket = request.GET.get("etiket", "")
    if durum in Durum.values:
        duyurular = duyurular.filter(durum=durum)
    else:
        durum = ""
    if etiket in Etiket.values:
        duyurular = duyurular.filter(etiket=etiket)
    else:
        etiket = ""
    simdi = timezone.now()
    if zaman == "yaklasan":
        duyurular = duyurular.filter(etkinlik__baslangic__gte=simdi).order_by("etkinlik__baslangic")
    elif zaman == "gecmis":
        duyurular = duyurular.filter(etkinlik__baslangic__lt=simdi).order_by("-etkinlik__baslangic")
    else:
        zaman = ""
    return render(
        request,
        "panel/duyurular/liste.html",
        {
            "duyurular": duyurular,
            "durumlar": Durum.choices,
            "etiketler": Etiket.choices,
            "secili_durum": durum,
            "secili_etiket": etiket,
            "zamanlar": ZAMAN_SECENEKLERI,
            "secili_zaman": zaman,
            "yeni_yazabilir": yetki.icerik_hazirlayabilir_mi(request.user),
        },
    )


def _baslangic(duyuru: Duyuru | None) -> dict:
    if duyuru is None:
        return {"etiket": Etiket.DUYURU}
    veri = {"baslik": duyuru.baslik, "etiket": duyuru.etiket, "ozet": duyuru.ozet, "govde": duyuru.govde, "kapak_alt": duyuru.kapak_alt}
    if e := duyuru.etkinlik:
        veri.update(
            etkinlik_bicimi="cevrim_ici" if e.cevrim_ici else "yuz_yuze",
            etkinlik_baslangic=e.baslangic,
            etkinlik_bitis=e.bitis,
            etkinlik_yer=e.yer,
            etkinlik_harita=e.harita_baglantisi,
        )
    return veri


def _kaydet_ve_ilerle(request, form, duyuru):
    """Formu kaydeder; düğmeye göre onaya gönderir veya (YK) yayımlar. Yönlendirme döndürür."""
    islem = request.POST.get("islem", "kaydet")
    if islem == "yayimla" and not yetki.onaylayabilir_mi(request.user):
        raise PermissionDenied
    try:
        duyuru = servisler.kaydet_duyuru(
            request.user, form.duyuru_verisi(), duyuru, form.etkinlik_bilgisi(),
            kapak=form.cleaned_data.get("kapak"), kapak_kaldir=form.cleaned_data.get("kapak_kaldir", False),
        )
    except ValidationError as hata:
        if not hasattr(hata, "error_dict"):
            form.add_error("kapak", hata)  # görsel okunamadı, çok büyük vb.
        else:
            _hata_mesaji(request, hata)
        return None
    try:
        if islem in ("onaya_gonder", "yayimla") and duyuru.durum == Durum.TASLAK:
            duyuru = akis.onaya_gonder(request.user, duyuru)
            if islem == "yayimla":
                duyuru = akis.onayla(request.user, duyuru)
                messages.success(request, "Duyuru yayımlandı. Site birkaç dakika içinde güncellenir.")
            else:
                onay_epostasi_gonder(duyuru, gonderen=request.user)
                messages.success(request, "Duyuru Yönetim Kurulu onayına gönderildi.")
        else:
            messages.success(request, "Kaydedildi.")
    except ValidationError as hata:
        messages.success(request, "Taslak kaydedildi.")
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=duyuru.pk)


@hazirlayan
def yeni(request):
    form = DuyuruFormu(request.POST or None, request.FILES or None, initial=_baslangic(None))
    if request.method == "POST" and form.is_valid():
        if (yanit := _kaydet_ve_ilerle(request, form, None)) is not None:
            return yanit
    return render(request, "panel/duyurular/duzenle.html", _duzenleme_baglami(request, form, None))


def _duzenleme_baglami(request, form, duyuru):
    from django.conf import settings

    from apps.duyurular.temizle import GORSEL_KLASORU

    return {
        "form": form,
        "duyuru": duyuru,
        "yk": yetki.onaylayabilir_mi(request.user),
        "simdi": timezone.now(),
        "gorsel_oneki": f"{settings.MEDIA_URL}{GORSEL_KLASORU}/",
        "ek_formu": DuyuruEkiFormu(),
        **(_silme_baglami(request, duyuru) if duyuru else {}),
        **(_kayit_baglami(request, duyuru) if duyuru else {}),
    }


@goruntuleyen
def detay(request, pk: int):
    duyuru = get_object_or_404(Duyuru.objects.select_related("etkinlik", "olusturan", "onaylayan"), pk=pk)
    if servisler.duzenleyebilir_mi(request.user, duyuru):
        form = DuyuruFormu(request.POST or None, request.FILES or None, initial=_baslangic(duyuru))
        if request.method == "POST" and form.is_valid():
            if (yanit := _kaydet_ve_ilerle(request, form, duyuru)) is not None:
                return yanit
        return render(request, "panel/duyurular/duzenle.html", _duzenleme_baglami(request, form, duyuru))
    if request.method == "POST":
        raise PermissionDenied
    k = request.user
    return render(
        request,
        "panel/duyurular/goruntule.html",
        {
            "duyuru": duyuru,
            "onaylayabilir": duyuru.durum == Durum.ONAY_BEKLIYOR and yetki.onaylayabilir_mi(k),
            "geri_cekebilir": duyuru.durum == Durum.ONAY_BEKLIYOR
            and (yetki.onaylayabilir_mi(k) or (duyuru.olusturan_id == k.pk and yetki.icerik_hazirlayabilir_mi(k))),
            "duzeltme_formu": DuzeltmeFormu(),
            "surum": akis.surum(duyuru),
            **_silme_baglami(request, duyuru),
            **_kayit_baglami(request, duyuru),
        },
    )


@goruntuleyen
def onizleme(request, pk: int):
    duyuru = get_object_or_404(Duyuru.objects.select_related("etkinlik"), pk=pk)
    return render(request, "panel/duyurular/onizleme.html", {"duyuru": duyuru})


@require_POST
@onaylayan
def onayla(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    try:
        akis.onayla(request.user, duyuru, okunan_surum=request.POST.get("surum"))
        messages.success(request, "Onaylandı ve yayımlandı. Site birkaç dakika içinde güncellenir.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=pk)


@require_POST
@onaylayan
def duzeltme_iste(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    form = DuzeltmeFormu(request.POST)
    if not form.is_valid():
        messages.error(request, "Neyin düzeltilmesi gerektiğini yazın.")
        return redirect("panel:duyuru", pk=pk)
    try:
        duyuru = akis.duzeltme_iste(request.user, duyuru, form.cleaned_data["not_"])
        duzeltme_epostasi_gonder(duyuru)
        messages.success(request, "Duyuru düzeltme notuyla hazırlayana geri gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=pk)


@require_POST
@hazirlayan
def onaya_gonder(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    try:
        duyuru = akis.onaya_gonder(request.user, duyuru)
        onay_epostasi_gonder(duyuru, gonderen=request.user)
        messages.success(request, "Duyuru Yönetim Kurulu onayına gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=pk)


@require_POST
@goruntuleyen
def geri_cek(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    try:
        akis.geri_cek(request.user, duyuru)
        messages.success(request, "Onay isteği geri çekildi. Duyuru taslağa döndü; düzenleyip yeniden onaya gönderebilirsiniz.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=pk)


@onaylayan
def yayindan_kaldir(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk, durum=Durum.YAYINDA)
    if request.method == "POST":
        servisler.yayindan_kaldir(request.user, duyuru)
        messages.success(request, "Duyuru yayından kaldırıldı. Site birkaç dakika içinde güncellenir.")
        return redirect("panel:duyuru", pk=pk)
    return render(
        request,
        "panel/duyurular/onay_adimi.html",
        {
            "duyuru": duyuru,
            "baslik": "Yayından kaldır",
            "metin": "Duyuru sitedeki gündemden ve RSS'ten kalkar. Daha sonra düzenleyip yeniden onaya gönderebilirsiniz.",
            "dugme": "Yayından kaldır",
        },
    )


def _silme_baglami(request, duyuru: Duyuru) -> dict:
    """Silme düğmeleri ve onay penceresi için (K-32)."""
    k = request.user
    istek = servisler.bekleyen_silme_istegi(duyuru)
    karar = istek is not None and yetki.baskan_veya_yardimcisi_mi(k)
    return {
        # Bekleyen istek varsa silme onun onayıyla yapılır; isteyen kişiye e-posta gider.
        "silme_adresi": reverse("panel:duyuru_silme_onayla", args=[duyuru.pk, istek.pk]) if karar
        else reverse("panel:duyuru_sil", args=[duyuru.pk]),
        "silebilir": servisler.dogrudan_silebilir_mi(k, duyuru),
        "silme_istegi_gonderebilir": servisler.silme_istegi_gonderebilir_mi(k, duyuru),
        "bekleyen_silme": istek,
        "silme_karari_verebilir": karar,
        "yanit_alinmis": servisler.yanit_alinmis_mi(duyuru),
        "form_sayisi": servisler._formlar(duyuru).count(),
    }


def _kayit_baglami(request, duyuru: Duyuru) -> dict:
    """Etkinlik duyurusundaki "Kayıt formu" bölümü."""
    from .formlar import duyurunun_formlari

    if duyuru.etiket != Etiket.ETKINLIK or not duyuru.etkinlik_id:
        return {}
    return {
        "kayit_formlari": duyurunun_formlari(duyuru),
        "form_ekleyebilir": duyuru.durum != Durum.IPTAL and yetki.icerik_hazirlayabilir_mi(request.user),
    }


def _silme_sonucu(request, sonuc: str):
    if sonuc == "iptal":
        messages.success(
            request,
            "Kayıt yanıtı olduğu için etkinlik silinmedi, iptal edildi: sitede görünmez, formlar kapandı, "
            "yanıtlar saklama süresince kalır.",
        )
    else:
        messages.success(request, "Silindi.")


@hazirlayan
def sil(request, pk: int):
    duyuru = get_object_or_404(Duyuru.objects.select_related("etkinlik"), pk=pk)
    if not servisler.dogrudan_silebilir_mi(request.user, duyuru):
        raise PermissionDenied
    if request.method == "POST":
        sonuc = servisler.sil(request.user, duyuru)
        _silme_sonucu(request, sonuc)
        return redirect("panel:duyuru", pk=pk) if sonuc == "iptal" else redirect("panel:duyurular")
    # JavaScript kapalıysa onay penceresi yerine bu sayfa açılır.
    return render(
        request,
        "panel/duyurular/silme_onayi.html",
        {"duyuru": duyuru, **_silme_baglami(request, duyuru)},
    )


@hazirlayan
def silme_istegi(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    if not servisler.silme_istegi_gonderebilir_mi(request.user, duyuru):
        raise PermissionDenied
    form = SilmeIstegiFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        istek = servisler.silme_istegi_gonder(request.user, duyuru, form.cleaned_data["gerekce"])
        silme_istegi_epostasi_gonder(istek)
        messages.success(request, "Silme isteği Başkan ve Başkan Yardımcısı'na gönderildi.")
        return redirect("panel:duyuru", pk=pk)
    return render(request, "panel/duyurular/silme_istegi.html", {"duyuru": duyuru, "form": form})


baskan_yardimcisi = panel_gerekli(yetki.baskan_veya_yardimcisi_mi)


@require_POST
@baskan_yardimcisi
def silme_istegini_onayla(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi, pk=istek_pk, duyuru_id=pk)
    isteyen, baslik = istek.isteyen, istek.duyuru.baslik
    try:
        sonuc = servisler.silme_istegini_onayla(request.user, istek)
    except ValidationError as hata:
        _hata_mesaji(request, hata)
        return redirect("panel:duyuru", pk=pk)
    silme_karari_epostasi_gonder(isteyen, baslik, onaylandi=True)
    _silme_sonucu(request, sonuc)
    return redirect("panel:duyuru", pk=pk) if sonuc == "iptal" else redirect("panel:duyurular")


@require_POST
@baskan_yardimcisi
def silme_istegini_reddet(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi, pk=istek_pk, duyuru_id=pk)
    try:
        istek = servisler.silme_istegini_reddet(request.user, istek, request.POST.get("not", ""))
        silme_karari_epostasi_gonder(istek.isteyen, istek.duyuru.baslik, onaylandi=False)
        messages.success(request, "Silme isteği reddedildi; isteyen kişiye bildirildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:duyuru", pk=pk)


# --- Görseller ve PDF ekleri ---------------------------------------------------


@require_POST
@hazirlayan
def gorsel_yukle(request):
    """Editördeki "Görsel ekle" (editor.js): görsel işlenip kaydedilir, metne konacak adres döner."""
    from django.http import JsonResponse

    dosya = request.FILES.get("dosya")
    if dosya is None:
        return JsonResponse({"hata": "Görsel seçin."}, status=400)
    try:
        adres = servisler.metin_gorseli_kaydet(request.user, dosya)
    except ValidationError as hata:
        return JsonResponse({"hata": hata.messages[0]}, status=400)
    return JsonResponse({"adres": adres})


def _ekler_adresi(pk: int) -> str:
    return reverse("panel:duyuru", args=[pk]) + "#ekler"


@require_POST
@hazirlayan
def ek_ekle(request, pk: int):
    duyuru = get_object_or_404(Duyuru, pk=pk)
    form = DuyuruEkiFormu(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Ek için ad ve PDF dosyası seçin.")
        return redirect(_ekler_adresi(pk))
    try:
        servisler.ek_ekle(request.user, duyuru, form.cleaned_data["dosya"], form.cleaned_data["ad"])
        messages.success(request, "PDF eklendi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(_ekler_adresi(pk))


@require_POST
@hazirlayan
def ek_sil(request, pk: int, ek_pk: int):
    ek = get_object_or_404(DuyuruEki, pk=ek_pk, duyuru_id=pk)
    servisler.ek_sil(request.user, ek)
    messages.success(request, "Ek kaldırıldı.")
    return redirect(_ekler_adresi(pk))


@goruntuleyen
def ek_indir(request, pk: int, ek_pk: int):
    from apps.formlar.dosyalar import ek_yaniti

    return ek_yaniti(get_object_or_404(DuyuruEki, pk=ek_pk, duyuru_id=pk))
