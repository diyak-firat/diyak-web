"""Yanıtlar: görme, yönetme, CSV, katılmama notu, silme ve saklama süresi (PANEL.md §5, §8, §9; K-29).

Yetki (§4):
- Görür: Yönetim Kurulu (bütün formlar), Danışman (bütün formlar, yalnızca görüntüleme), formun sahibi
  (etkin Editör veya Yönetim Kurulu rolüyle). Teknik sorumlu yanıtları hiç göremez.
- Yönetir (durum, katılım, CSV): Yönetim Kurulu ve formun sahibi.
- Tek yanıtı siler (kişi talebiyle): yalnızca Yönetim Kurulu.
Görüntüleme, CSV indirme ve silme işlem kaydına yazılır; kayıtta yanıtın içeriği değil yalnızca kimliği bulunur.
"""

import csv
import io
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import Rol
from apps.accounts.yetki import icerik_hazirlayabilir_mi, onaylayabilir_mi, rolu_var
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .cevap import DIGER_EKI
from .models import Form, FormDurumu, Katilim, KayitUsulu, Yanit, YanitDurumu
from .sema import DIGER, Tur

CSV_TEHLIKELI = ("=", "+", "-", "@", "\t", "\r")


# --- Yetki --------------------------------------------------------------------


def _sahibi(kullanici, form: Form) -> bool:
    return form.sahipler.filter(pk=kullanici.pk).exists() and icerik_hazirlayabilir_mi(kullanici)


def goruntuleyebilir_mi(kullanici, form: Form) -> bool:
    return onaylayabilir_mi(kullanici) or rolu_var(kullanici, Rol.DANISMAN) or _sahibi(kullanici, form)


def yonetebilir_mi(kullanici, form: Form) -> bool:
    """Durum ve katılım işaretleme, CSV indirme."""
    return onaylayabilir_mi(kullanici) or _sahibi(kullanici, form)


def silebilir_mi(kullanici) -> bool:
    return onaylayabilir_mi(kullanici)


# --- Gösterim -----------------------------------------------------------------


def hucre(alan: dict, cevaplar: dict) -> str:
    """Bir cevabın tabloda ve CSV'de görünen düz metni."""
    deger = cevaplar.get(alan["id"])
    diger = cevaplar.get(alan["id"] + DIGER_EKI)
    if deger is None or deger == []:
        return ""
    if alan["tur"] == Tur.ONAY:
        return "Evet" if deger else "Hayır"
    if isinstance(deger, list):
        return ", ".join(f"{DIGER}: {diger}" if d == DIGER and diger else str(d) for d in deger)
    if deger == DIGER and diger:
        return f"{DIGER}: {diger}"
    return str(deger)


def katilmama_sayilari(form: Form, tekil_degerler) -> dict[str, int]:
    """Tekil değeri, başka formlarda "katılmadı" işaretli yanıtla eşleşen kişiler: {değer: form sayısı}.

    Yalnızca yanıtları görmeye yetkili kişilerin ekranında kullanılır; CSV'ye ve API'ye çıkmaz (§8).
    """
    if not form.tekil_alan:
        return {}
    satirlar = (
        Yanit.objects.filter(tekil_deger__in=[d for d in tekil_degerler if d], katilim=Katilim.KATILMADI)
        .exclude(form=form)
        .values("tekil_deger")
        .annotate(sayi=Count("form", distinct=True))
    )
    return {s["tekil_deger"]: s["sayi"] for s in satirlar}


