"""Davet ve rol atama işlemleri. Yetki denetimi ve işlem kaydı burada yapılır;
görünümler ve yönetim komutları bu fonksiyonları çağırır.
"""

import hashlib
import secrets
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .models import GOREV_BASKAN, Davet, Rol, RolAtamasi, SifreBelirleme
from .yetki import hesabi_kapatabilir_mi, rol_atayabilir_mi, rolunu_degistirebilir_mi, teknik_mi


def _ozet(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _tarihleri_denetle(baslangic: date, bitis: date) -> None:
    if bitis < timezone.localdate():
        raise ValidationError({"bitis": "Bitiş tarihi geçmişte olamaz."})
    if bitis < baslangic:
        raise ValidationError({"bitis": "Bitiş tarihi başlangıçtan önce olamaz."})


def _rol_denetle(rol: str) -> None:
    if rol not in Rol.values:
        raise ValidationError({"rol": "Geçersiz rol."})


def _atama_ayrintisi(atama: RolAtamasi) -> dict:
    return {
        "hedef_kullanici": atama.kullanici_id,
        "rol": atama.rol,
        "gorev_adi": atama.gorev_adi,
        "baslangic": atama.baslangic.isoformat(),
        "bitis": atama.bitis.isoformat(),
    }


def davet_olustur(davet_eden, eposta: str, rol: str, bitis: date, gorev_adi: str = "") -> tuple[Davet, str]:
    """Davet oluşturur ve bağlantıda kullanılacak belirteci döndürür (yalnızca bir kez).

    Aynı e-postaya açılmış, kullanılmamış eski davetler geçersiz kılınır.
    """
    _rol_denetle(rol)
    if not rol_atayabilir_mi(davet_eden, rol):
        raise PermissionDenied("Bu rol için davet gönderme yetkiniz yok.")
    return _davet_kaydet(davet_eden, eposta, rol, bitis, gorev_adi)


def ilk_davet_olustur(eposta: str, bitis: date, teknik: bool = False) -> tuple[Davet, str]:
    """Yalnızca ``manage.py ilk_yonetici`` içindir: ilk Başkan veya ilk Teknik sorumlu daveti.

    Etkin bir Başkan (ya da ``teknik=True`` iken etkin bir Teknik sorumlu) varken çalışmaz;
    sonraki hesaplar panelden, yetki kurallarıyla açılır.
    """
    if teknik:
        rol, gorev_adi = Rol.TEKNIK, ""
        var_mi = RolAtamasi.objects.etkin().filter(rol=Rol.TEKNIK).exists()
        mesaj = "Etkin bir Teknik sorumlu zaten var; yeni teknik hesaplar panelden davet edilir."
    else:
        rol, gorev_adi = Rol.YONETIM_KURULU, GOREV_BASKAN
        var_mi = RolAtamasi.objects.etkin().filter(rol=Rol.YONETIM_KURULU, gorev_adi=GOREV_BASKAN).exists()
        mesaj = "Etkin bir Başkan zaten var; diğer hesaplar panelden davet edilir."
    if var_mi:
        raise ValidationError(mesaj)
    return _davet_kaydet(None, eposta, rol, bitis, gorev_adi, kaynak="ilk_yonetici")


def _davet_kaydet(davet_eden, eposta: str, rol: str, bitis: date, gorev_adi: str, kaynak: str = "") -> tuple[Davet, str]:
    eposta = get_user_model().objects.normalize_email(eposta).lower()
    if get_user_model().objects.filter(email__iexact=eposta).exists():
        raise ValidationError({"eposta": "Bu e-postayla bir hesap zaten var. Rolü Kullanıcılar ekranından atayın."})
    _tarihleri_denetle(timezone.localdate(), bitis)

    token = secrets.token_urlsafe(32)
    with transaction.atomic():
        Davet.objects.filter(eposta__iexact=eposta, kullanildi__isnull=True).delete()
        davet = Davet.objects.create(
            eposta=eposta,
            rol=rol,
            gorev_adi=gorev_adi.strip(),
            bitis=bitis,
            token_ozeti=_ozet(token),
            davet_eden=davet_eden,
        )
        kaydet(
            Eylem.DAVET,
            kullanici=davet_eden,
            nesne=davet,
            ayrinti={"rol": rol, "gorev_adi": davet.gorev_adi, "bitis": bitis.isoformat()}
            | ({"kaynak": kaynak} if kaynak else {}),
        )
    return davet, token


def davet_bul(token: str) -> Davet | None:
    """Geçerli (kullanılmamış, süresi dolmamış) daveti döndürür; yoksa ``None``."""
    if not token:
        return None
    davet = Davet.objects.filter(token_ozeti=_ozet(token)).first()
    if davet is None or not davet.gecerli_mi():
        return None
    return davet


def daveti_kullan(token: str, sifre: str, ad: str = "", soyad: str = ""):
    """Daveti kabul eder: hesabı açar, rolü atar, daveti kapatır. Kullanıcıyı döndürür.

    Geçersiz davette ``ValidationError`` verir; nedenini (süresi dolmuş, kullanılmış, hiç
    olmamış) ayırt etmez.
    """
    Kullanici = get_user_model()
    with transaction.atomic():
        davet = Davet.objects.select_for_update().filter(token_ozeti=_ozet(token or "")).first()
        if davet is None or not davet.gecerli_mi():
            raise ValidationError("Davet bağlantısı geçersiz veya süresi dolmuş. Sizi davet eden kişiden yenisini isteyin.")
        if Kullanici.objects.filter(email__iexact=davet.eposta).exists():
            raise ValidationError("Bu e-postayla bir hesap zaten var.")

        kullanici = Kullanici(email=davet.eposta, first_name=ad.strip(), last_name=soyad.strip())
        validate_password(sifre, user=kullanici)
        kullanici.set_password(sifre)
        kullanici.save()

        bugun = timezone.localdate()
        atama = RolAtamasi.objects.create(
            kullanici=kullanici,
            rol=davet.rol,
            gorev_adi=davet.gorev_adi,
            baslangic=bugun,
            bitis=max(davet.bitis, bugun),
            atayan=davet.davet_eden,
        )
        davet.kullanildi = timezone.now()
        davet.save(update_fields=["kullanildi"])

        kaydet(Eylem.DAVET_KABUL, kullanici=kullanici, nesne=davet)
        kaydet(Eylem.ROL_ATAMA, kullanici=davet.davet_eden, nesne=atama, ayrinti=_atama_ayrintisi(atama) | {"kaynak": "davet"})
    return kullanici


def rol_ata(atayan, kullanici, rol: str, bitis: date, gorev_adi: str = "", baslangic: date | None = None) -> RolAtamasi:
    _rol_denetle(rol)
    if not rolunu_degistirebilir_mi(atayan, kullanici, rol):
        raise PermissionDenied("Bu rolü atama yetkiniz yok. Kendi rollerinizi değiştiremezsiniz.")
    if not kullanici.is_active:
        raise ValidationError("Kapatılmış bir hesaba rol atanamaz.")
    baslangic = baslangic or timezone.localdate()
    _tarihleri_denetle(baslangic, bitis)
    with transaction.atomic():
        atama = RolAtamasi.objects.create(
            kullanici=kullanici, rol=rol, gorev_adi=gorev_adi.strip(), baslangic=baslangic, bitis=bitis, atayan=atayan
        )
        kaydet(Eylem.ROL_ATAMA, kullanici=atayan, nesne=atama, ayrinti=_atama_ayrintisi(atama))
    return atama


def rol_kaldir(kaldiran, atama: RolAtamasi) -> None:
    """Rol atamasını kaldırır. İz işlem kaydında kalır."""
    if not rolunu_degistirebilir_mi(kaldiran, atama.kullanici, atama.rol):
        raise PermissionDenied("Bu rolü kaldırma yetkiniz yok. Kendi rollerinizi değiştiremezsiniz.")
    with transaction.atomic():
        kaydet(Eylem.ROL_KALDIRMA, kullanici=kaldiran, nesne=atama, ayrinti=_atama_ayrintisi(atama))
        atama.delete()


def hesabi_kapat(kapatan, kullanici) -> None:
    """Hesabı kapatır (``is_active=False``). Açık oturumlar bir sonraki istekte düşer.
    Rol atamaları silinmez; kapatılmış hesabın rolü zaten yetki vermez.
    """
    if not hesabi_kapatabilir_mi(kapatan, kullanici):
        raise PermissionDenied("Bu hesabı kapatma yetkiniz yok.")
    with transaction.atomic():
        kullanici.is_active = False
        kullanici.save(update_fields=["is_active"])
        kaydet(Eylem.HESAP_KAPATMA, kullanici=kapatan, nesne=kullanici)


def iki_adimi_sifirla(teknik, kullanici) -> int:
    """Kullanıcının 2FA cihazlarını siler; bir sonraki girişte yeniden kurar. Silinen sayıyı döndürür."""
    from django_otp.plugins.otp_totp.models import TOTPDevice

    if not teknik_mi(teknik) or kullanici.pk == teknik.pk:
        raise PermissionDenied("2FA'yı yalnızca teknik sorumlu, başka bir hesap için sıfırlayabilir.")
    with transaction.atomic():
        silinen, _ = TOTPDevice.objects.filter(user=kullanici).delete()
        kaydet(Eylem.IKI_ADIM_SIFIRLAMA, kullanici=teknik, nesne=kullanici, ayrinti={"silinen_cihaz": silinen})
    return silinen


def kilidi_ac(teknik, kullanici) -> None:
    """Hatalı giriş kilidini (django-axes) kaldırır."""
    from axes.utils import reset

    if not teknik_mi(teknik):
        raise PermissionDenied("Hesap kilidini yalnızca teknik sorumlu açabilir.")
    reset(username=kullanici.email.lower())
    kaydet(Eylem.KILIT_ACMA, kullanici=teknik, nesne=kullanici)


def sifre_baglantisi_olustur(teknik, kullanici) -> tuple[SifreBelirleme, str]:
    """Şifre belirleme bağlantısı oluşturur ve belirteci döndürür (yalnızca bir kez; e-postayla gider).

    Yalnızca teknik sorumlu, başka ve açık bir hesap için. Kişinin kullanılmamış eski bağlantıları
    geçersiz olur. Şifreyi yalnızca kişi belirler; 2FA'ya dokunulmaz.
    """
    if not teknik_mi(teknik) or kullanici.pk == teknik.pk:
        raise PermissionDenied("Şifre belirleme bağlantısını yalnızca teknik sorumlu, başka bir hesap için gönderebilir.")
    if not kullanici.is_active:
        raise ValidationError("Kapatılmış bir hesaba şifre belirleme bağlantısı gönderilemez.")
    token = secrets.token_urlsafe(32)
    with transaction.atomic():
        SifreBelirleme.objects.filter(kullanici=kullanici, kullanildi__isnull=True).delete()
        kayit = SifreBelirleme.objects.create(kullanici=kullanici, token_ozeti=_ozet(token), olusturan=teknik)
        kaydet(Eylem.SIFRE_BAGLANTISI, kullanici=teknik, nesne=kullanici)
    return kayit, token


def sifre_baglantisi_bul(token: str) -> SifreBelirleme | None:
    """Geçerli (kullanılmamış, süresi dolmamış, hesabı açık) bağlantıyı döndürür; yoksa ``None``."""
    if not token:
        return None
    kayit = SifreBelirleme.objects.select_related("kullanici").filter(token_ozeti=_ozet(token)).first()
    if kayit is None or not kayit.gecerli_mi():
        return None
    return kayit


def sifreyi_belirle(token: str, sifre: str):
    """Bağlantıyla yeni şifreyi kaydeder, bağlantıyı kapatır, hatalı giriş kilidini kaldırır.

    Şifre değişince kişinin açık oturumları düşer. Geçersiz bağlantıda ``ValidationError``.
    """
    from axes.utils import reset

    with transaction.atomic():
        kayit = (
            SifreBelirleme.objects.select_for_update().select_related("kullanici").filter(token_ozeti=_ozet(token or "")).first()
        )
        if kayit is None or not kayit.gecerli_mi():
            raise ValidationError("Bağlantı geçersiz veya süresi dolmuş. Teknik sorumludan yenisini isteyin.")
        kullanici = kayit.kullanici
        validate_password(sifre, user=kullanici)
        kullanici.set_password(sifre)
        kullanici.save(update_fields=["password"])
        kayit.kullanildi = timezone.now()
        kayit.save(update_fields=["kullanildi"])
        kaydet(Eylem.SIFRE_DEGISTIRME, kullanici=kullanici, ayrinti={"kaynak": "sifre_baglantisi"})
    reset(username=kullanici.email.lower())
    return kullanici
