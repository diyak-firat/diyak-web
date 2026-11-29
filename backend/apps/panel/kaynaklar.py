"""Kaynaklar ekranları (PANEL.md §5, §8 "Kaynaklar", K-36). Kurallar apps.kaynaklar.servisler ve
apps.onay.akis'tedir; burada yalnızca çağrılır. Değişiklikler yalnızca POST ile yapılır (CSRF korumalı).
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts import yetki
from apps.formlar.dosyalar import pdf_yaniti
from apps.kaynaklar import servisler
from apps.kaynaklar.models import TUR_BASLIKLARI, Durum, IstekDurumu, Kaynak, SilmeIstegi, SiraIstegi, Tur
from apps.onay import akis

from .erisim import panel_gerekli
from .eposta import (
    duzeltme_epostasi_gonder,
    onay_epostasi_gonder,
    silme_istegi_epostasi_gonder,
    silme_karari_epostasi_gonder,
    sira_karari_epostasi_gonder,
)
from .forms import BAGLANTI_ADI_ONERILERI, DuzeltmeFormu, KaynakFormu, SilmeIstegiFormu, SiraIstegiReddiFormu

goruntuleyen = panel_gerekli(yetki.icerigi_gorebilir_mi)
hazirlayan = panel_gerekli(yetki.icerik_hazirlayabilir_mi)
onaylayan = panel_gerekli(yetki.onaylayabilir_mi)
baskan_yardimcisi = panel_gerekli(yetki.baskan_veya_yardimcisi_mi)

TUR = "kaynak"
ADRES = "panel:kaynak"


def _hata_mesaji(request, hata: ValidationError) -> None:
    for m in hata.messages:
        messages.error(request, m)


# --- Liste ------------------------------------------------------------------


@goruntuleyen
def liste(request):
    durum = request.GET.get("durum", "")
    kaynaklar = Kaynak.objects.select_related("olusturan")
    if durum in Durum.values:
        kaynaklar = kaynaklar.filter(durum=durum)
    else:
        durum = ""
    # Yayındakiler sitedeki sırayla, diğerleri son değişikliğe göre.
    kaynaklar = sorted(kaynaklar, key=lambda k: (k.durum != Durum.YAYINDA, k.sira if k.durum == Durum.YAYINDA else 0, -k.guncelleme.timestamp()))
    gruplar = [
        {
            "tur": tur,
            "baslik": TUR_BASLIKLARI[tur],
            "kaynaklar": [k for k in kaynaklar if k.tur == tur],
            "sira_istegi": servisler.bekleyen_sira_istegi(tur),
            "yayindaki_sayi": servisler.yayindakiler(tur).count(),
        }
        for tur in Tur.values
    ]
    return render(
        request,
        "panel/kaynaklar/liste.html",
        {
            "gruplar": gruplar,
            "durumlar": Durum.choices,
            "secili_durum": durum,
            "yeni_yazabilir": yetki.icerik_hazirlayabilir_mi(request.user),
        },
    )


# --- Düzenleme --------------------------------------------------------------


def _baslangic(kaynak: Kaynak | None) -> dict:
    if kaynak is None:
        return {"tur": Tur.YAYIN, "pdf_adi": "PDF"}
    veri = {"tur": kaynak.tur, "baslik": kaynak.baslik, "bilgi": kaynak.bilgi, "aciklama": kaynak.aciklama, "bibtex": kaynak.bibtex, "pdf_adi": kaynak.pdf_adi}
    for i, b in enumerate(kaynak.baglantilar):
        veri[f"bag_ad_{i}"], veri[f"bag_url_{i}"] = b["ad"], b["url"]
    return veri


def _kaydet_ve_ilerle(request, form, kaynak):
    islem = request.POST.get("islem", "kaydet")
    if islem == "yayimla" and not yetki.onaylayabilir_mi(request.user):
        raise PermissionDenied
    try:
        kaynak = servisler.kaydet_kaynak(
            request.user, form.kaynak_verisi(), kaynak,
            pdf=form.cleaned_data.get("pdf"), pdf_kaldir=form.cleaned_data.get("pdf_kaldir", False),
        )
    except ValidationError as hata:
        if hasattr(hata, "error_dict"):
            for alan, hatalar in hata.message_dict.items():
                form.add_error(alan if alan in form.fields else None, hatalar)
        else:
            form.add_error("pdf", hata)
        return None
    try:
        if islem in ("onaya_gonder", "yayimla") and kaynak.durum == Durum.TASLAK:
            kaynak = akis.onaya_gonder(request.user, kaynak)
            if islem == "yayimla":
                akis.onayla(request.user, kaynak)
                messages.success(request, "Kaynak yayımlandı. Site birkaç dakika içinde güncellenir.")
            else:
                onay_epostasi_gonder(kaynak, gonderen=request.user, tur=TUR, adres_adi=ADRES)
                messages.success(request, "Kaynak Yönetim Kurulu onayına gönderildi.")
        else:
            messages.success(request, "Kaydedildi.")
    except ValidationError as hata:
        messages.success(request, "Taslak kaydedildi.")
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=kaynak.pk)


def _duzenleme_baglami(request, form, kaynak):
    return {
        "form": form,
        "kaynak": kaynak,
        "yk": yetki.onaylayabilir_mi(request.user),
        "oneriler": BAGLANTI_ADI_ONERILERI,
        "ornekler": KaynakFormu.ORNEKLER,
        **(_silme_baglami(request, kaynak) if kaynak else {}),
    }


@hazirlayan
def yeni(request):
    form = KaynakFormu(request.POST or None, request.FILES or None, initial=_baslangic(None))
    if request.method == "POST" and form.is_valid():
        if (yanit := _kaydet_ve_ilerle(request, form, None)) is not None:
            return yanit
    return render(request, "panel/kaynaklar/duzenle.html", _duzenleme_baglami(request, form, None))


@goruntuleyen
def detay(request, pk: int):
    kaynak = get_object_or_404(Kaynak.objects.select_related("olusturan", "onaylayan"), pk=pk)
    if servisler.duzenleyebilir_mi(request.user, kaynak):
        form = KaynakFormu(request.POST or None, request.FILES or None, initial=_baslangic(kaynak))
        if request.method == "POST" and form.is_valid():
            if (yanit := _kaydet_ve_ilerle(request, form, kaynak)) is not None:
                return yanit
        return render(request, "panel/kaynaklar/duzenle.html", _duzenleme_baglami(request, form, kaynak))
    if request.method == "POST":
        raise PermissionDenied
    k = request.user
    return render(
        request,
        "panel/kaynaklar/goruntule.html",
        {
            "kaynak": kaynak,
            "onaylayabilir": kaynak.durum == Durum.ONAY_BEKLIYOR and yetki.onaylayabilir_mi(k),
            "geri_cekebilir": kaynak.durum == Durum.ONAY_BEKLIYOR
            and (yetki.onaylayabilir_mi(k) or (kaynak.olusturan_id == k.pk and yetki.icerik_hazirlayabilir_mi(k))),
            "duzeltme_formu": DuzeltmeFormu(),
            "surum": akis.surum(kaynak),
            **_silme_baglami(request, kaynak),
        },
    )


@goruntuleyen
def pdf_indir(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    if not kaynak.pdf:
        raise Http404
    return pdf_yaniti(kaynak.pdf, kaynak.slug, "kaynak")


# --- Onay akışı ---------------------------------------------------------------


@require_POST
@hazirlayan
def onaya_gonder(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    try:
        kaynak = akis.onaya_gonder(request.user, kaynak)
        onay_epostasi_gonder(kaynak, gonderen=request.user, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Kaynak Yönetim Kurulu onayına gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@onaylayan
def onayla(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    try:
        akis.onayla(request.user, kaynak, okunan_surum=request.POST.get("surum"))
        messages.success(request, "Onaylandı ve yayımlandı. Site birkaç dakika içinde güncellenir.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@onaylayan
def duzeltme_iste(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    form = DuzeltmeFormu(request.POST)
    if not form.is_valid():
        messages.error(request, "Neyin düzeltilmesi gerektiğini yazın.")
        return redirect(ADRES, pk=pk)
    try:
        kaynak = akis.duzeltme_iste(request.user, kaynak, form.cleaned_data["not_"])
        duzeltme_epostasi_gonder(kaynak, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Kaynak düzeltme notuyla hazırlayana geri gönderildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@require_POST
@goruntuleyen
def geri_cek(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    try:
        akis.geri_cek(request.user, kaynak)
        messages.success(request, "Onay isteği geri çekildi. Kaynak taslağa döndü; düzenleyip yeniden onaya gönderebilirsiniz.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


@onaylayan
def yayindan_kaldir(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk, durum=Durum.YAYINDA)
    if request.method == "POST":
        servisler.yayindan_kaldir(request.user, kaynak)
        messages.success(request, "Kaynak yayından kaldırıldı. Site birkaç dakika içinde güncellenir.")
        return redirect(ADRES, pk=pk)
    return render(
        request,
        "panel/kaynaklar/onay_adimi.html",
        {
            "kaynak": kaynak,
            "baslik": "Yayından kaldır",
            "metin": "Kaynak sitedeki listeden kalkar. Daha sonra düzenleyip yeniden onaya gönderebilirsiniz; "
            "yeniden yayımlanınca türünün sonuna eklenir.",
            "dugme": "Yayından kaldır",
        },
    )


# --- Silme --------------------------------------------------------------------


def _silme_baglami(request, kaynak: Kaynak) -> dict:
    k = request.user
    istek = servisler.bekleyen_silme_istegi(kaynak)
    karar = istek is not None and yetki.baskan_veya_yardimcisi_mi(k)
    return {
        "silme_adresi": reverse("panel:kaynak_silme_onayla", args=[kaynak.pk, istek.pk]) if karar
        else reverse("panel:kaynak_sil", args=[kaynak.pk]),
        "silebilir": servisler.dogrudan_silebilir_mi(k, kaynak),
        "silme_istegi_gonderebilir": servisler.silme_istegi_gonderebilir_mi(k, kaynak),
        "bekleyen_silme": istek,
        "silme_karari_verebilir": karar,
    }


@hazirlayan
def sil(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    if not servisler.dogrudan_silebilir_mi(request.user, kaynak):
        raise PermissionDenied
    if request.method == "POST":
        istek = servisler.bekleyen_silme_istegi(kaynak)
        servisler.sil(request.user, kaynak)
        if istek is not None:
            silme_karari_epostasi_gonder(istek.isteyen, kaynak.baslik, onaylandi=True)
        messages.success(request, "Silindi.")
        return redirect("panel:kaynaklar")
    # JavaScript kapalıysa onay penceresi yerine bu sayfa açılır.
    return render(request, "panel/kaynaklar/silme_onayi.html", {"kaynak": kaynak, **_silme_baglami(request, kaynak)})


@hazirlayan
def silme_istegi(request, pk: int):
    kaynak = get_object_or_404(Kaynak, pk=pk)
    if not servisler.silme_istegi_gonderebilir_mi(request.user, kaynak):
        raise PermissionDenied
    form = SilmeIstegiFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        istek = servisler.silme_istegi_gonder(request.user, kaynak, form.cleaned_data["gerekce"])
        silme_istegi_epostasi_gonder(istek, nesne=kaynak, tur=TUR, adres_adi=ADRES)
        messages.success(request, "Silme isteği Başkan ve Başkan Yardımcısı'na gönderildi.")
        return redirect(ADRES, pk=pk)
    return render(request, "panel/kaynaklar/silme_istegi.html", {"kaynak": kaynak, "form": form})


@require_POST
@baskan_yardimcisi
def silme_istegini_onayla(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi.objects.select_related("kaynak", "isteyen"), pk=istek_pk, kaynak_id=pk)
    isteyen, baslik = istek.isteyen, istek.kaynak.baslik
    try:
        servisler.silme_istegini_onayla(request.user, istek)
    except ValidationError as hata:
        _hata_mesaji(request, hata)
        return redirect(ADRES, pk=pk)
    silme_karari_epostasi_gonder(isteyen, baslik, onaylandi=True)
    messages.success(request, "Silindi.")
    return redirect("panel:kaynaklar")


@require_POST
@baskan_yardimcisi
def silme_istegini_reddet(request, pk: int, istek_pk: int):
    istek = get_object_or_404(SilmeIstegi, pk=istek_pk, kaynak_id=pk)
    try:
        istek = servisler.silme_istegini_reddet(request.user, istek, request.POST.get("not", ""))
        silme_karari_epostasi_gonder(istek.isteyen, istek.kaynak.baslik, onaylandi=False)
        messages.success(request, "Silme isteği reddedildi; isteyen kişiye bildirildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect(ADRES, pk=pk)


# --- Sıra -----------------------------------------------------------------------


def _tur_veya_404(tur: str) -> str:
    if tur not in Tur.values:
        raise Http404
    return tur


def _gonderilen_sira(request, mevcut: list[Kaynak]) -> list[int]:
    """Satırların sıra numaralarından yeni sırayı çıkarır. Numaralar 1..n arasında ve her biri bir kez
    kullanılmalı; aynı numara iki satırda olursa hangisinin önde olacağı belli olmadığı için reddedilir.

    Sürükle-bırak ekranında numaraları betik yazar; JavaScript kapalıyken kişi elle yazar.
    """
    numaralar = {}
    for k in mevcut:
        try:
            numaralar[k.pk] = int(request.POST.get(f"sira_{k.pk}", ""))
        except ValueError as hata:
            raise ValidationError("Her satırın sırasına bir sayı yazın.") from hata
    if sorted(numaralar.values()) != list(range(1, len(mevcut) + 1)):
        raise ValidationError(
            f"Sıra numaraları 1'den {len(mevcut)}'e kadar olmalı ve her numara bir kez kullanılmalı "
            "(ör. iki satırın yerini değiştirmek için 1 ile 2'yi takas edin)."
        )
    return sorted(numaralar, key=numaralar.get)


@hazirlayan
def sira(request, tur: str):
    tur = _tur_veya_404(tur)
    k = request.user
    mevcut = list(servisler.yayindakiler(tur))
    if request.method == "POST":
        try:
            yeni = _gonderilen_sira(request, mevcut)
            if request.POST.get("islem") == "kaydet":
                servisler.sirayi_kaydet(k, tur, yeni)
                messages.success(request, "Sıra kaydedildi. Site birkaç dakika içinde güncellenir.")
                return redirect("panel:kaynaklar")
            istek = servisler.sira_istegi_gonder(k, tur, yeni)
        except ValidationError as hata:
            _hata_mesaji(request, hata)
            return redirect("panel:kaynak_sira", tur=tur)
        onay_epostasi_gonder(istek, gonderen=k, tur="sıralama isteği", adres_adi="panel:kaynak_sira_istegi")
        messages.success(request, "Sıralama isteği Yönetim Kurulu onayına gönderildi.")
        return redirect("panel:kaynak_sira_istegi", pk=istek.pk)
    return render(
        request,
        "panel/kaynaklar/sira.html",
        {
            "tur": tur,
            "baslik": TUR_BASLIKLARI[tur],
            "kaynaklar": mevcut,
            "yk": yetki.onaylayabilir_mi(k),
            "bekleyen": servisler.bekleyen_sira_istegi(tur),
        },
    )


@goruntuleyen
def sira_istegi(request, pk: int):
    istek = get_object_or_404(SiraIstegi.objects.select_related("isteyen", "karar_veren"), pk=pk)
    if istek.durum == IstekDurumu.BEKLIYOR:
        servisler.bekleyen_sira_istegi(istek.tur)  # liste değiştiyse geçersiz sayar
        istek.refresh_from_db()
    adlar = {k.pk: k for k in Kaynak.objects.filter(pk__in=set(istek.eski) | set(istek.yeni))}
    satirlar = []
    for i, pk_ in enumerate(istek.yeni):
        eski_yer = istek.eski.index(pk_) + 1 if pk_ in istek.eski else None
        satirlar.append({"yeni": i + 1, "eski": eski_yer, "kaynak": adlar.get(pk_), "degisti": eski_yer != i + 1})
    return render(
        request,
        "panel/kaynaklar/sira_istegi.html",
        {
            "istek": istek,
            "tur_basligi": TUR_BASLIKLARI[istek.tur],
            "satirlar": satirlar,
            "karar_verebilir": istek.durum == IstekDurumu.BEKLIYOR and yetki.onaylayabilir_mi(request.user),
            "ret_formu": SiraIstegiReddiFormu(),
        },
    )


@require_POST
@onaylayan
def sira_istegini_onayla(request, pk: int):
    istek = get_object_or_404(SiraIstegi, pk=pk)
    try:
        servisler.sira_istegini_onayla(request.user, istek)
        messages.success(request, "Sıra onaylandı. Site birkaç dakika içinde güncellenir.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:kaynak_sira_istegi", pk=pk)


@require_POST
@onaylayan
def sira_istegini_reddet(request, pk: int):
    istek = get_object_or_404(SiraIstegi, pk=pk)
    form = SiraIstegiReddiFormu(request.POST)
    if not form.is_valid():
        messages.error(request, "Neden reddettiğinizi yazın.")
        return redirect("panel:kaynak_sira_istegi", pk=pk)
    try:
        istek = servisler.sira_istegini_reddet(request.user, istek, form.cleaned_data["not_"])
        sira_karari_epostasi_gonder(istek)
        messages.success(request, "Sıralama isteği reddedildi; isteyen kişiye bildirildi.")
    except ValidationError as hata:
        _hata_mesaji(request, hata)
    return redirect("panel:kaynak_sira_istegi", pk=pk)


def ana_ekran_ozeti(k) -> dict:
    """Ana ekrandaki "Onay bekleyenler" ve "Taslaklarım" için kaynak satırları."""
    yk = yetki.onaylayabilir_mi(k)
    return {
        "kaynak_bekleyenler": Kaynak.objects.filter(durum=Durum.ONAY_BEKLIYOR).order_by("guncelleme") if yk else [],
        "sira_istekleri": [i for t in Tur.values if (i := servisler.bekleyen_sira_istegi(t))] if yk else [],
        "kaynak_silme_istekleri": SilmeIstegi.objects.filter(durum=IstekDurumu.BEKLIYOR).select_related("kaynak", "isteyen")
        if yetki.baskan_veya_yardimcisi_mi(k) else [],
        "kaynak_taslaklarim": Kaynak.objects.filter(olusturan=k, durum__in=[Durum.TASLAK, Durum.ONAY_BEKLIYOR]).order_by("-guncelleme")
        if yetki.icerik_hazirlayabilir_mi(k) else [],
    }
