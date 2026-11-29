"""Formlar ekranları: liste, form oluşturucu, onay (kontrol listesiyle), paylaşım (PANEL.md §5, §7, §8).

Kurallar apps.formlar.servisler, apps.formlar.models ve apps.onay.akis'tedir; burada yalnızca çağrılır.
Yanıt içeriği bu ekranlarda gösterilmez (yanıt tablosu A5).
"""

import io
import json
from datetime import timedelta

import segno
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, F, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts import yetki
from apps.accounts.models import Rol, RolAtamasi
from apps.duyurular.models import Duyuru, Etiket
from apps.etkinlikler.models import Etkinlik
from apps.formlar import dosyalar, servisler
from apps.formlar import yanitlar as yanit_kurallari
from apps.formlar.dosyalar import ek_yaniti
from apps.formlar.gorunum import alanlari_hazirla, bagimsiz_ekler
from apps.formlar.models import DUGME_YAZISI, VARSAYILAN_TESEKKUR, AydinlatmaMetni, Form, FormDurumu, FormEki
from apps.formlar.sema import (
    BICIMLER,
    SECIMLI_TURLER,
    TARIH_KIPLERI,
    TUR_ADLARI,
    VARSAYILAN_TEKIL_ALAN,
    varsayilan_tanim,
)
from apps.onay import akis

from .erisim import panel_gerekli
from .eposta import duzeltme_epostasi_gonder, onay_epostasi_gonder
from .forms import DuzeltmeFormu, FormAyarFormu, FormEkiFormu, FormOnayFormu

goruntuleyen = panel_gerekli(yetki.icerigi_gorebilir_mi)
hazirlayan = panel_gerekli(yetki.icerik_hazirlayabilir_mi)
onaylayan = panel_gerekli(yetki.onaylayabilir_mi)

EPOSTA_ADI = {"tur": "form", "adres_adi": "panel:form"}


def _hatalar(request, hata: ValidationError) -> None:
    for m in hata.messages:
        messages.error(request, m)


def _secilebilir_etkinlikler(form: Form | None = None):
    """Etkinlik duyurusu olan, iptal edilmemiş, son bir yılın ve gelecekteki etkinlikler."""
    sinir = timezone.now() - timedelta(days=365)
    sorgu = Etkinlik.objects.filter(
        iptal_tarihi__isnull=True, baslangic__gte=sinir, duyurular__etiket=Etiket.ETKINLIK
    )
    if form is not None and form.etkinlik_id:
        sorgu = sorgu | Etkinlik.objects.filter(pk=form.etkinlik_id)
    return sorgu.distinct().order_by("-baslangic")


def _sahip_adaylari():
    kimlikler = RolAtamasi.objects.etkin().filter(rol__in=[Rol.EDITOR, Rol.YONETIM_KURULU]).values("kullanici")
    return get_user_model().objects.filter(pk__in=kimlikler, is_active=True).order_by("first_name", "email")


def _ayar_formu(request, form: Form | None, baslangic: dict | None = None):
    return FormAyarFormu(
        request.POST or None,
        request.FILES or None,
        initial=baslangic,
        etkinlikler=_secilebilir_etkinlikler(form),
        sahip_adaylari=_sahip_adaylari(),
    )


def _baslangic(form: Form) -> dict:
    veri = {alan: getattr(form, alan) for alan in servisler.AYAR_ALANLARI if alan not in ("etkinlik", "aydinlatma_metni", "alanlar")}
    veri["etkinlik"] = form.etkinlik_id
    veri["aydinlatma_metni"] = form.aydinlatma_metni_id
    veri["alanlar"] = json.dumps(form.alanlar, ensure_ascii=False)
    veri["sahipler"] = list(form.sahipler.values_list("pk", flat=True))
    return veri


