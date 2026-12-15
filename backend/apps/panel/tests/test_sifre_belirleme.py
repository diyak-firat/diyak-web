"""Şifre belirleme bağlantısı (PANEL.md §9): yalnızca teknik sorumlu, başka ve açık bir hesap için
gönderir; bağlantı tek kullanımlık ve 48 saat geçerli; şifreyi kişi belirler, 2FA değişmez.
"""

import logging
from datetime import timedelta

import pytest
from axes.models import AccessAttempt
from django.core import mail
from django.urls import reverse
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts import servisler
from apps.accounts.models import GOREV_BASKAN, Rol, RolAtamasi, SifreBelirleme
from apps.denetim.models import Eylem, IslemKaydi
from config.kayit import GizliYolSuzgeci, gizle

pytestmark = pytest.mark.django_db

YENI = "yepyeni-ve-ozgun-sifre-2026"


@pytest.fixture
def hedef(kullanici_yap):
    k = kullanici_yap(Rol.EDITOR, email="hedef@ornek.org", first_name="Ayşe", last_name="Yılmaz")
    TOTPDevice.objects.create(user=k, name="Telefon", confirmed=True)
    return k


def _adres(hedef):
    return reverse("panel:kullanici_sifre_baglantisi", args=[hedef.pk])


def _baglanti(teknik, hedef):
    return servisler.sifre_baglantisi_olustur(teknik, hedef)


def _formu_ac(client, token):
    return client.get(reverse("panel:sifre_baglantisi", args=[token]))


def _gonder(client, sifre=YENI, tekrar=None):
    return client.post(reverse("panel:sifre_belirle"), {"sifre1": sifre, "sifre2": tekrar or sifre})


# --- Bağlantıyı gönderme: yetki ---


def test_giris_yapmamis_kisi_giris_sayfasina_gider(client, hedef):
    for yanit in (client.get(_adres(hedef)), client.post(_adres(hedef))):
        assert yanit.status_code == 302 and yanit["Location"].startswith(reverse("panel:giris"))
    assert not SifreBelirleme.objects.exists()


def test_2fa_dogrulanmamis_teknik_gonderemez(client, teknik, hedef):
    TOTPDevice.objects.create(user=teknik, name="T", confirmed=True)
    client.force_login(teknik)
    assert client.post(_adres(hedef))["Location"] == reverse("panel:iki_adim")
    assert not SifreBelirleme.objects.exists()


@pytest.mark.parametrize(
    "rol,gorev",
    [(None, ""), (Rol.EDITOR, ""), (Rol.DANISMAN, ""), (Rol.YONETIM_KURULU, ""), (Rol.YONETIM_KURULU, GOREV_BASKAN)],
)
def test_teknik_olmayan_gonderemez(client, kullanici_yap, tam_giris, hedef, rol, gorev):
    tam_giris(kullanici_yap(rol, gorev))
    assert client.get(_adres(hedef)).status_code == 403
    assert client.post(_adres(hedef)).status_code == 403
    assert not SifreBelirleme.objects.exists() and not mail.outbox


def test_baskan_dugmeyi_gormez(client, tam_giris, baskan, hedef):
    tam_giris(baskan)
    detay = client.get(reverse("panel:kullanici", args=[hedef.pk]))
    assert detay.status_code == 200 and _adres(hedef) not in detay.content.decode()


def test_suresi_dolmus_teknik_gonderemez(client, kullanici_yap, tam_giris, hedef):
    dun = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.TEKNIK, baslangic=dun - timedelta(days=300), bitis=dun))
    assert client.post(_adres(hedef)).status_code == 403
    assert not SifreBelirleme.objects.exists()


def test_teknik_kendine_gonderemez(client, tam_giris, teknik):
    tam_giris(teknik)
    assert client.post(_adres(teknik)).status_code == 403
    assert "sifre-baglantisi" not in client.get(reverse("panel:kullanici", args=[teknik.pk])).content.decode()
    assert not SifreBelirleme.objects.exists()


def test_kapatilmis_hesaba_gonderilemez(client, tam_giris, teknik, hedef):
    hedef.is_active = False
    hedef.save()
    tam_giris(teknik)
    assert client.post(_adres(hedef)).status_code == 403
    assert not SifreBelirleme.objects.exists()


