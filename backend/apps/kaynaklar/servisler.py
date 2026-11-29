"""Kaynak işlemleri (PANEL.md §8 "Kaynaklar", K-36). Yetki ve işlem kaydı burada; görünümler yalnızca
bu fonksiyonları çağırır. Onaya gönderme, onay, düzeltme ve geri çekme apps.onay.akis'tedir.

Düzenleme kuralı duyurularla aynı:
- Taslak ve yayından kaldırılmış kaynağı Editör ve Yönetim Kurulu düzenler; kaldırılmış kaynak
  düzenlenince taslağa döner ve yeniden onaydan geçer.
- Onay bekleyen kaynak düzenlenmez; önce geri çekilir veya düzeltme istenir.
- Yayındaki kaynağı yalnızca Yönetim Kurulu düzenler; düzenleme işlem kaydına "yayımlama" olarak düşer.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.yetki import baskan_veya_yardimcisi_mi, icerik_hazirlayabilir_mi, onaylayabilir_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem
from apps.formlar.dosyalar import pdf_dogrula

from .models import Durum, IstekDurumu, Kaynak, SilmeIstegi, SiraIstegi, Tur, sonraki_sira

ALANLAR = ("tur", "baslik", "bilgi", "aciklama", "baglantilar", "bibtex", "pdf_adi")


def duzenleyebilir_mi(kullanici, kaynak: Kaynak | None = None) -> bool:
    if kaynak is None or kaynak.durum in (Durum.TASLAK, Durum.KALDIRILDI):
        return icerik_hazirlayabilir_mi(kullanici)
    if kaynak.durum == Durum.YAYINDA:
        return onaylayabilir_mi(kullanici)
    return False


def _dosyayi_sonra_sil(dosya) -> None:
    """Eski PDF'i yalnızca işlem başarıyla biterse siler."""
    if dosya:
        ad, depo = dosya.name, dosya.storage
        transaction.on_commit(lambda: depo.delete(ad))


def kaydet_kaynak(kullanici, veri: dict, kaynak: Kaynak | None = None, pdf=None, pdf_kaldir: bool = False) -> Kaynak:
    """Yeni kaynak oluşturur veya var olanı günceller. ``pdf``: yüklenen dosya (değiştirir)."""
    if not duzenleyebilir_mi(kullanici, kaynak):
        raise PermissionDenied("Bu kaynağı düzenleme yetkiniz yok.")
    pdf_icerik = pdf_dogrula(pdf) if pdf is not None else None
    with transaction.atomic():
        if kaynak is None:
            kaynak = Kaynak(olusturan=kullanici)
        else:
            kaynak = Kaynak.objects.select_for_update().get(pk=kaynak.pk)
            if not duzenleyebilir_mi(kullanici, kaynak):
                raise PermissionDenied("Bu kaynağı düzenleme yetkiniz yok.")
        eski_tur = kaynak.tur
        for alan in ALANLAR:
            if alan in veri:
                setattr(kaynak, alan, veri[alan])
        yayindaydi = kaynak.pk is not None and kaynak.durum == Durum.YAYINDA
        if yayindaydi and kaynak.tur != eski_tur:
            kaynak.sira = sonraki_sira(kaynak.tur, haric=kaynak.pk)  # yeni türün sonuna
        if pdf_icerik is not None or pdf_kaldir:
            _dosyayi_sonra_sil(kaynak.pdf)
            kaynak.pdf = None
        if pdf_icerik is not None:
            kaynak.pdf.save(pdf_icerik.name, pdf_icerik, save=False)
        if kaynak.durum == Durum.KALDIRILDI:
            kaynak.durum = Durum.TASLAK
        kaynak.save()
        if yayindaydi:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=kaynak, ayrinti={"yayindaki_duzenleme": True})
    return kaynak


def yayindan_kaldir(kullanici, kaynak: Kaynak) -> Kaynak:
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Yayından kaldırma yalnızca Yönetim Kurulu üyesi tarafından yapılır.")
    with transaction.atomic():
        kaynak = Kaynak.objects.select_for_update().get(pk=kaynak.pk)
        if kaynak.durum != Durum.YAYINDA:
            raise ValidationError("Kaynak yayında değil.")
        kaynak.durum = Durum.KALDIRILDI
        kaynak.save()
        kaydet(Eylem.YAYINDAN_KALDIRMA, kullanici=kullanici, nesne=kaynak)
    return kaynak


# --- Sıra -------------------------------------------------------------------
#
# Sıra yalnızca yayındaki kaynaklar içindir. Yönetim Kurulu doğrudan kaydeder; editör istek gönderir.
# İstek, gönderildiği andaki listeyi (``eski``) taşır. Onay anında liste farklıysa (kaynak eklendi,
# kaldırıldı, başka bir sıra kaydedildi) istek geçersiz olur.


def yayindakiler(tur: str):
    return Kaynak.objects.filter(tur=tur, durum=Durum.YAYINDA).order_by("sira", "pk")


