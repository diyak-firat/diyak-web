"""Silme isteği, Başkan / Başkan Yrd. onayı ve yanıtlı etkinliğin iptali (K-32)."""

from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import GOREV_BASKAN_YARDIMCISI, Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.duyurular import servisler
from apps.duyurular.models import Durum, Duyuru, Etiket, SilmeIstegi, SilmeIstegiDurumu
from apps.etkinlikler.models import Etkinlik
from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Yanit
from apps.onay import akis

pytestmark = pytest.mark.django_db
VERI = {"baslik": "NLP atölyesi", "etiket": Etiket.ETKINLIK, "ozet": "Kısa özet.", "govde": "<p>Metin</p>"}
ZAMAN = timezone.now() + timedelta(days=10)


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR)


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman")


@pytest.fixture
def yardimci(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN_YARDIMCISI)


def etkinlik_duyurusu(editor, yk=None):
    d = servisler.kaydet_duyuru(editor, VERI, etkinlik_bilgisi={"baslangic": ZAMAN, "yer": "[Salon]"})
    if yk is not None:
        akis.onayla(yk, akis.onaya_gonder(editor, d))
        d.refresh_from_db()
    return d


def form_ekle(duyuru, yanitli=False):
    metin = AydinlatmaMetni.objects.get(surum=1)
    form = Form.objects.create(etkinlik=duyuru.etkinlik, baslik="Kayıt", kapanis=ZAMAN, aydinlatma_metni=metin)
    if yanitli:
        Yanit.objects.create(form=form, cevaplar={"ad": "Ayşe"}, aydinlatma_surumu=metin)
    return form


def test_editor_kendi_formsuz_taslagini_siler_baskasininkini_silemez(editor, kullanici_yap):
    d = etkinlik_duyurusu(editor)
    baska = kullanici_yap(Rol.EDITOR)
    assert not servisler.dogrudan_silebilir_mi(baska, d)
    with pytest.raises(PermissionDenied):
        servisler.sil(baska, d)
    assert servisler.sil(editor, d) == "silindi"
    assert not Duyuru.objects.exists() and not Etkinlik.objects.exists()
    assert IslemKaydi.objects.filter(eylem=Eylem.SILME).exists()


def test_formu_olan_taslagi_editor_silemez_istek_gonderir(editor):
    d = etkinlik_duyurusu(editor)
    form_ekle(d)
    assert not servisler.dogrudan_silebilir_mi(editor, d)
    assert servisler.silme_istegi_gonderebilir_mi(editor, d)


@pytest.mark.parametrize("kim", ["editor", "yk"])
def test_yayindaki_duyuruyu_editor_ve_yk_silemez(editor, yk, kim):
    d = etkinlik_duyurusu(editor, yk)
    kisi = {"editor": editor, "yk": yk}[kim]
    with pytest.raises(PermissionDenied):
        servisler.sil(kisi, d)
    assert servisler.silme_istegi_gonderebilir_mi(kisi, d)


def test_istek_onaylaninca_her_sey_silinir(editor, yk, baskan):
    d = etkinlik_duyurusu(editor, yk)
    form_ekle(d)
    with pytest.raises(ValidationError):
        servisler.silme_istegi_gonder(editor, d, "   ")
    istek = servisler.silme_istegi_gonder(editor, d, "Etkinlik ertelendi, yeniden duyurulacak.")
    assert not servisler.silme_istegi_gonderebilir_mi(yk, d)  # bekleyen istek varken ikincisi açılmaz
    with pytest.raises(IntegrityError), transaction.atomic():
        SilmeIstegi.objects.create(duyuru=d, isteyen=yk, gerekce="x")
    with pytest.raises(PermissionDenied):
        servisler.silme_istegini_onayla(yk, istek)  # sıradan YK üyesi onaylayamaz
    assert servisler.silme_istegini_onayla(baskan, istek) == "silindi"
    assert not Duyuru.objects.exists() and not Etkinlik.objects.exists() and not Form.objects.exists()
    kayit = IslemKaydi.objects.get(eylem=Eylem.SILME)
    assert kayit.kullanici == baskan and kayit.ayrinti["isteyen"] == editor.pk and kayit.ayrinti["form_sayisi"] == 1


def test_yanitli_etkinlik_silinmez_iptal_edilir(editor, yk, yardimci):
    d = etkinlik_duyurusu(editor, yk)
    yanitli, bos = form_ekle(d, yanitli=True), form_ekle(d)
    istek = servisler.silme_istegi_gonder(editor, d, "İptal oldu.")
    assert servisler.silme_istegini_onayla(yardimci, istek) == "iptal"
    d.refresh_from_db()
    yanitli.refresh_from_db()
    assert d.durum == Durum.IPTAL and d.etkinlik.iptal_tarihi is not None
    assert yanitli.durum == FormDurumu.KAPALI and Yanit.objects.filter(form=yanitli).count() == 1
    assert not Form.objects.filter(pk=bos.pk).exists()
    istek.refresh_from_db()
    assert istek.durum == SilmeIstegiDurumu.ONAYLANDI and istek.karar_veren == yardimci
    assert IslemKaydi.objects.filter(eylem=Eylem.IPTAL).exists()
    # İptal edilen duyuru düzenlenemez, yeniden silinemez, sitede (API'de) görünmez.
    assert not servisler.duzenleyebilir_mi(yk, d)
    assert not servisler.dogrudan_silebilir_mi(yardimci, d)
    assert not servisler.silme_istegi_gonderebilir_mi(editor, d)


def test_baskan_dogrudan_siler(editor, yk, baskan):
    d = etkinlik_duyurusu(editor, yk)
    assert servisler.dogrudan_silebilir_mi(baskan, d)
    assert servisler.sil(baskan, d) == "silindi"
    assert not Duyuru.objects.exists()


def test_istek_reddi(editor, yk, baskan):
    d = etkinlik_duyurusu(editor, yk)
    istek = servisler.silme_istegi_gonder(editor, d, "Gerek kalmadı.")
    with pytest.raises(PermissionDenied):
        servisler.silme_istegini_reddet(yk, istek, "")
    servisler.silme_istegini_reddet(baskan, istek, "Arşivde kalsın.")
    istek.refresh_from_db()
    assert istek.durum == SilmeIstegiDurumu.REDDEDILDI and istek.karar_notu == "Arşivde kalsın."
    with pytest.raises(ValidationError):
        servisler.silme_istegini_onayla(baskan, istek)
    d.refresh_from_db()
    assert d.durum == Durum.YAYINDA
    assert servisler.silme_istegi_gonderebilir_mi(editor, d)  # reddedildikten sonra yeniden istenebilir


@pytest.mark.parametrize("rol", [Rol.DANISMAN, Rol.TEKNIK, None])
def test_yetkisizler_istek_gonderemez(kullanici_yap, editor, rol):
    d = etkinlik_duyurusu(editor)
    with pytest.raises(PermissionDenied):
        servisler.silme_istegi_gonder(kullanici_yap(rol), d, "x")


def test_suresi_dolmus_baskan_silemez(kullanici_yap, editor, yk):
    from apps.accounts.models import GOREV_BASKAN

    dun = timezone.localdate() - timedelta(days=1)
    eski = kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, baslangic=dun - timedelta(days=100), bitis=dun)
    d = etkinlik_duyurusu(editor, yk)
    with pytest.raises(PermissionDenied):
        servisler.sil(eski, d)