def satirlar(form: Form, yanitlar) -> list[dict]:
    """Tablo satırları: hücreler, katılmama notu ve aynı kişinin daha yeni yanıtı olup olmadığı."""
    yanitlar = list(yanitlar)
    alanlar = form.alanlar["alanlar"]
    notlar = katilmama_sayilari(form, {y.tekil_deger for y in yanitlar})
    # Aynı kişinin (tekil değer) en son yanıtı geçerlidir (K-33); eskiler işaretlenir.
    son = dict(
        form.yanitlar.filter(tekil_deger__isnull=False)
        .values("tekil_deger")
        .annotate(son=Count("pk"))
        .values_list("tekil_deger", "son")
    )
    en_son = {}
    for y in form.yanitlar.filter(tekil_deger__isnull=False).order_by("gonderim", "pk").values("pk", "tekil_deger"):
        en_son[y["tekil_deger"]] = y["pk"]
    return [
        {
            "yanit": y,
            "hucreler": [hucre(a, y.cevaplar) for a in alanlar],
            "katilmama": notlar.get(y.tekil_deger, 0),
            "eski": y.tekil_deger is not None and son.get(y.tekil_deger, 1) > 1 and en_son.get(y.tekil_deger) != y.pk,
        }
        for y in yanitlar
    ]


def sayilar(form: Form) -> dict:
    ozet = form.yanitlar.aggregate(
        toplam=Count("pk"),
        kabul=Count("pk", filter=Q(durum=YanitDurumu.KABUL)),
        yedek=Count("pk", filter=Q(durum=YanitDurumu.YEDEK)),
        ret=Count("pk", filter=Q(durum=YanitDurumu.RET)),
        basvurdu=Count("pk", filter=Q(durum=YanitDurumu.BASVURDU)),
        katildi=Count("pk", filter=Q(katilim=Katilim.KATILDI)),
        katilmadi=Count("pk", filter=Q(katilim=Katilim.KATILMADI)),
    )
    ozet["kisi"] = form.kayit_sayisi()
    return ozet


# --- İşlemler -----------------------------------------------------------------


def goruntulendi(kullanici, form: Form) -> None:
    if not goruntuleyebilir_mi(kullanici, form):
        raise PermissionDenied("Bu formun yanıtlarını görme yetkiniz yok.")
    kaydet(Eylem.YANIT_GORUNTULEME, kullanici=kullanici, nesne=form)


def isaretle(kullanici, form: Form, degisiklikler: dict[int, dict]) -> int:
    """``{yanit_id: {"durum": ..., "katilim": ...}}``. Değişen yanıt sayısını döndürür.

    Ankette durum yoktur. Kayıt (ilk gelen) formunda durum kabul / yedek / ret; başvuruda ayrıca başvurdu.
    """
    if not yonetebilir_mi(kullanici, form):
        raise PermissionDenied("Bu formun yanıtlarını işaretleme yetkiniz yok.")
    gecerli_durum = set(YanitDurumu.values) if form.kayit_usulu != KayitUsulu.ANKET else set()
    if form.kayit_usulu == KayitUsulu.ILK_GELEN:
        gecerli_durum.discard(YanitDurumu.BASVURDU)
    degisen = 0
    with transaction.atomic():
        for yanit in Yanit.objects.select_for_update().filter(form=form, pk__in=degisiklikler):
            yeni = degisiklikler[yanit.pk]
            onceki = (yanit.durum, yanit.katilim)
            if yeni.get("durum") in gecerli_durum:
                yanit.durum = yeni["durum"]
            if yeni.get("katilim") in Katilim.values:
                yanit.katilim = yeni["katilim"]
            if (yanit.durum, yanit.katilim) != onceki:
                yanit.save(update_fields=["durum", "katilim"])
                degisen += 1
    return degisen


def yanit_sil(kullanici, yanit: Yanit) -> None:
    """Kişi talebiyle tek yanıtın silinmesi (§8). Kayıtta yanıt kimliği ve formdaki numarası bulunur, içeriği bulunmaz."""
    if not silebilir_mi(kullanici):
        raise PermissionDenied("Yanıtı yalnızca Yönetim Kurulu silebilir.")
    with transaction.atomic():
        kaydet(Eylem.YANIT_SILME, kullanici=kullanici, nesne=yanit, ayrinti={"form": yanit.form_id, "yanit_no": yanit.sira})
        yanit.delete()


