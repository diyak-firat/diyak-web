"""Form işlemleri. Yetki ve işlem kaydı burada; görünümler yalnızca bu fonksiyonları çağırır.

Düzenleme kuralı (duyurularla aynı, PANEL.md §8):
- Taslağı Editör ve Yönetim Kurulu düzenler.
- Onay bekleyen form düzenlenmez; önce geri çekilir veya düzeltme istenir.
- Açık veya kapalı formu yalnızca Yönetim Kurulu düzenler; her düzenleme işlem kaydına
  "yayımlama" olarak düşer. Yanıt geldiyse yalnızca soru eklenebilir ve etiketler düzeltilebilir (§7).
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.yetki import icerik_hazirlayabilir_mi, onaylayabilir_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from . import dosyalar
from .models import Form, FormDurumu, FormEki

AYAR_ALANLARI = (
    "baslik", "aciklama", "etkinlik", "acilis", "kapanis", "kontenjan", "kayit_usulu", "coklu_yanit",
    "tekil_alan", "aydinlatma_metni", "saklama_gun", "acik_riza_gerekli", "acik_riza_metni",
    "tesekkur_mesaji", "tesekkur_baglantisi", "alanlar",
)
EN_FAZLA_EK = 5


def duzenleyebilir_mi(kullanici, form: Form | None = None) -> bool:
    if form is None or form.durum == FormDurumu.TASLAK:
        return icerik_hazirlayabilir_mi(kullanici)
    if form.durum in (FormDurumu.ACIK, FormDurumu.KAPALI):
        return onaylayabilir_mi(kullanici)
    return False


def sahibi_mi(kullanici, form: Form) -> bool:
    return form.pk is not None and form.sahipler.filter(pk=kullanici.pk).exists()


def kaydet_form(kullanici, veri: dict, form: Form | None = None, sahipler=None, kapak=None, kapak_kaldir=False) -> Form:
    """Yeni form açar veya var olanı günceller. ``veri``: AYAR_ALANLARI'ndan gelenler."""
    if not duzenleyebilir_mi(kullanici, form):
        raise PermissionDenied("Bu formu düzenleme yetkiniz yok.")
    with transaction.atomic():
        if form is None:
            form = Form(olusturan=kullanici)
        else:
            form = Form.objects.select_for_update().get(pk=form.pk)
            if not duzenleyebilir_mi(kullanici, form):
                raise PermissionDenied("Bu formu düzenleme yetkiniz yok.")
        etkinlik = veri.get("etkinlik", form.etkinlik if form.etkinlik_id else None)
        if etkinlik is not None and etkinlik.iptal_tarihi is not None and etkinlik.pk != form.etkinlik_id:
            raise ValidationError({"etkinlik": "İptal edilmiş etkinliğe form bağlanamaz."})
        for alan in AYAR_ALANLARI:
            if alan in veri:
                setattr(form, alan, veri[alan])
        if kapak is not None:
            form.kapak_gorseli = dosyalar.gorsel_isle(kapak, dosyalar.KAPAK_GENISLIGI)
        elif kapak_kaldir:
            form.kapak_gorseli = ""
        acikti = form.pk is not None and form.durum in (FormDurumu.ACIK, FormDurumu.KAPALI)
        form.save()
        if sahipler:
            form.sahipler.set(sahipler)
        if not form.sahipler.exists():
            form.sahipler.add(kullanici)
        if acikti:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=form, ayrinti={"yayindaki_duzenleme": True})
    return form


def kapatabilir_mi(kullanici, form: Form) -> bool:
    if form.durum != FormDurumu.ACIK:
        return False
    return onaylayabilir_mi(kullanici) or (sahibi_mi(kullanici, form) and icerik_hazirlayabilir_mi(kullanici))


def erken_kapat(kullanici, form: Form) -> Form:
    with transaction.atomic():
        form = Form.objects.select_for_update().get(pk=form.pk)
        if not kapatabilir_mi(kullanici, form):
            raise PermissionDenied("Bu formu kapatma yetkiniz yok.")
        form.durum = FormDurumu.KAPALI
        simdi = timezone.now()
        if form.kapanis is None or form.kapanis > simdi:
            # Erken kapatılan formun kapanışı bugündür; saklama süresi buradan hesaplanır.
            form.kapanis = simdi
            if form.acilis is not None and form.acilis >= simdi:
                form.acilis = None
        form.save()
        kaydet(Eylem.FORM_KAPAMA, kullanici=kullanici, nesne=form)
    return form