def _yayindaki_kimlikler(tur: str, kilitle: bool = False) -> list[int]:
    sorgu = yayindakiler(tur)
    if kilitle:
        sorgu = sorgu.select_for_update()
    return [k.pk for k in sorgu]


def _tur_dogrula(tur: str) -> None:
    if tur not in Tur.values:
        raise ValidationError("Bilinmeyen tür.")


def _yeni_sira_dogrula(mevcut: list[int], yeni: list[int]) -> None:
    if len(yeni) != len(set(yeni)) or set(yeni) != set(mevcut):
        raise ValidationError("Bu türün yayındaki listesi siz düzenlerken değişti; sayfayı yenileyip yeniden sıralayın.")


def _uygula(tur: str, yeni: list[int]) -> None:
    for i, pk in enumerate(yeni, start=1):
        Kaynak.objects.filter(pk=pk, tur=tur).update(sira=i)


def bekleyen_sira_istegi(tur: str) -> SiraIstegi | None:
    """Bekleyen isteği döndürür; liste o arada değiştiyse isteği geçersiz sayar ve ``None`` döndürür."""
    istek = SiraIstegi.objects.filter(tur=tur, durum=IstekDurumu.BEKLIYOR).select_related("isteyen").first()
    if istek is not None and istek.eski != _yayindaki_kimlikler(tur):
        istek.durum = IstekDurumu.GECERSIZ
        istek.karar_tarihi = timezone.now()
        istek.save(update_fields=["durum", "karar_tarihi"])
        return None
    return istek


def sirayi_kaydet(kullanici, tur: str, yeni: list[int]) -> None:
    """Yönetim Kurulu sırayı doğrudan değiştirir. Bekleyen istek varsa geçersiz olur."""
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Sırayı yalnızca Yönetim Kurulu doğrudan değiştirir; sıralama isteği gönderin.")
    _tur_dogrula(tur)
    with transaction.atomic():
        mevcut = _yayindaki_kimlikler(tur, kilitle=True)
        _yeni_sira_dogrula(mevcut, yeni)
        if yeni == mevcut:
            return
        _uygula(tur, yeni)
        bekleyen_sira_istegi(tur)
        kaydet(Eylem.SIRALAMA, kullanici=kullanici, ayrinti={"tur": tur, "sira": yeni})


def sira_istegi_gonder(kullanici, tur: str, yeni: list[int]) -> SiraIstegi:
    if not icerik_hazirlayabilir_mi(kullanici):
        raise PermissionDenied("Sıralama isteği gönderme yetkiniz yok.")
    _tur_dogrula(tur)
    with transaction.atomic():
        mevcut = _yayindaki_kimlikler(tur, kilitle=True)
        _yeni_sira_dogrula(mevcut, yeni)
        if yeni == mevcut:
            raise ValidationError("Sıra değişmedi.")
        if bekleyen_sira_istegi(tur) is not None:
            raise ValidationError("Bu tür için bekleyen bir sıralama isteği var; önce o karara bağlanmalı.")
        istek = SiraIstegi.objects.create(tur=tur, eski=mevcut, yeni=yeni, isteyen=kullanici)
        kaydet(Eylem.SIRALAMA_ISTEGI, kullanici=kullanici, nesne=istek, ayrinti={"tur": tur})
    return istek


def _bekleyen_istegi_kilitle(istek: SiraIstegi) -> SiraIstegi:
    istek = SiraIstegi.objects.select_for_update().get(pk=istek.pk)
    if istek.durum != IstekDurumu.BEKLIYOR:
        raise ValidationError("Bu istek artık beklemiyor.")
    return istek


def sira_istegini_onayla(kullanici, istek: SiraIstegi) -> SiraIstegi:
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Sıralama isteğini yalnızca Yönetim Kurulu üyesi onaylar.")
    with transaction.atomic():
        mevcut = _yayindaki_kimlikler(istek.tur, kilitle=True)
        istek = _bekleyen_istegi_kilitle(istek)
        istek.karar_veren, istek.karar_tarihi = kullanici, timezone.now()
        if istek.eski != mevcut:
            istek.durum = IstekDurumu.GECERSIZ
            istek.save()
            gecersiz = True
        else:
            _uygula(istek.tur, istek.yeni)
            istek.durum = IstekDurumu.ONAYLANDI
            istek.save()
            ayrinti = {"tur": istek.tur, "sira": istek.yeni, "sira_istegi": istek.pk}
            if istek.isteyen_id == kullanici.pk:
                ayrinti["kendi_icerigi"] = True
            kaydet(Eylem.SIRALAMA, kullanici=kullanici, nesne=istek, ayrinti=ayrinti)
            gecersiz = False
    if gecersiz:
        raise ValidationError("İstek gönderildikten sonra bu türün yayındaki listesi değişti; istek geçersiz oldu.")
    return istek


