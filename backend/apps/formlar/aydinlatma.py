"""Aydınlatma metni sürümleri (PANEL.md §6, §7; K-29, K-35). Panel ekranı burayı çağırır.

- Görüntüleme: içerik görebilenler (Editör, Yönetim Kurulu, Danışman).
- Yeni sürüm açma, düzenleme, silme: yalnızca Yönetim Kurulu. Her değişiklik işlem kaydına yazılır.
- Yanıt almış sürümün başlığı, metni ve saklama süresi değişmez; yeni sürüm açılır (model de engeller).
- Saklama süresi, o sürümü kullanan formların saklama süresinden kısa olamaz.
- Yalnızca hiçbir formun kullanmadığı sürüm silinir.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Max

from apps.accounts.yetki import onaylayabilir_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .models import AydinlatmaMetni

EN_UZUN_SAKLAMA_GUN = 36500
_https = URLValidator(schemes=["https"])


def yonetebilir_mi(kullanici) -> bool:
    return onaylayabilir_mi(kullanici)


def _yetki(kullanici) -> None:
    if not yonetebilir_mi(kullanici):
        raise PermissionDenied("Aydınlatma metnini yalnızca Yönetim Kurulu değiştirir.")


def _dogrula(veri: dict, metin: AydinlatmaMetni | None) -> dict:
    hatalar = {}
    temiz = {
        "baslik": " ".join((veri.get("baslik") or "").split())[:200],
        "metin": (veri.get("metin") or "").replace("\r\n", "\n").strip(),
        "yururluk_tarihi": veri.get("yururluk_tarihi"),
        "kaynak_adresi": (veri.get("kaynak_adresi") or "").strip(),
        "saklama_gun": veri.get("saklama_gun"),
    }
    if not temiz["baslik"]:
        hatalar["baslik"] = "Başlık boş."
    if not temiz["metin"]:
        hatalar["metin"] = "Metin boş."
    if temiz["yururluk_tarihi"] is None:
        hatalar["yururluk_tarihi"] = "Yürürlük tarihini girin."
    if temiz["kaynak_adresi"]:
        try:
            _https(temiz["kaynak_adresi"])
        except ValidationError:
            hatalar["kaynak_adresi"] = "Adres https:// ile başlamalı."
    gun = temiz["saklama_gun"]
    if not isinstance(gun, int) or not 1 <= gun <= EN_UZUN_SAKLAMA_GUN:
        hatalar["saklama_gun"] = f"Saklama süresi 1 ile {EN_UZUN_SAKLAMA_GUN} gün arasında olmalı."
    elif metin is not None:
        uzun = list(metin.formlar.filter(saklama_gun__gt=gun).values_list("baslik", flat=True)[:3])
        if uzun:
            hatalar["saklama_gun"] = (
                "Bu metni kullanan formların saklama süresi daha uzun (" + ", ".join(uzun) + "). "
                "Önce formların saklama süresini kısaltın veya yeni sürüm açın."
            )
    if hatalar:
        raise ValidationError(hatalar)
    return temiz


def yeni_surum(kullanici, veri: dict) -> AydinlatmaMetni:
    _yetki(kullanici)
    temiz = _dogrula(veri, None)
    with transaction.atomic():
        # Sürüm numarası sırayla verilir; iki kişi aynı anda açarsa benzersizlik kısıtı ikinciyi durdurur.
        surum = (AydinlatmaMetni.objects.select_for_update().aggregate(m=Max("surum"))["m"] or 0) + 1
        metin = AydinlatmaMetni.objects.create(surum=surum, **temiz)
        kaydet(Eylem.AYDINLATMA_METNI, kullanici=kullanici, nesne=metin, ayrinti={"islem": "yeni_surum", "surum": surum})
    return metin


def duzenlenebilir_mi(metin: AydinlatmaMetni) -> bool:
    return not metin.kullanildi_mi()


def duzenle(kullanici, metin: AydinlatmaMetni, veri: dict) -> AydinlatmaMetni:
    _yetki(kullanici)
    with transaction.atomic():
        metin = AydinlatmaMetni.objects.select_for_update().get(pk=metin.pk)
        if not duzenlenebilir_mi(metin):
            raise ValidationError("Bu metne onay veren yanıtlar var; değiştirmek yerine yeni sürüm açın.")
        for alan, deger in _dogrula(veri, metin).items():
            setattr(metin, alan, deger)
        metin.save()
        kaydet(Eylem.AYDINLATMA_METNI, kullanici=kullanici, nesne=metin, ayrinti={"islem": "duzenleme", "surum": metin.surum})
    return metin


def silinebilir_mi(metin: AydinlatmaMetni) -> bool:
    return not metin.formlar.exists() and not metin.kullanildi_mi()


def sil(kullanici, metin: AydinlatmaMetni) -> None:
    _yetki(kullanici)
    with transaction.atomic():
        metin = AydinlatmaMetni.objects.select_for_update().get(pk=metin.pk)
        if not silinebilir_mi(metin):
            raise ValidationError("Bu sürümü kullanan form var; silinemez.")
        kaydet(Eylem.AYDINLATMA_METNI, kullanici=kullanici, nesne=metin, ayrinti={"islem": "silme", "surum": metin.surum})
        metin.delete()
