"""Duyuru işlemleri. Yetki ve işlem kaydı burada; görünümler yalnızca bu fonksiyonları çağırır.

Düzenleme kuralı (onaysız hiçbir şey yayına çıkmasın diye):
- Taslak ve yayından kaldırılmış duyuruyu Editör ve Yönetim Kurulu düzenler. Kaldırılmış duyuru
  düzenlenince taslağa döner ve yeniden onaydan geçer.
- Onay bekleyen duyuru düzenlenmez; önce geri çekilir veya düzeltme istenir.
- Yayındaki duyuruyu yalnızca Yönetim Kurulu düzenler (onay yetkisi olan kişi); her düzenleme
  işlem kaydına "yayımlama" olarak düşer.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.yetki import baskan_veya_yardimcisi_mi, icerik_hazirlayabilir_mi, onaylayabilir_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem
from apps.etkinlikler.models import Etkinlik

from .models import Durum, Duyuru, DuyuruEki, Etiket, SilmeIstegi, SilmeIstegiDurumu
from .temizle import GORSEL_KLASORU

ALANLAR = ("baslik", "etiket", "ozet", "govde", "kapak_alt")
KAPAK_KLASORU = "duyurular/kapak"
METIN_GORSELI_GENISLIGI = 1200
EN_FAZLA_EK = 10


def duzenleyebilir_mi(kullanici, duyuru: Duyuru | None = None) -> bool:
    if duyuru is None or duyuru.durum in (Durum.TASLAK, Durum.KALDIRILDI):
        return icerik_hazirlayabilir_mi(kullanici)
    if duyuru.durum == Durum.YAYINDA:
        return onaylayabilir_mi(kullanici)
    return False


def _etkinligi_esle(kullanici, duyuru: Duyuru, etkinlik_bilgisi: dict | None) -> None:
    """Etkinlik etiketli duyurunun etkinliğini açar veya günceller (K-31).

    Etkinlik yalnızca duyurunun içinden düzenlenir; bu yüzden yayındaki duyurunun etkinliğini de
    duyuru gibi yalnızca Yönetim Kurulu değiştirir. Etkinliğin adı duyurunun başlığıdır.
    """
    if duyuru.etiket != Etiket.ETKINLIK or not etkinlik_bilgisi:
        return
    if duyuru.etkinlik is None:
        duyuru.etkinlik = Etkinlik(olusturan=kullanici)
    for alan, deger in etkinlik_bilgisi.items():
        setattr(duyuru.etkinlik, alan, deger)
    duyuru.etkinlik.ad = duyuru.baslik
    duyuru.etkinlik.full_clean(exclude=["olusturan"])
    duyuru.etkinlik.save()


def _dosyayi_sonra_sil(dosya) -> None:
    """Dosyayı yalnızca işlem başarıyla biterse siler."""
    if dosya:
        ad, depo = dosya.name, dosya.storage
        transaction.on_commit(lambda: depo.delete(ad))


def kaydet_duyuru(
    kullanici, veri: dict, duyuru: Duyuru | None = None, etkinlik_bilgisi: dict | None = None,
    kapak=None, kapak_kaldir: bool = False,
) -> Duyuru:
    """Yeni duyuru oluşturur veya var olanı günceller. ``veri``: baslik, etiket, ozet, govde, kapak_alt.

    ``kapak``: yüklenen görsel; Pillow ile yeniden kodlanır, EXIF silinir (apps/formlar/dosyalar.py).
    """
    from apps.formlar.dosyalar import KAPAK_GENISLIGI, gorsel_isle

    if not duzenleyebilir_mi(kullanici, duyuru):
        raise PermissionDenied("Bu duyuruyu düzenleme yetkiniz yok.")
    kapak_icerik = gorsel_isle(kapak, KAPAK_GENISLIGI) if kapak is not None else None
    with transaction.atomic():
        if duyuru is None:
            duyuru = Duyuru(olusturan=kullanici)
        else:
            duyuru = Duyuru.objects.select_for_update().get(pk=duyuru.pk)
            if not duzenleyebilir_mi(kullanici, duyuru):
                raise PermissionDenied("Bu duyuruyu düzenleme yetkiniz yok.")
        for alan in ALANLAR:
            if alan in veri:
                setattr(duyuru, alan, veri[alan])
        if kapak_icerik is not None or kapak_kaldir:
            _dosyayi_sonra_sil(duyuru.kapak_gorseli)
            duyuru.kapak_gorseli = None
            if kapak_kaldir and kapak_icerik is None:
                duyuru.kapak_alt = ""
        if kapak_icerik is not None:
            duyuru.kapak_gorseli.save(kapak_icerik.name, kapak_icerik, save=False)
        _etkinligi_esle(kullanici, duyuru, etkinlik_bilgisi)
        yayindaydi = duyuru.pk is not None and duyuru.durum == Durum.YAYINDA
        if duyuru.durum == Durum.KALDIRILDI:
            duyuru.durum = Durum.TASLAK
        duyuru.save()
        if yayindaydi:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=duyuru, ayrinti={"yayindaki_duzenleme": True})
    return duyuru


def metin_gorseli_kaydet(kullanici, dosya) -> str:
    """Editördeki "Görsel ekle": görseli işleyip kaydeder, metne konacak adresi döndürür.

    Adres temizleme kuralına uyar (temizle.py); başka adresli görsel metne giremez.
    """
    from django.core.files.storage import default_storage

    from apps.formlar.dosyalar import gorsel_isle

    if not icerik_hazirlayabilir_mi(kullanici):
        raise PermissionDenied("Görsel yükleme yetkiniz yok.")
    icerik = gorsel_isle(dosya, METIN_GORSELI_GENISLIGI)
    return default_storage.url(default_storage.save(f"{GORSEL_KLASORU}/{icerik.name}", icerik))


def _degisti(duyuru: Duyuru) -> None:
    """Ek eklenince veya silinince duyurunun sürümü değişir; okunmamış hal onaylanmaz (akis.surum)."""
    duyuru.save(update_fields=["guncelleme"])


def ek_ekle(kullanici, duyuru: Duyuru, dosya, ad: str) -> DuyuruEki:
    from apps.formlar.dosyalar import pdf_dogrula

    ad = " ".join((ad or "").split())[:150]
    if not ad:
        raise ValidationError("Ekin görünen adını yazın.")
    icerik = pdf_dogrula(dosya)
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=duyuru.pk)
        if not duzenleyebilir_mi(kullanici, duyuru):
            raise PermissionDenied("Bu duyuruyu düzenleme yetkiniz yok.")
        if duyuru.ekler.count() >= EN_FAZLA_EK:
            raise ValidationError(f"Bir duyuruya en fazla {EN_FAZLA_EK} PDF eklenebilir.")
        ek = DuyuruEki(duyuru=duyuru, ad=ad, sira=duyuru.ekler.count())
        ek.dosya.save(icerik.name, icerik, save=False)
        ek.save()
        _degisti(duyuru)
        if duyuru.durum == Durum.YAYINDA:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=duyuru, ayrinti={"yayindaki_duzenleme": True, "ek_eklendi": ek.pk})
    return ek


def ek_sil(kullanici, ek: DuyuruEki) -> None:
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=ek.duyuru_id)
        if not duzenleyebilir_mi(kullanici, duyuru):
            raise PermissionDenied("Bu duyuruyu düzenleme yetkiniz yok.")
        _dosyayi_sonra_sil(ek.dosya)
        ek.delete()
        _degisti(duyuru)
        if duyuru.durum == Durum.YAYINDA:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=duyuru, ayrinti={"yayindaki_duzenleme": True, "ek_silindi": ek.pk})


def yayindan_kaldir(kullanici, duyuru: Duyuru) -> Duyuru:
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Yayından kaldırma yalnızca Yönetim Kurulu üyesi tarafından yapılır.")
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=duyuru.pk)
        if duyuru.durum != Durum.YAYINDA:
            raise ValidationError("Duyuru yayında değil.")
        duyuru.durum = Durum.KALDIRILDI
        duyuru.save()
        kaydet(Eylem.YAYINDAN_KALDIRMA, kullanici=kullanici, nesne=duyuru)
    return duyuru


# --- Silme (K-32) -------------------------------------------------------------
#
# Yanlışlıkla bir tıkla hiçbir şey silinmesin diye:
# - Başkan ve Başkan Yardımcısı her duyuruyu siler; ekranda onay penceresi çıkar.
# - Hazırlayan (veya Yönetim Kurulu) yalnızca hiç yayımlanmamış ve kayıt formu olmayan taslağı siler.
# - Diğer durumlarda Editör ve Yönetim Kurulu silme isteği gönderir; Başkan veya Başkan Yardımcısı onaylar.
# Kayıt yanıtı alınmış etkinlik silinmez, iptal edilir: duyuru sitede görünmez, formlar kapanır,
# yanıtlar saklama süresi dolunca gece göreviyle silinir.


def _formlar(duyuru: Duyuru):
    from apps.formlar.models import Form

    return Form.objects.filter(etkinlik_id=duyuru.etkinlik_id) if duyuru.etkinlik_id else Form.objects.none()


def yanit_alinmis_mi(duyuru: Duyuru) -> bool:
    return _formlar(duyuru).filter(yanitlar__isnull=False).exists()


def bekleyen_silme_istegi(duyuru: Duyuru) -> SilmeIstegi | None:
    return duyuru.silme_istekleri.filter(durum=SilmeIstegiDurumu.BEKLIYOR).select_related("isteyen").first()


def dogrudan_silebilir_mi(kullanici, duyuru: Duyuru) -> bool:
    if duyuru.durum == Durum.IPTAL:
        return False
    if baskan_veya_yardimcisi_mi(kullanici):
        return True
    hic_yayimlanmamis = duyuru.durum == Durum.TASLAK and duyuru.yayin_tarihi is None
    kendi_veya_yk = (duyuru.olusturan_id == kullanici.pk and icerik_hazirlayabilir_mi(kullanici)) or onaylayabilir_mi(kullanici)
    return hic_yayimlanmamis and kendi_veya_yk and not _formlar(duyuru).exists()


def silme_istegi_gonderebilir_mi(kullanici, duyuru: Duyuru) -> bool:
    return (
        duyuru.durum != Durum.IPTAL
        and icerik_hazirlayabilir_mi(kullanici)
        and not dogrudan_silebilir_mi(kullanici, duyuru)
        and bekleyen_silme_istegi(duyuru) is None
    )


def silme_istegi_gonder(kullanici, duyuru: Duyuru, gerekce: str) -> SilmeIstegi:
    gerekce = (gerekce or "").strip()
    if not gerekce:
        raise ValidationError({"gerekce": "Neden silinmesi gerektiğini yazın."})
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=duyuru.pk)
        if not silme_istegi_gonderebilir_mi(kullanici, duyuru):
            raise PermissionDenied("Bu duyuru için silme isteği gönderemezsiniz.")
        istek = SilmeIstegi.objects.create(duyuru=duyuru, isteyen=kullanici, gerekce=gerekce[:1000])
        kaydet(Eylem.SILME_ISTEGI, kullanici=kullanici, nesne=duyuru)
    return istek


def _sil_veya_iptal_et(kullanici, duyuru: Duyuru, ayrinti: dict) -> str:
    """``"silindi"`` veya ``"iptal"`` döndürür. Çağıran kilit ve yetkiyi sağlar."""
    from apps.formlar.models import FormDurumu

    formlar = list(_formlar(duyuru))
    yanitli = {f.pk for f in formlar if f.yanitlar.exists()}
    etkinlik = duyuru.etkinlik
    duyuru.silme_istekleri.filter(durum=SilmeIstegiDurumu.BEKLIYOR).update(
        durum=SilmeIstegiDurumu.ONAYLANDI, karar_veren=kullanici, karar_tarihi=timezone.now()
    )
    if yanitli:
        for f in formlar:
            if f.pk in yanitli:
                if f.durum != FormDurumu.ARSIV:
                    f.durum = FormDurumu.KAPALI
                    f.save()
            else:
                f.delete()
        etkinlik.iptal_tarihi = timezone.now()
        etkinlik.save(update_fields=["iptal_tarihi"])
        duyuru.durum = Durum.IPTAL
        duyuru.save()
        kaydet(Eylem.IPTAL, kullanici=kullanici, nesne=duyuru, ayrinti=ayrinti)
        return "iptal"
    kaydet(Eylem.SILME, kullanici=kullanici, nesne=duyuru, ayrinti={**ayrinti, "form_sayisi": len(formlar)})
    _dosyayi_sonra_sil(duyuru.kapak_gorseli)
    for ek in duyuru.ekler.all():
        _dosyayi_sonra_sil(ek.dosya)
    for f in formlar:
        f.delete()
    duyuru.delete()
    if etkinlik is not None and not etkinlik.duyurular.exists():
        etkinlik.delete()
    return "silindi"


def sil(kullanici, duyuru: Duyuru) -> str:
    """Başkan / Başkan Yrd. veya (hiç yayımlanmamış, formsuz taslakta) hazırlayan siler."""
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=duyuru.pk)
        if not dogrudan_silebilir_mi(kullanici, duyuru):
            raise PermissionDenied("Bu duyuruyu silme yetkiniz yok; silme isteği gönderin.")
        return _sil_veya_iptal_et(kullanici, duyuru, {})


def silme_istegini_onayla(kullanici, istek: SilmeIstegi) -> str:
    if not baskan_veya_yardimcisi_mi(kullanici):
        raise PermissionDenied("Silme isteğini yalnızca Başkan veya Başkan Yardımcısı onaylar.")
    with transaction.atomic():
        duyuru = Duyuru.objects.select_for_update().get(pk=istek.duyuru_id)
        istek = SilmeIstegi.objects.get(pk=istek.pk)
        if istek.durum != SilmeIstegiDurumu.BEKLIYOR:
            raise ValidationError("Bu istek artık beklemiyor.")
        return _sil_veya_iptal_et(kullanici, duyuru, {"silme_istegi": istek.pk, "isteyen": istek.isteyen_id})


def silme_istegini_reddet(kullanici, istek: SilmeIstegi, not_: str) -> SilmeIstegi:
    if not baskan_veya_yardimcisi_mi(kullanici):
        raise PermissionDenied("Silme isteğini yalnızca Başkan veya Başkan Yardımcısı reddeder.")
    with transaction.atomic():
        istek = SilmeIstegi.objects.select_for_update().get(pk=istek.pk)
        if istek.durum != SilmeIstegiDurumu.BEKLIYOR:
            raise ValidationError("Bu istek artık beklemiyor.")
        istek.durum = SilmeIstegiDurumu.REDDEDILDI
        istek.karar_veren = kullanici
        istek.karar_notu = (not_ or "").strip()[:2000]
        istek.karar_tarihi = timezone.now()
        istek.save()
        kaydet(Eylem.SILME_REDDI, kullanici=kullanici, nesne=istek.duyuru, ayrinti={"silme_istegi": istek.pk})
    return istek