def test_servis_de_yetkiyi_denetler(baskan, teknik, hedef):
    from django.core.exceptions import PermissionDenied, ValidationError

    with pytest.raises(PermissionDenied):
        _baglanti(baskan, hedef)
    with pytest.raises(PermissionDenied):
        _baglanti(teknik, teknik)
    hedef.is_active = False
    with pytest.raises(ValidationError):
        _baglanti(teknik, hedef)


# --- Bağlantıyı gönderme: işlem ---


def test_teknik_onay_sayfasindan_gonderir(client, tam_giris, teknik, hedef):
    tam_giris(teknik)
    detay = client.get(reverse("panel:kullanici", args=[hedef.pk])).content.decode()
    assert _adres(hedef) in detay
    onay = client.get(_adres(hedef))
    assert onay.status_code == 200 and "48 saat" in onay.content.decode()
    assert not SifreBelirleme.objects.exists()

    yanit = client.post(_adres(hedef), follow=True)
    assert "adresine gönderildi" in yanit.content.decode()
    kayit = SifreBelirleme.objects.get()
    assert kayit.kullanici == hedef and kayit.olusturan == teknik and kayit.kullanildi is None
    assert len(mail.outbox) == 1
    eposta = mail.outbox[0]
    assert eposta.to == ["hedef@ornek.org"]
    assert "/sifre/" in eposta.body and "tek kullanımlıktır" in eposta.body
    # Belirtecin kendisi saklanmaz.
    token = eposta.body.split("/sifre/")[1].split("/")[0]
    assert kayit.token_ozeti != token and len(kayit.token_ozeti) == 64
    islem = IslemKaydi.objects.get(eylem=Eylem.SIFRE_BAGLANTISI)
    assert islem.kullanici == teknik and islem.nesne_id == str(hedef.pk)
    assert token not in str(islem.ayrinti)
    # Şifre ve 2FA henüz değişmedi.
    hedef.refresh_from_db()
    assert hedef.check_password("uzun-ve-guclu-sifre-2026")
    assert TOTPDevice.objects.filter(user=hedef).exists()


def test_yeni_baglanti_eskisini_gecersiz_kilar(client, teknik, hedef):
    _, eski = _baglanti(teknik, hedef)
    _, yeni = _baglanti(teknik, hedef)
    assert servisler.sifre_baglantisi_bul(eski) is None
    assert servisler.sifre_baglantisi_bul(yeni) is not None
    assert _formu_ac(client, eski).status_code == 404


def test_eposta_gitmezse_soylenir_baglanti_gosterilmez(client, tam_giris, teknik, hedef, settings):
    settings.EMAIL_BACKEND = "apps.panel.tests.test_sifre_belirleme.BozukArka"
    tam_giris(teknik)
    yanit = client.post(_adres(hedef), follow=True)
    icerik = yanit.content.decode()
    assert "gönderilemedi" in icerik and "/sifre/" not in icerik.replace(_adres(hedef), "")
    assert SifreBelirleme.objects.exists()


class BozukArka:
    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, mesajlar):
        raise OSError("bağlantı yok")


# --- Şifreyi belirleme ---


def test_kisi_sifresini_belirler(client, teknik, hedef):
    hedef_istemci = client.__class__()
    hedef_istemci.force_login(hedef)
    _, token = _baglanti(teknik, hedef)
    mail.outbox.clear()

    yanit = _formu_ac(client, token)
    assert yanit.status_code == 302 and yanit.url == reverse("panel:sifre_belirle")
    form = client.get(reverse("panel:sifre_belirle"))
    assert form.status_code == 200 and "hedef@ornek.org" in form.content.decode()
    assert token not in form.content.decode()

    yanit = _gonder(client)
    assert yanit.status_code == 302 and yanit.url == reverse("panel:giris")
    assert "Şifreniz belirlendi" in client.get(yanit.url).content.decode()

    hedef.refresh_from_db()
    assert hedef.check_password(YENI)
    assert TOTPDevice.objects.filter(user=hedef, confirmed=True).exists()  # 2FA'ya dokunulmaz
    assert SifreBelirleme.objects.get().kullanildi is not None
    islem = IslemKaydi.objects.get(eylem=Eylem.SIFRE_DEGISTIRME)
    assert islem.kullanici == hedef and islem.ayrinti == {"kaynak": "sifre_baglantisi"}
    assert [e.subject for e in mail.outbox] == ["DİYAK Panel: şifreniz değiştirildi"]
    # Kişinin açık oturumları düşer; bağlantıyla oturum açılmaz.
    assert hedef_istemci.get(reverse("panel:ana")).status_code == 302
    assert "_auth_user_id" not in client.session


