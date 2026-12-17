"""Formun doldurulan sayfası (herkese açık, giriş gerektirmez; PANEL.md §8, §9; K-33, K-34).

- Yalnızca onaylanmış formlar görünür. Taslak ve onay bekleyen form 404 verir (varlığı sızmasın).
- Spam: gizli tuzak alanı, imzalı "sayfa açılış zamanı" (çok hızlı gönderim reddedilir) ve Valkey'de
  IP başına kısa süreli sayaç. IP adresi veritabanına yazılmaz; sayaç anahtarı IP'nin tuzlu özetidir.
- Gönderen kişiye otomatik e-posta gönderilmez (kullanıcı kararı, 2026-11-29).
- Gönderimden sonra tarayıcıya imzalı bir çerez bırakılır (yalnızca yanıt kimliği). Form tek yanıt
  kabul ediyorsa kişi yeniden geldiğinde form yerine kayıt sonrası mesaj ve bağlantı gösterilir.
"""

import hashlib
import logging
import time

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from . import servisler
from .dosyalar import ek_yaniti
from .cevap import ACIK_RIZA_ANAHTARI, AYDINLATMA_ANAHTARI, DIGER_DEGERI, DIGER_EKI
from .gorunum import alanlari_hazirla, bagimsiz_ekler
from .models import Form, FormDurumu, FormEki, Yanit

kayitci = logging.getLogger(__name__)

TUZAK_ALANI = "web_sitesi"  # insanlara gizli; dolduran bot sayılır
ZAMAN_ALANI = "acilis_imzasi"
EN_KISA_SURE = 3  # saniye: sayfa açıldıktan bu kadar önce gelen gönderim bottur
EN_UZUN_SURE = 6 * 60 * 60
CEREZ_TUZU = "diyak.kayit"


def _gorunur_form(slug: str) -> Form:
    form = get_object_or_404(Form.objects.select_related("etkinlik", "aydinlatma_metni"), slug=slug)
    if form.durum not in (FormDurumu.ACIK, FormDurumu.KAPALI):
        raise Http404
    return form


def _ek_adresi(ek: FormEki) -> str:
    return reverse("kayit:ek", args=[ek.form.slug, ek.pk])


def _cerez_adi(form: Form) -> str:
    return f"kayit_{form.pk}"


def _hatirlanan_yanit(request, form: Form) -> Yanit | None:
    try:
        pk = request.get_signed_cookie(_cerez_adi(form), salt=CEREZ_TUZU)
    except (KeyError, signing.BadSignature):
        return None
    return Yanit.objects.filter(pk=pk, form=form).first()


def istemci_ip(request) -> str:
    """Ziyaretçinin IP'si: canlıda Caddy'nin yazdığı başlıktan, yerelde bağlantının adresinden.

    Başlık tanımlı ama boşsa (Caddy dışından gelen istek) REMOTE_ADDR'ye dönülür.
    """
    if settings.ISTEMCI_IP_BASLIGI:
        deger = request.META.get(settings.ISTEMCI_IP_BASLIGI, "").strip()
        if deger:
            return deger
    return request.META.get("REMOTE_ADDR", "")


def _ip_sinirini_as(request, form: Form) -> bool:
    """IP ve form başına kısa pencerede sayaç (K-28). Valkey erişilemezse gönderim engellenmez.

    Kampüs ve yurt ağlarında yüzlerce öğrenci aynı IP'den çıkar; form ilk paylaşıldığında hepsi
    birkaç dakika içinde gönderebilir. Bu yüzden sınır yüksektir ve yalnızca kaba saldırıyı durdurur;
    botları asıl tuzak alan ve açılış zamanı imzası ayıklar. Değerler ayardan değiştirilebilir.
    """
    ip = istemci_ip(request)
    ozet = hashlib.sha256(f"{settings.SECRET_KEY}:{ip}".encode()).hexdigest()[:32]
    anahtar = f"kayit:ip:{form.pk}:{ozet}"
    try:
        cache.add(anahtar, 0, timeout=settings.KAYIT_IP_PENCERESI)
        return cache.incr(anahtar) > settings.KAYIT_IP_SINIRI
    except Exception:  # noqa: BLE001 — sayaç yoksa kayıt yine alınır
        kayitci.warning("Kayıt sayacına ulaşılamadı; istek sınırı uygulanmadı.")
        return False


