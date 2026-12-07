"""Blog yazısı işlemleri (K-40). Yetki ve işlem kaydı burada; görünümler yalnızca bu fonksiyonları çağırır.
Onaya gönderme, onay, düzeltme ve geri çekme apps.onay.akis'tedir.

Kurallar duyurularla ve kaynaklarla aynı:
- Taslak ve yayından kaldırılmış yazıyı Editör ve Yönetim Kurulu düzenler; kaldırılmış yazı düzenlenince
  taslağa döner ve yeniden onaydan geçer.
- Onay bekleyen yazı düzenlenmez; önce geri çekilir veya düzeltme istenir.
- Yayındaki yazıyı yalnızca Yönetim Kurulu düzenler; düzenleme işlem kaydına "yayımlama" olarak düşer.
- Silme (K-32): Başkan / Başkan Yrd. siler; hazırlayan (veya Yönetim Kurulu) yalnızca hiç yayımlanmamış
  taslağı siler; diğer durumlarda silme isteği gönderilir.

Metin içi görseller ve PDF'ler duyurularla aynı yere yüklenir (apps.duyurular.servisler.metin_gorseli_kaydet).
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.yetki import baskan_veya_yardimcisi_mi, icerik_hazirlayabilir_mi, onaylayabilir_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .models import Durum, IstekDurumu, SilmeIstegi, Yazi

ALANLAR = (
    "baslik", "ozet", "govde", "kapak_alt", "yazar", "konular",
    "makale_baslik", "makale_yazarlar", "makale_yer", "makale_yil", "makale_baglanti",
)


def duzenleyebilir_mi(kullanici, yazi: Yazi | None = None) -> bool:
    if yazi is None or yazi.durum in (Durum.TASLAK, Durum.KALDIRILDI):
        return icerik_hazirlayabilir_mi(kullanici)
    if yazi.durum == Durum.YAYINDA:
        return onaylayabilir_mi(kullanici)
    return False


def _dosyayi_sonra_sil(dosya) -> None:
    """Dosyayı yalnızca işlem başarıyla biterse siler."""
    if dosya:
        ad, depo = dosya.name, dosya.storage
        transaction.on_commit(lambda: depo.delete(ad))


def kaydet_yazi(kullanici, veri: dict, yazi: Yazi | None = None, kapak=None, kapak_kaldir: bool = False) -> Yazi:
    """Yeni yazı oluşturur veya var olanı günceller. ``kapak``: yüklenen görsel (EXIF silinir, küçültülür)."""
    from apps.formlar.dosyalar import KAPAK_GENISLIGI, gorsel_isle

    if not duzenleyebilir_mi(kullanici, yazi):
        raise PermissionDenied("Bu yazıyı düzenleme yetkiniz yok.")
    kapak_icerik = gorsel_isle(kapak, KAPAK_GENISLIGI) if kapak is not None else None
    with transaction.atomic():
        if yazi is None:
            yazi = Yazi(olusturan=kullanici)
        else:
            yazi = Yazi.objects.select_for_update().get(pk=yazi.pk)
            if not duzenleyebilir_mi(kullanici, yazi):
                raise PermissionDenied("Bu yazıyı düzenleme yetkiniz yok.")
        for alan in ALANLAR:
            if alan in veri:
                setattr(yazi, alan, veri[alan])
        if kapak_icerik is not None or kapak_kaldir:
            _dosyayi_sonra_sil(yazi.kapak_gorseli)
            yazi.kapak_gorseli = None
            if kapak_kaldir and kapak_icerik is None:
                yazi.kapak_alt = ""
        if kapak_icerik is not None:
            yazi.kapak_gorseli.save(kapak_icerik.name, kapak_icerik, save=False)
        yayindaydi = yazi.pk is not None and yazi.durum == Durum.YAYINDA
        if yazi.durum == Durum.KALDIRILDI:
            yazi.durum = Durum.TASLAK
        yazi.save()
        if yayindaydi:
            kaydet(Eylem.YAYIMLAMA, kullanici=kullanici, nesne=yazi, ayrinti={"yayindaki_duzenleme": True})
    return yazi


def yayindan_kaldir(kullanici, yazi: Yazi) -> Yazi:
    if not onaylayabilir_mi(kullanici):
        raise PermissionDenied("Yayından kaldırma yalnızca Yönetim Kurulu üyesi tarafından yapılır.")
    with transaction.atomic():
        yazi = Yazi.objects.select_for_update().get(pk=yazi.pk)
        if yazi.durum != Durum.YAYINDA:
            raise ValidationError("Yazı yayında değil.")
        yazi.durum = Durum.KALDIRILDI
        yazi.save()
        kaydet(Eylem.YAYINDAN_KALDIRMA, kullanici=kullanici, nesne=yazi)
    return yazi


def mevcut_konular() -> list[str]:
    """Daha önce kullanılan konular; düzenleme ekranında öneri olarak çıkar (aynı konu farklı yazılmasın)."""
    gorulen: dict[str, str] = {}
    for konular in Yazi.objects.order_by("olusturma", "pk").values_list("konular", flat=True):  # ilk yazılış kalır
        for konu in konular or []:
            gorulen.setdefault(konu.casefold(), konu)
    return sorted(gorulen.values(), key=str.casefold)


# --- Silme ---------------------------------------------------------------------


def bekleyen_silme_istegi(yazi: Yazi) -> SilmeIstegi | None:
    return yazi.silme_istekleri.filter(durum=IstekDurumu.BEKLIYOR).select_related("isteyen").first()


def dogrudan_silebilir_mi(kullanici, yazi: Yazi) -> bool:
    if baskan_veya_yardimcisi_mi(kullanici):
        return True
    hic_yayimlanmamis = yazi.durum == Durum.TASLAK and yazi.yayin_tarihi is None
    kendi_veya_yk = (yazi.olusturan_id == kullanici.pk and icerik_hazirlayabilir_mi(kullanici)) or onaylayabilir_mi(kullanici)
    return hic_yayimlanmamis and kendi_veya_yk


def silme_istegi_gonderebilir_mi(kullanici, yazi: Yazi) -> bool:
    return (
        icerik_hazirlayabilir_mi(kullanici)
        and not dogrudan_silebilir_mi(kullanici, yazi)
        and bekleyen_silme_istegi(yazi) is None
    )


def silme_istegi_gonder(kullanici, yazi: Yazi, gerekce: str) -> SilmeIstegi:
    gerekce = (gerekce or "").strip()
    if not gerekce:
        raise ValidationError({"gerekce": "Neden silinmesi gerektiğini yazın."})
    with transaction.atomic():
        yazi = Yazi.objects.select_for_update().get(pk=yazi.pk)
        if not silme_istegi_gonderebilir_mi(kullanici, yazi):
            raise PermissionDenied("Bu yazı için silme isteği gönderemezsiniz.")
        istek = SilmeIstegi.objects.create(yazi=yazi, isteyen=kullanici, gerekce=gerekce[:1000])
        kaydet(Eylem.SILME_ISTEGI, kullanici=kullanici, nesne=yazi)
    return istek


def _sil(kullanici, yazi: Yazi, ayrinti: dict) -> None:
    kaydet(Eylem.SILME, kullanici=kullanici, nesne=yazi, ayrinti=ayrinti)
    _dosyayi_sonra_sil(yazi.kapak_gorseli)
    yazi.delete()


def sil(kullanici, yazi: Yazi) -> None:
    """Başkan / Başkan Yrd. veya (hiç yayımlanmamış taslakta) hazırlayan ya da Yönetim Kurulu siler."""
    with transaction.atomic():
        yazi = Yazi.objects.select_for_update().get(pk=yazi.pk)
        if not dogrudan_silebilir_mi(kullanici, yazi):
            raise PermissionDenied("Bu yazıyı silme yetkiniz yok; silme isteği gönderin.")
        istek = bekleyen_silme_istegi(yazi)  # yazıyla birlikte silinir; kim istedi işlem kaydında kalır
        _sil(kullanici, yazi, {"silme_istegi": istek.pk, "isteyen": istek.isteyen_id} if istek else {})


def silme_istegini_onayla(kullanici, istek: SilmeIstegi) -> None:
    if not baskan_veya_yardimcisi_mi(kullanici):
        raise PermissionDenied("Silme isteğini yalnızca Başkan veya Başkan Yardımcısı onaylar.")
    with transaction.atomic():
        yazi = Yazi.objects.select_for_update().get(pk=istek.yazi_id)
        istek = SilmeIstegi.objects.get(pk=istek.pk)
        if istek.durum != IstekDurumu.BEKLIYOR:
            raise ValidationError("Bu istek artık beklemiyor.")
        _sil(kullanici, yazi, {"silme_istegi": istek.pk, "isteyen": istek.isteyen_id})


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
        kaydet(Eylem.SILME_REDDI, kullanici=kullanici, nesne=istek.yazi, ayrinti={"silme_istegi": istek.pk})
    return istek