def test_baglanti_ikinci_kez_kullanilamaz(client, teknik, hedef):
    _, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    eski_oturum = client.cookies["sessionid"].value
    _gonder(client)
    client.cookies["sessionid"] = eski_oturum
    ikinci = _gonder(client, "baska-bir-uzun-sifre-2026")
    assert ikinci.status_code == 404
    assert "Şifrenizi az önce belirlediyseniz" in ikinci.content.decode()
    hedef.refresh_from_db()
    assert hedef.check_password(YENI)
    assert _formu_ac(client, token).status_code == 404


def test_suresi_dolmus_baglanti(client, teknik, hedef):
    kayit, token = _baglanti(teknik, hedef)
    SifreBelirleme.objects.filter(pk=kayit.pk).update(olusturma=timezone.now() - timedelta(hours=48, minutes=1))
    assert _formu_ac(client, token).status_code == 404


def test_sure_form_acikken_dolarsa_kaydedilmez(client, teknik, hedef):
    kayit, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    SifreBelirleme.objects.filter(pk=kayit.pk).update(olusturma=timezone.now() - timedelta(hours=49))
    assert _gonder(client).status_code == 404
    hedef.refresh_from_db()
    assert not hedef.check_password(YENI)


def test_hesap_kapatilinca_baglanti_gecersiz(client, teknik, hedef):
    _, token = _baglanti(teknik, hedef)
    hedef.is_active = False
    hedef.save()
    assert _formu_ac(client, token).status_code == 404


def test_uydurma_ve_bos_baglanti(client):
    assert _formu_ac(client, "uydurma-belirtec").status_code == 404
    assert client.get(reverse("panel:sifre_belirle")).status_code == 404
    assert _gonder(client).status_code == 404


@pytest.mark.parametrize("sifre,tekrar", [("123456789012", None), ("kisa", None), (YENI, "farkli-bir-sifre-2026")])
def test_zayif_veya_uyusmayan_sifre_reddedilir(client, teknik, hedef, sifre, tekrar):
    _, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    yanit = _gonder(client, sifre, tekrar)
    assert yanit.status_code == 200
    hedef.refresh_from_db()
    assert hedef.check_password("uzun-ve-guclu-sifre-2026")
    assert SifreBelirleme.objects.get().kullanildi is None


def test_e_postaya_benzer_sifre_reddedilir(client, teknik, hedef):
    _, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    assert _gonder(client, "hedef@ornek.org").status_code == 200


def test_sifre_belirlenince_giris_kilidi_kalkar(client, teknik, hedef):
    for _ in range(5):
        client.post(reverse("panel:giris"), {"username": "hedef@ornek.org", "password": "yanlis-sifre-000"})
    assert AccessAttempt.objects.filter(username="hedef@ornek.org").exists()
    _, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    _gonder(client)
    assert not AccessAttempt.objects.filter(username="hedef@ornek.org").exists()
    yanit = client.post(reverse("panel:giris"), {"username": "hedef@ornek.org", "password": YENI})
    assert yanit.status_code == 302 and yanit["Location"] == reverse("panel:iki_adim")


def test_oturumu_acik_kisi_baglantiyi_acinca_oturumu_kapanir(client, tam_giris, teknik, hedef):
    _, token = _baglanti(teknik, hedef)
    tam_giris(teknik)
    _formu_ac(client, token)
    assert "_auth_user_id" not in client.session


def test_rolsuz_ama_acik_hesap_da_kullanabilir(client, teknik, hedef):
    RolAtamasi.objects.filter(kullanici=hedef).delete()
    _, token = _baglanti(teknik, hedef)
    _formu_ac(client, token)
    assert _gonder(client).status_code == 302


# --- Kayıtlarda gizleme ---


def test_sifre_belirteci_kayitlarda_gizlenir():
    assert gizle("GET /sifre/abcDEF_123-x/ HTTP/1.1") == "GET /sifre/***/ HTTP/1.1"
    assert gizle("GET /hesabim/sifre/ HTTP/1.1") == "GET /hesabim/sifre/ HTTP/1.1"
    kayit = logging.LogRecord("django.request", logging.WARNING, __file__, 1, "Not Found: %s", ("/sifre/gizli123/",), None)
    assert GizliYolSuzgeci().filter(kayit)
    assert kayit.getMessage() == "Not Found: /sifre/***/"