def sira_istegini_reddet(kullanici, istek: SiraIstegi, not_: str) -> SiraIstegi:
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Sıralama isteğini yalnızca Yönetim Kurulu üyesi reddeder.")
    not_ = (not_ or "").strip()
    if not not_:
        raise ValidationError({"not": "Neden reddettiğinizi yazın."})
    with transaction.atomic():
        istek = _bekleyen_istegi_kilitle(istek)
        istek.durum = IstekDurumu.REDDEDILDI
        istek.karar_veren, istek.karar_notu, istek.karar_tarihi = kullanici, not_[:2000], timezone.now()
        istek.save()
        kaydet(Eylem.SIRALAMA_REDDI, kullanici=kullanici, nesne=istek)
    return istek


# --- Silme (K-32 kuralları, K-36) ---------------------------------------------


def bekleyen_silme_istegi(kaynak: Kaynak) -> SilmeIstegi | None:
    return kaynak.silme_istekleri.filter(durum=IstekDurumu.BEKLIYOR).select_related("isteyen").first()


def dogrudan_silebilir_mi(kullanici, kaynak: Kaynak) -> bool:
    if baskan_veya_yardimcisi_mi(kullanici):
        return True
    hic_yayimlanmamis = kaynak.durum == Durum.TASLAK and kaynak.yayin_tarihi is None
    kendi_veya_yk = (kaynak.olusturan_id == kullanici.pk and icerik_hazirlayabilir_mi(kullanici)) or onaylayabilir_mi(kullanici)
    return hic_yayimlanmamis and kendi_veya_yk


def silme_istegi_gonderebilir_mi(kullanici, kaynak: Kaynak) -> bool:
    return (
        icerik_hazirlayabilir_mi(kullanici)
        and not dogrudan_silebilir_mi(kullanici, kaynak)
        and bekleyen_silme_istegi(kaynak) is None
    )


def silme_istegi_gonder(kullanici, kaynak: Kaynak, gerekce: str) -> SilmeIstegi:
    gerekce = (gerekce or "").strip()
    if not gerekce:
        raise ValidationError({"gerekce": "Neden silinmesi gerektiğini yazın."})
    with transaction.atomic():
        kaynak = Kaynak.objects.select_for_update().get(pk=kaynak.pk)
        if not silme_istegi_gonderebilir_mi(kullanici, kaynak):
            raise PermissionDenied("Bu kaynak için silme isteği gönderemezsiniz.")
        istek = SilmeIstegi.objects.create(kaynak=kaynak, isteyen=kullanici, gerekce=gerekce[:1000])
        kaydet(Eylem.SILME_ISTEGI, kullanici=kullanici, nesne=kaynak)
    return istek


def _sil(kullanici, kaynak: Kaynak, ayrinti: dict) -> None:
    kaydet(Eylem.SILME, kullanici=kullanici, nesne=kaynak, ayrinti=ayrinti)
    _dosyayi_sonra_sil(kaynak.pdf)
    kaynak.delete()


def sil(kullanici, kaynak: Kaynak) -> None:
    """Başkan / Başkan Yrd. veya (hiç yayımlanmamış taslakta) hazırlayan ya da Yönetim Kurulu siler."""
    with transaction.atomic():
        kaynak = Kaynak.objects.select_for_update().get(pk=kaynak.pk)
        if not dogrudan_silebilir_mi(kullanici, kaynak):
            raise PermissionDenied("Bu kaynağı silme yetkiniz yok; silme isteği gönderin.")
        istek = bekleyen_silme_istegi(kaynak)
        _sil(kullanici, kaynak, {"silme_istegi": istek.pk, "isteyen": istek.isteyen_id} if istek else {})


def silme_istegini_onayla(kullanici, istek: SilmeIstegi) -> None:
    if not baskan_veya_yardimcisi_mi(kullanici):
        raise PermissionDenied("Silme isteğini yalnızca Başkan veya Başkan Yardımcısı onaylar.")
    with transaction.atomic():
        kaynak = Kaynak.objects.select_for_update().get(pk=istek.kaynak_id)
        istek = SilmeIstegi.objects.get(pk=istek.pk)
        if istek.durum != IstekDurumu.BEKLIYOR:
            raise ValidationError("Bu istek artık beklemiyor.")
        _sil(kullanici, kaynak, {"silme_istegi": istek.pk, "isteyen": istek.isteyen_id})


def silme_istegini_reddet(kullanici, istek: SilmeIstegi, not_: str) -> SilmeIstegi:
    if not baskan_veya_yardimcisi_mi(kullanici):
        raise PermissionDenied("Silme isteğini yalnızca Başkan veya Başkan Yardımcısı reddeder.")
    with transaction.atomic():
        istek = SilmeIstegi.objects.select_for_update().get(pk=istek.pk)
        if istek.durum != IstekDurumu.BEKLIYOR:
            raise ValidationError("Bu istek artık beklemiyor.")
        istek.durum = IstekDurumu.REDDEDILDI
        istek.karar_veren = kullanici
        istek.karar_notu = (not_ or "").strip()[:2000]
        istek.karar_tarihi = timezone.now()
        istek.save()
        kaydet(Eylem.SILME_REDDI, kullanici=kullanici, nesne=istek.kaynak, ayrinti={"silme_istegi": istek.pk})
    return istek
