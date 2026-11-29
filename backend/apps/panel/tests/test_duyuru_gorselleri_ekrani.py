"""Duyuru görseli ve PDF yükleme, kapak: yetkisiz erişim ve akış."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.duyurular.models import Duyuru, Etiket
from apps.duyurular.tests.test_gorseller import jpeg, pdf

pytestmark = pytest.mark.django_db
GORSEL = reverse("panel:duyuru_gorsel")
BELGE = reverse("panel:duyuru_belge")


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


def test_giris_yapmamis_yonlendirilir(client):
    for adres in (GORSEL, BELGE):
        assert client.post(adres)["Location"].startswith(reverse("panel:giris")), adres


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK, Rol.DANISMAN])
def test_yetkisiz_roller_yukleyemez(client, kullanici_yap, tam_giris, rol):
    tam_giris(kullanici_yap(rol))
    assert client.post(GORSEL, {"dosya": jpeg()}).status_code == 403
    assert client.post(BELGE, {"dosya": pdf()}).status_code == 403


def test_suresi_dolmus_rol(client, kullanici_yap, tam_giris):
    gecmis = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.EDITOR, bitis=gecmis, baslangic=gecmis - timedelta(days=30)))
    assert client.post(GORSEL, {"dosya": jpeg()}).status_code == 403
    assert client.post(BELGE, {"dosya": pdf()}).status_code == 403


def test_yukleme_json_doner(client, tam_giris, editor):
    tam_giris(editor)
    yanit = client.post(GORSEL, {"dosya": jpeg()})
    assert yanit.status_code == 200 and yanit.json()["adres"].startswith("/medya/duyurular/gorseller/")
    yanit = client.post(BELGE, {"dosya": pdf()})
    assert yanit.status_code == 200 and yanit.json()["adres"].startswith("/medya/duyurular/belgeler/")
    for adres, yanlis in ((GORSEL, pdf()), (BELGE, jpeg())):
        hata = client.post(adres, {"dosya": yanlis})
        assert hata.status_code == 400 and "hata" in hata.json()
        assert client.get(adres).status_code == 405


def test_kapak_formdan_yuklenir_ve_onizlemede_gorunur(client, tam_giris, editor):
    tam_giris(editor)
    veri = {"baslik": "Atölye", "etiket": Etiket.DUYURU, "ozet": "Özet", "govde": "<p>x</p>", "islem": "kaydet",
            "kapak_alt": "Atölyeden bir kare", "etkinlik_bicimi": "yuz_yuze"}
    yanit = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": jpeg()})
    d = Duyuru.objects.get()
    assert yanit["Location"] == reverse("panel:duyuru", args=[d.pk]) and d.kapak_gorseli
    sayfa = client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    assert d.kapak_gorseli.url in sayfa and ">Atölyeden bir kare</figcaption>" in sayfa
    hatali = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": pdf()})
    assert hatali.status_code == 200 and "form-hata" in hatali.content.decode()
    assert Duyuru.objects.count() == 1


def test_yeni_duyuru_ekraninda_editor_yukleme_adresleri(client, tam_giris, editor):
    """Görsel ve PDF düğmeleri kaydedilmemiş yeni duyuruda da çalışır."""
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyuru_yeni")).content.decode()
    assert f'data-gorsel-adresi="{GORSEL}"' in sayfa and f'data-belge-adresi="{BELGE}"' in sayfa
    assert "panel/editor.js?v=" in sayfa  # sürüm eki: eski betik önbellekten gelmez


def test_ozetsiz_onaya_gonderilince_taslak_ve_kapak_kaydedilir(client, tam_giris, editor):
    """2026-11-29 hatası: özet boşken form reddediliyor, seçilen kapak sessizce kayboluyordu."""
    tam_giris(editor)
    veri = {"baslik": "Atölye", "etiket": Etiket.DUYURU, "ozet": "", "govde": "<p>x</p>", "islem": "onaya_gonder",
            "kapak_alt": "Salon", "etkinlik_bicimi": "yuz_yuze"}
    yanit = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": jpeg()}, follow=True)
    d = Duyuru.objects.get()
    assert d.durum == "taslak" and d.kapak_gorseli and d.kapak_alt == "Salon"
    sayfa = yanit.content.decode()
    assert "Özet boş." in sayfa and "Taslak kaydedildi." in sayfa


def test_hatali_formda_secilen_kapagin_kaydedilmedigi_soylenir(client, tam_giris, editor):
    tam_giris(editor)
    veri = {"baslik": "", "etiket": Etiket.DUYURU, "ozet": "x", "govde": "<p>x</p>", "islem": "kaydet",
            "etkinlik_bicimi": "yuz_yuze"}
    yanit = client.post(reverse("panel:duyuru_yeni"), {**veri, "kapak": jpeg()})
    assert "seçtiğiniz görsel kaydedilmedi" in yanit.content.decode()
    assert not Duyuru.objects.exists()


def test_kapak_alt_yazisi_onizlemede_gorunur(client, tam_giris, editor):
    from apps.duyurular import servisler

    d = servisler.kaydet_duyuru(editor, {"baslik": "A", "etiket": Etiket.DUYURU, "ozet": "x", "govde": "<p>x</p>",
                                         "kapak_alt": "Atölyeden bir kare"}, kapak=jpeg())
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    assert "<figcaption data-onizleme-kapak-yazi>Atölyeden bir kare</figcaption>" in sayfa
    assert "Kapak görselini değiştir" in sayfa


def test_tam_sayfa_onizleme_yeni_sekmede_ve_dosya_secici(client, tam_giris, editor):
    """Önizleme bağlantısı düzenleme sayfasını terk etmez (kaydedilmemiş değişiklik uyarısı çıkmaz);
    yüklü kapak varken dosya kutusu "Dosya seçilmedi" yerine "Yüklü görsel kalacak" der (dosya.js)."""
    from apps.duyurular import servisler

    d = servisler.kaydet_duyuru(editor, {"baslik": "A", "etiket": Etiket.DUYURU, "ozet": "x", "govde": "<p>x</p>"}, kapak=jpeg())
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    assert f'href="{reverse("panel:duyuru_onizleme", args=[d.pk])}" target="_blank"' in sayfa
    assert 'data-yuklu="Yüklü görsel kalacak"' in sayfa and "panel/dosya.js" in sayfa