def _csv_hucresi(deger) -> str:
    metin = "" if deger is None else str(deger)
    return "'" + metin if metin.startswith(CSV_TEHLIKELI) else metin


def csv_uret(kullanici, form: Form) -> bytes:
    """Excel'de Türkçe karakterler doğru açılsın diye UTF-8 BOM ve noktalı virgülle. Formül enjeksiyonuna
    karşı tehlikeli karakterle başlayan hücrelere ' eklenir (§9). Katılmama notu CSV'ye girmez."""
    if not yonetebilir_mi(kullanici, form):
        raise PermissionDenied("Bu formun yanıtlarını indirme yetkiniz yok.")
    alanlar = form.alanlar["alanlar"]
    tampon = io.StringIO()
    yazici = csv.writer(tampon, delimiter=";", lineterminator="\r\n")
    baslik = ["Yanıt no", "Gönderim"]
    if form.kayit_usulu != KayitUsulu.ANKET:
        baslik.append("Durum")
    baslik += ["Katılım", *[a["etiket"] for a in alanlar]]
    if form.acik_riza_gerekli:
        baslik.append("Açık rıza")
    baslik.append("Aydınlatma metni sürümü")
    yazici.writerow([_csv_hucresi(b) for b in baslik])
    for y in form.yanitlar.select_related("aydinlatma_surumu").order_by("sira"):
        satir = [y.sira, timezone.localtime(y.gonderim).strftime("%d.%m.%Y %H:%M")]
        if form.kayit_usulu != KayitUsulu.ANKET:
            satir.append(y.get_durum_display())
        satir += [y.get_katilim_display(), *[hucre(a, y.cevaplar) for a in alanlar]]
        if form.acik_riza_gerekli:
            satir.append("Evet" if y.acik_riza else "Hayır")
        satir.append(y.aydinlatma_surumu.surum)
        yazici.writerow([_csv_hucresi(h) for h in satir])
    kaydet(Eylem.CSV_INDIRME, kullanici=kullanici, nesne=form, ayrinti={"satir": form.yanitlar.count()})
    return "﻿".encode() + tampon.getvalue().encode("utf-8")


# --- Gece görevleri (§8) --------------------------------------------------------


def suresi_dolan_formlari_kapat(simdi=None) -> int:
    simdi = simdi or timezone.now()
    sayi = 0
    for form in Form.objects.filter(durum=FormDurumu.ACIK, kapanis__lte=simdi):
        form.durum = FormDurumu.KAPALI
        form.save()
        kaydet(Eylem.FORM_KAPAMA, nesne=form, ayrinti={"otomatik": True})
        sayi += 1
    return sayi


def suresi_dolan_yanitlari_sil(simdi=None) -> int:
    """Silinme tarihi geçen formların bütün yanıtları silinir ve form arşivlenir. Silinme tarihi olmayan
    (etkinliği ve kapanışı olmayan) formlarda her yanıt kendi gönderiminden saklama süresi sonra silinir."""
    simdi = simdi or timezone.now()
    toplam = 0
    for form in Form.objects.filter(silinme_tarihi__lte=simdi).exclude(durum=FormDurumu.ARSIV):
        with transaction.atomic():
            sayi, _ = form.yanitlar.all().delete()
            Form.objects.filter(pk=form.pk).update(durum=FormDurumu.ARSIV)
            kaydet(Eylem.YANIT_SILME, nesne=form, ayrinti={"otomatik": True, "adet": sayi, "arsiv": True})
        toplam += sayi
    for form in Form.objects.filter(silinme_tarihi__isnull=True, yanitlar__isnull=False).distinct():
        sinir = simdi - timedelta(days=form.saklama_gun)
        sayi, _ = form.yanitlar.filter(gonderim__lte=sinir).delete()
        if sayi:
            kaydet(Eylem.YANIT_SILME, nesne=form, ayrinti={"otomatik": True, "adet": sayi})
            toplam += sayi
    return toplam