def silebilir_mi(kullanici, form: Form) -> bool:
    """Yalnızca hiç onaylanmamış ve yanıtı olmayan taslak silinir; açılmış formlar kapatılır."""
    if form.durum != FormDurumu.TASLAK or form.onaylayan_id is not None or form.yanitlar.exists():
        return False
    return (form.olusturan_id == kullanici.pk and icerik_hazirlayabilir_mi(kullanici)) or onaylayabilir_mi(kullanici)


def sil(kullanici, form: Form) -> None:
    with transaction.atomic():
        form = Form.objects.select_for_update().get(pk=form.pk)
        if not silebilir_mi(kullanici, form):
            raise PermissionDenied("Bu formu silme yetkiniz yok.")
        kaydet(Eylem.SILME, kullanici=kullanici, nesne=form)
        form.delete()


def ek_ekle(kullanici, form: Form, dosya, ad: str) -> FormEki:
    if not duzenleyebilir_mi(kullanici, form):
        raise PermissionDenied("Bu formu düzenleme yetkiniz yok.")
    if form.ekler.count() >= EN_FAZLA_EK:
        raise ValidationError(f"Bir forma en fazla {EN_FAZLA_EK} PDF eklenebilir.")
    ad = " ".join((ad or "").split())[:150] or "Ek"
    return FormEki.objects.create(form=form, ad=ad, dosya=dosyalar.pdf_dogrula(dosya), sira=form.ekler.count())


def ek_sil(kullanici, ek: FormEki) -> None:
    if not duzenleyebilir_mi(kullanici, ek.form):
        raise PermissionDenied("Bu formu düzenleme yetkiniz yok.")
    if kullanan := [a["etiket"] for a in ek.form.alanlar["alanlar"] if a.get("ek") == ek.pk]:
        raise ValidationError(f"Bu PDF “{kullanan[0]}” sorusuna bağlı; önce sorudan kaldırın.")
    ek.delete()


# --- Kayıt (formun doldurulan sayfası, PANEL.md §8) -------------------------


class KayitKapali(Exception):
    """Form yanıt almıyor (kapandı, açılmadı)."""


def kayit_al(form: Form, veri) -> "Yanit":
    """Gönderilen veriyi doğrular ve yanıtı kaydeder. Hata varsa ``ValidationError({alan: [...]})``.

    Kontenjan, kapanış ve tek yanıt denetimi form satırı kilitlenerek yapılır; son yerde yarış olmaz.
    Durum:
    - Başvuru ve anket: ``basvurdu``.
    - Kayıt (ilk gelen): kontenjan doluysa ``yedek``, değilse ``kabul``. Aynı kişi (tekil değer) yeniden
      gönderirse kontenjanda tek sayılır: yeni yanıt önceki yanıtının durumunu alır (K-33).
    """
    from .cevap import cevaplari_dogrula
    from .models import KayitUsulu, Yanit, YanitDurumu

    sonuc = cevaplari_dogrula(form, veri)
    with transaction.atomic():
        form = Form.objects.select_for_update().get(pk=form.pk)
        if not form.acik_mi():
            raise KayitKapali
        onceki = None
        if sonuc.tekil_deger is not None:
            onceki = form.yanitlar.filter(tekil_deger=sonuc.tekil_deger).order_by("-gonderim", "-pk").first()
            if onceki is not None and not form.coklu_yanit:
                alan = form.alanlar and next((a for a in form.alanlar["alanlar"] if a["id"] == form.tekil_alan), None)
                ad = (alan or {}).get("etiket", "bilgi").replace("I", "ı").replace("İ", "i").lower()
                raise ValidationError({form.tekil_alan: [f"Bu {ad} ile zaten kayıt olunmuş."]})
        if form.kayit_usulu != KayitUsulu.ILK_GELEN:
            durum = YanitDurumu.BASVURDU
        elif onceki is not None and onceki.durum in (YanitDurumu.KABUL, YanitDurumu.YEDEK):
            durum = onceki.durum
        else:
            durum = YanitDurumu.YEDEK if form.kontenjan_doldu() else YanitDurumu.KABUL
        return Yanit.objects.create(
            form=form,
            cevaplar=sonuc.cevaplar,
            tekil_deger=sonuc.tekil_deger,
            aydinlatma_surumu=form.aydinlatma_metni,
            acik_riza=sonuc.acik_riza,
            durum=durum,
        )