def _olusturucu_verisi(form: Form | None) -> dict:
    """Form oluşturucu betiğine (formlar.js) giden sabitler."""
    kilitli = [a["id"] for a in form.alanlar["alanlar"]] if form is not None and form.yanitlar.exists() else []
    return {
        "turler": TUR_ADLARI,
        "secimli": sorted(SECIMLI_TURLER),
        "bicimler": BICIMLER,
        "kipler": TARIH_KIPLERI,
        "kilitli": kilitli,
        "ekler": [
            {"id": e.pk, "ad": e.ad, "adres": reverse("panel:form_ek_indir", args=[form.pk, e.pk])} for e in form.ekler.all()
        ]
        if form is not None
        else [],
        "aydinlatma": {
            str(m.pk): {"baslik": m.baslik, "metin": m.metin, "kaynak": m.kaynak_adresi}
            for m in AydinlatmaMetni.objects.all()
        },
        "dugmeler": {k: v for k, v in DUGME_YAZISI.items()},
        "tesekkurler": {k: v for k, v in VARSAYILAN_TESEKKUR.items()},
        "medya": settings.MEDIA_URL,
    }


@goruntuleyen
def liste(request):
    formlar = (
        Form.objects.select_related("etkinlik")
        .annotate(yanit_sayisi=Count("yanitlar"))
        .order_by("-guncelleme")
    )
    durum = request.GET.get("durum", "")
    if durum in FormDurumu.values:
        formlar = formlar.filter(durum=durum)
    else:
        durum = ""
    k = request.user
    if yetki.onaylayabilir_mi(k) or yetki.rolu_var(k, Rol.DANISMAN):
        yanit_gorulen = None  # hepsi
    elif yetki.icerik_hazirlayabilir_mi(k):
        yanit_gorulen = set(Form.objects.filter(sahipler=k).values_list("pk", flat=True))
    else:
        yanit_gorulen = set()
    return render(
        request,
        "panel/formlar/liste.html",
        {
            "yanit_gorulen": yanit_gorulen,
            "formlar": formlar,
            "durumlar": FormDurumu.choices,
            "secili_durum": durum,
            "yeni_yazabilir": yetki.icerik_hazirlayabilir_mi(request.user),
        },
    )


def _kaydet_ve_ilerle(request, ayar, form):
    islem = request.POST.get("islem", "kaydet")
    try:
        form = servisler.kaydet_form(
            request.user,
            ayar.ayarlar(),
            form,
            sahipler=ayar.cleaned_data.get("sahipler"),
            kapak=ayar.cleaned_data.get("kapak"),
            kapak_kaldir=ayar.cleaned_data.get("kapak_kaldir"),
        )
    except ValidationError as hata:
        if hasattr(hata, "error_dict"):
            for alan, liste in hata.message_dict.items():
                hedef = alan if alan in ayar.fields else None
                for m in liste:
                    ayar.add_error(hedef, m)
        else:
            ayar.add_error(None, hata)
        return None
    if islem == "onaya_gonder" and form.durum == FormDurumu.TASLAK:
        try:
            form = akis.onaya_gonder(request.user, form)
            onay_epostasi_gonder(form, gonderen=request.user, **EPOSTA_ADI)
            messages.success(request, "Form Yönetim Kurulu onayına gönderildi.")
        except ValidationError as hata:
            messages.success(request, "Taslak kaydedildi.")
            _hatalar(request, hata)
            return redirect(reverse("panel:form", args=[form.pk]) + "#sekme-ayarlar")
        return redirect("panel:form", pk=form.pk)
    messages.success(request, "Kaydedildi.")
    # Kaydetme düğmesi 2. adımda; sayfa aynı adımda açılır.
    return redirect(reverse("panel:form", args=[form.pk]) + "#sekme-ayarlar")


