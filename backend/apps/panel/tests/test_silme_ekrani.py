"""Silme ekranları: istek, onay penceresi, Başkan / Başkan Yrd. kararı, yetkisiz erişim (K-32)."""

from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.panel.ozet import ozet_gonder
from apps.accounts.models import Rol
from apps.duyurular import servisler
from apps.duyurular.models import Durum, Duyuru, Etiket, SilmeIstegi
from apps.formlar.models import AydinlatmaMetni, Form, Yanit
from apps.onay import akis

pytestmark = pytest.mark.django_db
VERI = {"baslik": "NLP atölyesi", "etiket": Etiket.ETKINLIK, "ozet": "Kısa özet.", "govde": "<p>Metin</p>"}


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def yayinda(editor, yk):
    d = servisler.kaydet_duyuru(
        editor, VERI, etkinlik_bilgisi={"baslangic": timezone.now() + timedelta(days=5), "yer": "[Salon]"}
    )
    akis.onayla(yk, akis.onaya_gonder(editor, d))
    d.refresh_from_db()
    return d


@pytest.fixture
def istek(editor, yayinda):
    return servisler.silme_istegi_gonder(editor, yayinda, "Etkinlik ertelendi.")


def adresler(d, i):
    return {
        "sil": reverse("panel:duyuru_sil", args=[d.pk]),
        "istek": reverse("panel:duyuru_silme_istegi", args=[d.pk]),
        "onayla": reverse("panel:duyuru_silme_onayla", args=[d.pk, i.pk]),
        "reddet": reverse("panel:duyuru_silme_reddet", args=[d.pk, i.pk]),
    }


def test_giris_yapmamis_yonlendirilir(client, yayinda, istek):
    for ad, adres in adresler(yayinda, istek).items():
        assert client.post(adres)["Location"].startswith(reverse("panel:giris")), ad
    assert Duyuru.objects.exists()


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK, Rol.DANISMAN])
def test_yetkisiz_roller(client, kullanici_yap, tam_giris, yayinda, istek, rol):
    tam_giris(kullanici_yap(rol))
    for ad, adres in adresler(yayinda, istek).items():
        assert client.post(adres, {"gerekce": "x", "not": "x"}).status_code == 403, ad
    assert Duyuru.objects.get().durum == Durum.YAYINDA


def test_editor_ve_yk_dogrudan_silemez_ve_karar_veremez(client, tam_giris, editor, yk, yayinda, istek):
    for kisi in (editor, yk):
        tam_giris(kisi)
        a = adresler(yayinda, istek)
        assert client.get(a["sil"]).status_code == 403
        assert client.post(a["sil"]).status_code == 403
        assert client.post(a["onayla"]).status_code == 403
        assert client.post(a["reddet"]).status_code == 403
    assert Duyuru.objects.exists()


def test_suresi_dolmus_baskan_karar_veremez(client, kullanici_yap, tam_giris, yayinda, istek):
    from apps.accounts.models import GOREV_BASKAN

    dun = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, baslangic=dun - timedelta(days=100), bitis=dun))
    assert client.post(adresler(yayinda, istek)["onayla"]).status_code == 403
    assert Duyuru.objects.exists()


def test_editor_istek_gonderir_baskana_eposta_gider(client, tam_giris, editor, yayinda, baskan):
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyuru", args=[yayinda.pk])).content.decode()
    assert "Silme isteği gönder" in sayfa and "data-silme-penceresi" not in sayfa
    adres = reverse("panel:duyuru_silme_istegi", args=[yayinda.pk])
    assert client.post(adres, {"gerekce": ""}).status_code == 200 and not SilmeIstegi.objects.exists()
    client.post(adres, {"gerekce": "Etkinlik ertelendi."})
    assert SilmeIstegi.objects.get().gerekce == "Etkinlik ertelendi."
    assert mail.outbox == []
    ozet_gonder()
    assert [m.to for m in mail.outbox] == [[baskan.email]]
    assert "Silme isteği · duyuru" in mail.outbox[0].body
    assert "Etkinlik ertelendi" not in mail.outbox[0].body  # gerekçe e-postaya girmez, panelde görünür
    sayfa = client.get(reverse("panel:duyuru", args=[yayinda.pk])).content.decode()
    assert "Silme isteği bekliyor" in sayfa and "Silme isteği gönder" not in sayfa
    assert client.get(adres).status_code == 403  # ikinci istek açılmaz


def test_baskan_istegi_onay_penceresiyle_onaylar(client, tam_giris, baskan, editor, yayinda, istek):
    tam_giris(baskan)
    assert [r["tur"] for r in client.get(reverse("panel:ana")).context["onay_satirlari"]] == ["Silme isteği · duyuru"]
    sayfa = client.get(reverse("panel:duyuru", args=[yayinda.pk])).content.decode()
    onay = reverse("panel:duyuru_silme_onayla", args=[yayinda.pk, istek.pk])
    assert "data-silme-penceresi" in sayfa and f'action="{onay}"' in sayfa
    assert "Duyuru, etkinlik ve" in sayfa or "Duyuru ve etkinlik kalıcı olarak silinecek" in sayfa
    # Onay penceresi açılmadan GET ile hiçbir şey silinmez.
    assert client.get(onay).status_code == 405
    yanit = client.post(onay)
    assert yanit["Location"] == reverse("panel:duyurular") and not Duyuru.objects.exists()
    assert mail.outbox[-1].to == [editor.email] and "onaylandı" in mail.outbox[-1].subject


def test_baskan_reddeder(client, tam_giris, baskan, editor, yayinda, istek):
    tam_giris(baskan)
    client.post(reverse("panel:duyuru_silme_reddet", args=[yayinda.pk, istek.pk]), {"not": "Kalsın."})
    istek.refresh_from_db()
    assert istek.durum == "reddedildi" and Duyuru.objects.exists()
    assert mail.outbox[-1].to == [editor.email] and "reddedildi" in mail.outbox[-1].subject


def test_baskan_dogrudan_silerken_js_kapaliysa_onay_sayfasi(client, tam_giris, baskan, yayinda):
    tam_giris(baskan)
    adres = reverse("panel:duyuru_sil", args=[yayinda.pk])
    sayfa = client.get(adres)
    assert sayfa.status_code == 200 and "silinsin mi?" in sayfa.content.decode() and Duyuru.objects.exists()
    client.post(adres)
    assert not Duyuru.objects.exists()


def test_yanitli_etkinlik_iptal_edilir(client, tam_giris, baskan, yayinda):
    metin = AydinlatmaMetni.objects.get(surum=1)
    form = Form.objects.create(etkinlik=yayinda.etkinlik, baslik="Kayıt", kapanis=timezone.now() + timedelta(days=3), aydinlatma_metni=metin)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    tam_giris(baskan)
    sayfa = client.get(reverse("panel:duyuru", args=[yayinda.pk])).content.decode()
    assert "iptal edilir" in sayfa and "Etkinliği iptal et" in sayfa
    yanit = client.post(reverse("panel:duyuru_sil", args=[yayinda.pk]), follow=True)
    icerik = yanit.content.decode()
    assert "iptal edildi" in icerik and "İptal edildi" in icerik
    assert Duyuru.objects.get().durum == Durum.IPTAL and Yanit.objects.count() == 1
    assert "data-silme-penceresi" not in icerik  # iptal edilen yeniden silinmez