def _bot_mu(request) -> bool:
    if request.POST.get(TUZAK_ALANI):
        return True
    try:
        acilis = signing.loads(request.POST.get(ZAMAN_ALANI, ""), salt=CEREZ_TUZU, max_age=EN_UZUN_SURE)
    except signing.BadSignature:
        return True
    return time.time() - float(acilis) < EN_KISA_SURE


def _alanlar_ve_degerler(form: Form, veri=None, hatalar=None) -> list[dict]:
    """Şablon için sorular; hata sonrası girilen değerler ve hata iletileri eklenir."""
    hatalar = hatalar or {}
    alanlar = alanlari_hazirla(form.alanlar, form.ekler.all(), _ek_adresi)
    for a in alanlar:
        a["hatalar"] = hatalar.get(a["id"], [])
        if veri is not None:
            a["secilenler"] = veri.getlist(a["id"])
            a["deger"] = veri.get(a["id"], "")
            a["diger_deger"] = veri.get(a["id"] + DIGER_EKI, "")
        else:
            a["secilenler"], a["deger"], a["diger_deger"] = [], "", ""
    return alanlar


@require_http_methods(["GET", "HEAD", "POST"])  # HEAD: izleme servisi (UptimeRobot)
def form_sayfasi(request, slug: str):
    form = _gorunur_form(slug)
    hatirlanan = _hatirlanan_yanit(request, form)
    if hatirlanan is not None and not form.coklu_yanit:
        return render(request, "kayit/tamam.html", {"form": form, "yanit": hatirlanan, "tekrar": True})
    if not form.acik_mi():
        acilmadi = form.durum == FormDurumu.ACIK and form.acilis is not None and form.acilis > timezone.now()
        return render(request, "kayit/kapali.html", {"form": form, "acilmadi": acilmadi})

    hatalar = {}
    if request.method == "POST":
        if _bot_mu(request):
            # Bota başarı gibi görünür, hiçbir şey kaydedilmez.
            return render(request, "kayit/tamam.html", {"form": form, "yanit": None})
        if _ip_sinirini_as(request, form):
            hatalar = {"__all__": ["Kısa sürede çok fazla gönderim yapıldı. Lütfen bir süre sonra yeniden deneyin."]}
        else:
            try:
                yanit = servisler.kayit_al(form, request.POST)
            except servisler.KayitKapali:
                return render(request, "kayit/kapali.html", {"form": form})
            except ValidationError as hata:
                hatalar = hata.message_dict
            else:
                sonuc = redirect("kayit:tamam", slug=form.slug)
                sonuc.set_signed_cookie(
                    _cerez_adi(form), yanit.pk, salt=CEREZ_TUZU, max_age=365 * 24 * 3600,
                    httponly=True, samesite="Lax", secure=request.is_secure(),
                )
                return sonuc

    return render(
        request,
        "kayit/form.html",
        {
            "form": form,
            "alanlar": _alanlar_ve_degerler(form, request.POST if request.method == "POST" else None, hatalar),
            "bagimsiz_ekler": [(e, _ek_adresi(e)) for e in bagimsiz_ekler(form)],
            "genel_hatalar": hatalar.get("__all__", []),
            "aydinlatma_hatasi": hatalar.get(AYDINLATMA_ANAHTARI, []),
            "hata_var": bool(hatalar),
            "aydinlatma_isaretli": request.POST.get(AYDINLATMA_ANAHTARI) == "on",
            "acik_riza_isaretli": request.POST.get(ACIK_RIZA_ANAHTARI) == "on",
            "tuzak_alani": TUZAK_ALANI,
            "zaman_alani": ZAMAN_ALANI,
            "acilis_imzasi": signing.dumps(str(time.time()), salt=CEREZ_TUZU),
            "diger_degeri": DIGER_DEGERI,
            "diger_eki": DIGER_EKI,
            "kontenjan_doldu": form.kayit_usulu == "ilk_gelen" and form.kontenjan_doldu(),
        },
        status=400 if hatalar else 200,
    )


def tamam(request, slug: str):
    form = _gorunur_form(slug)
    yanit = _hatirlanan_yanit(request, form)
    if yanit is None:
        return redirect("kayit:form", slug=slug)
    return render(request, "kayit/tamam.html", {"form": form, "yanit": yanit})


def ek(request, slug: str, ek_pk: int):
    form = _gorunur_form(slug)
    return ek_yaniti(get_object_or_404(FormEki, pk=ek_pk, form=form))