@hazirlayan
def yeni(request):
    baslangic = {
        "alanlar": json.dumps(varsayilan_tanim(), ensure_ascii=False),
        "tekil_alan": VARSAYILAN_TEKIL_ALAN,
        "coklu_yanit": True,
        "aydinlatma_metni": getattr(AydinlatmaMetni.guncel(), "pk", None),
        "sahipler": [request.user.pk],
    }
    # Etkinlik duyurusundaki "Kayıt formu ekle" düğmesinden gelindiyse etkinlik hazır seçilir.
    if (duyuru_pk := request.GET.get("duyuru", "")).isdigit():
        duyuru = get_object_or_404(Duyuru.objects.select_related("etkinlik"), pk=duyuru_pk, etiket=Etiket.ETKINLIK)
        if duyuru.etkinlik and duyuru.etkinlik.iptal_tarihi is None:
            baslangic.update(etkinlik=duyuru.etkinlik_id, baslik=f"{duyuru.baslik} kaydı", kapanis=duyuru.etkinlik.baslangic)
    ayar = _ayar_formu(request, None, baslangic)
    if request.method == "POST" and ayar.is_valid():
        if (yanit := _kaydet_ve_ilerle(request, ayar, None)) is not None:
            return yanit
    return render(request, "panel/formlar/duzenle.html", _duzenleme_baglami(request, ayar, None))


def _duzenleme_baglami(request, ayar, form):
    return {
        "ayar": ayar,
        "form": form,
        "olusturucu": _olusturucu_verisi(form),
        **(_ortak_baglam(request, form) if form else {}),
    }


def _panel_ek_adresi(ek: FormEki) -> str:
    return reverse("panel:form_ek_indir", args=[ek.form_id, ek.pk])


def _ortak_baglam(request, form: Form) -> dict:
    k = request.user
    return {
        "alanlar": alanlari_hazirla(form.alanlar, form.ekler.all(), _panel_ek_adresi),
        "bagimsiz_ekler": [(e, _panel_ek_adresi(e)) for e in bagimsiz_ekler(form)],
        "yanit_gorebilir": yanit_kurallari.goruntuleyebilir_mi(k, form),
        "kapatabilir": servisler.kapatabilir_mi(k, form),
        "silebilir": servisler.silebilir_mi(k, form),
        "yanit_sayisi": form.yanitlar.count(),
        "kayit_sayisi": form.kayit_sayisi(),
        "duyuru": form.etkinlik.duyurular.first() if form.etkinlik_id else None,
    }


@goruntuleyen
def detay(request, pk: int):
    form = get_object_or_404(Form.objects.select_related("etkinlik", "aydinlatma_metni", "olusturan", "onaylayan"), pk=pk)
    if servisler.duzenleyebilir_mi(request.user, form):
        ayar = _ayar_formu(request, form, _baslangic(form))
        if request.method == "POST" and ayar.is_valid():
            if (yanit := _kaydet_ve_ilerle(request, ayar, form)) is not None:
                return yanit
        return render(request, "panel/formlar/duzenle.html", _duzenleme_baglami(request, ayar, form))
    if request.method == "POST":
        raise PermissionDenied
    k = request.user
    return render(
        request,
        "panel/formlar/goruntule.html",
        {
            "form": form,
            "onaylayabilir": form.durum == FormDurumu.ONAY_BEKLIYOR and yetki.onaylayabilir_mi(k),
            "geri_cekebilir": form.durum == FormDurumu.ONAY_BEKLIYOR
            and (yetki.onaylayabilir_mi(k) or (form.olusturan_id == k.pk and yetki.icerik_hazirlayabilir_mi(k))),
            "onay_formu": FormOnayFormu(),
            "surum": akis.surum(form),
            "duzeltme_formu": DuzeltmeFormu(),
            **_ortak_baglam(request, form),
        },
    )


@require_POST
@onaylayan
def onayla(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    if not FormOnayFormu(request.POST).is_valid():
        messages.error(request, "Onaylamak için kontrol listesindeki bütün maddeleri işaretleyin.")
        return redirect("panel:form", pk=pk)
    try:
        akis.onayla(request.user, form, okunan_surum=request.POST.get("surum"))
        messages.success(request, "Form onaylandı ve açıldı. Paylaşım bağlantısı ve karekod aşağıda.")
    except ValidationError as hata:
        _hatalar(request, hata)
    return redirect("panel:form", pk=pk)


@require_POST
@onaylayan
def duzeltme_iste(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    duzeltme = DuzeltmeFormu(request.POST)
    if not duzeltme.is_valid():
        messages.error(request, "Neyin düzeltilmesi gerektiğini yazın.")
        return redirect("panel:form", pk=pk)
    try:
        form = akis.duzeltme_iste(request.user, form, duzeltme.cleaned_data["not_"])
        duzeltme_epostasi_gonder(form, **EPOSTA_ADI)
        messages.success(request, "Form düzeltme notuyla hazırlayana geri gönderildi.")
    except ValidationError as hata:
        _hatalar(request, hata)
    return redirect("panel:form", pk=pk)


@require_POST
@hazirlayan
def onaya_gonder(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    try:
        form = akis.onaya_gonder(request.user, form)
        onay_epostasi_gonder(form, gonderen=request.user, **EPOSTA_ADI)
        messages.success(request, "Form Yönetim Kurulu onayına gönderildi.")
    except ValidationError as hata:
        _hatalar(request, hata)
    return redirect("panel:form", pk=pk)


@require_POST
@goruntuleyen
def geri_cek(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    try:
        akis.geri_cek(request.user, form)
        messages.success(request, "Onay isteği geri çekildi. Form taslağa döndü; düzenleyip yeniden onaya gönderebilirsiniz.")
    except ValidationError as hata:
        _hatalar(request, hata)
    return redirect("panel:form", pk=pk)


@require_POST
@hazirlayan
def kapat(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    servisler.erken_kapat(request.user, form)
    messages.success(request, "Form kapatıldı; yeni yanıt alınmaz.")
    return redirect("panel:form", pk=pk)


@require_POST
@hazirlayan
def sil(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    servisler.sil(request.user, form)
    messages.success(request, "Form silindi.")
    return redirect("panel:formlar")


@goruntuleyen
def karekod(request, pk: int, bicim: str):
    """Paylaşım karekodu: PNG (ekran, sosyal medya) veya SVG (afiş, baskı)."""
    form = get_object_or_404(Form, pk=pk)
    if bicim not in ("png", "svg"):
        raise Http404
    kod = segno.make(form.kayit_adresi, error="m")
    tampon = io.BytesIO()
    if bicim == "png":
        kod.save(tampon, kind="png", scale=12, border=4)
        tur = "image/png"
    else:
        kod.save(tampon, kind="svg", scale=10, border=4, xmldecl=False)
        tur = "image/svg+xml"
    yanit = HttpResponse(tampon.getvalue(), content_type=tur)
    yanit["Content-Disposition"] = f'attachment; filename="karekod-{form.slug}.{bicim}"'
    yanit["X-Content-Type-Options"] = "nosniff"
    return yanit


@require_POST
@hazirlayan
def gorsel_yukle(request):
    """Soru görseli: işlenip kaydedilir, form tanımına konacak değer döner (formlar.js)."""
    dosya = request.FILES.get("dosya")
    if dosya is None:
        return JsonResponse({"hata": "Dosya seçin."}, status=400)
    try:
        yol = dosyalar.soru_gorseli_kaydet(dosya)
    except ValidationError as hata:
        return JsonResponse({"hata": hata.messages[0]}, status=400)
    from django.core.files.storage import default_storage

    return JsonResponse({"gorsel": yol, "adres": default_storage.url(yol)})


def _json_istegi(request) -> bool:
    """Form oluşturucu (formlar.js) PDF'leri sayfadan ayrılmadan yükler ve kaldırır."""
    return "application/json" in request.headers.get("Accept", "")


@require_POST
@hazirlayan
def ek_ekle(request, pk: int):
    form = get_object_or_404(Form, pk=pk)
    ek_formu = FormEkiFormu(request.POST, request.FILES)
    hata_mesaji = None
    if not ek_formu.is_valid():
        hata_mesaji = "Ek için ad ve PDF dosyası seçin."
    else:
        try:
            ek = servisler.ek_ekle(request.user, form, ek_formu.cleaned_data["dosya"], ek_formu.cleaned_data["ad"])
        except ValidationError as hata:
            hata_mesaji = hata.messages[0]
    if _json_istegi(request):
        if hata_mesaji:
            return JsonResponse({"hata": hata_mesaji}, status=400)
        return JsonResponse({"id": ek.pk, "ad": ek.ad, "adres": _panel_ek_adresi(ek)})
    if hata_mesaji:
        messages.error(request, hata_mesaji)
    else:
        messages.success(request, "PDF eklendi.")
    return redirect(reverse("panel:form", args=[pk]) + "#belgeler")


@goruntuleyen
def ek_indir(request, pk: int, ek_pk: int):
    return ek_yaniti(get_object_or_404(FormEki, pk=ek_pk, form_id=pk))


@require_POST
@hazirlayan
def ek_sil(request, pk: int, ek_pk: int):
    ek = get_object_or_404(FormEki, pk=ek_pk, form_id=pk)
    try:
        servisler.ek_sil(request.user, ek)
    except ValidationError as hata:
        if _json_istegi(request):
            return JsonResponse({"hata": hata.messages[0]}, status=400)
        _hatalar(request, hata)
        return redirect(reverse("panel:form", args=[pk]) + "#belgeler")
    if _json_istegi(request):
        return JsonResponse({"tamam": True})
    messages.success(request, "Ek kaldırıldı.")
    return redirect(reverse("panel:form", args=[pk]) + "#belgeler")


def duyurunun_formlari(duyuru: Duyuru):
    """Duyuru ekranındaki "Kayıt formu" bölümü için."""
    if not duyuru.etkinlik_id:
        return Form.objects.none()
    return Form.objects.filter(etkinlik_id=duyuru.etkinlik_id).annotate(
        yanit_sayisi=Count("yanitlar", filter=~Q(yanitlar__durum="ret"))
    )


def ana_ekran_formlari(kullanici) -> list[dict] | None:
    """Ana ekrandaki "Açık formlar" (PANEL.md §5): doluluk ve son 7 günün yanıt sayısı.

    Yalnızca sayılar gösterilir, kişisel veri yok. Formlar listesini görenler görür; yanıt sayfasına
    bağlantı yalnızca yanıtları görmeye yetkili olana verilir.
    """
    if not yetki.icerigi_gorebilir_mi(kullanici):
        return None
    simdi = timezone.now()
    formlar = (
        Form.objects.filter(durum=FormDurumu.ACIK)
        .select_related("etkinlik")
        .annotate(
            yanit_sayisi=Count("yanitlar"),
            son_yedi_gun=Count("yanitlar", filter=Q(yanitlar__gonderim__gte=simdi - timedelta(days=7))),
        )
        .order_by(F("kapanis").asc(nulls_last=True), "pk")
    )
    hepsi = yetki.onaylayabilir_mi(kullanici) or yetki.rolu_var(kullanici, Rol.DANISMAN)
    sahibi = set() if hepsi else set(Form.objects.filter(sahipler=kullanici).values_list("pk", flat=True))
    satirlar = []
    for f in formlar:
        dolu = f.dolu_yer_sayisi() if f.kontenjan else None
        satirlar.append(
            {
                "form": f,
                "dolu": dolu,
                "yuzde": min(100, round(100 * dolu / f.kontenjan)) if f.kontenjan else None,
                "son_yedi_gun": f.son_yedi_gun,
                "acilmadi": f.acilis is not None and f.acilis > simdi,
                "yanit_gorebilir": hepsi or f.pk in sahibi,
            }
        )
    return satirlar
