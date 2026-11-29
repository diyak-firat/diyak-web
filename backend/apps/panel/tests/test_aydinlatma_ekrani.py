"""Aydınlatma metni ekranı (A6): yetkisiz erişim, sürüm açma, kullanılmış sürümün kilidi, saklama kuralı."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.formlar.models import AydinlatmaMetni, Form, Yanit

pytestmark = pytest.mark.django_db


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def metin():
    """İlk sürüm migration ile gelir (formlar uygulaması); testler onu kullanır."""
    m = AydinlatmaMetni.objects.get(surum=1)
    m.baslik, m.saklama_gun = "Aydınlatma", 3650
    m.save()
    return m


def veri(**alanlar):
    return {"baslik": "Aydınlatma v2", "metin": "Yeni metin.\n\nİkinci paragraf.", "yururluk_tarihi": timezone.localdate().isoformat(),
            "kaynak_adresi": "", "saklama_gun": 3650, **alanlar}


def adresler(m):
    return {
        "liste": reverse("panel:form_aydinlatma"),
        "yeni": reverse("panel:form_aydinlatma_yeni"),
        "detay": reverse("panel:form_aydinlatma_metni", args=[m.pk]),
        "sil": reverse("panel:form_aydinlatma_sil", args=[m.pk]),
    }


def test_giris_yapmamis_yonlendirilir(client, metin):
    for adres in adresler(metin).values():
        assert client.get(adres)["Location"].startswith(reverse("panel:giris"))


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_yetkisiz_roller(client, kullanici_yap, tam_giris, metin, rol):
    tam_giris(kullanici_yap(rol))
    for adres in adresler(metin).values():
        assert client.get(adres).status_code == 403
        assert client.post(adres, veri()).status_code == 403
    assert AydinlatmaMetni.objects.count() == 1


@pytest.mark.parametrize("rol", [Rol.EDITOR, Rol.DANISMAN])
def test_editor_ve_danisman_gorur_degistiremez(client, kullanici_yap, tam_giris, metin, rol):
    tam_giris(kullanici_yap(rol))
    a = adresler(metin)
    assert client.get(a["liste"]).status_code == 200
    sayfa = client.get(a["detay"])
    assert sayfa.status_code == 200 and b'name="metin"' not in sayfa.content  # düzenleme formu yok
    assert client.post(a["detay"], veri(baslik="Değişti")).status_code == 403
    assert client.get(a["yeni"]).status_code == 403 and client.post(a["yeni"], veri()).status_code == 403
    assert client.post(a["sil"]).status_code == 403
    metin.refresh_from_db()
    assert metin.baslik == "Aydınlatma" and AydinlatmaMetni.objects.count() == 1


def test_suresi_dolmus_yk(client, kullanici_yap, tam_giris, metin):
    gecmis = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.YONETIM_KURULU, "Başkan", bitis=gecmis, baslangic=gecmis - timedelta(days=30)))
    assert client.post(adresler(metin)["yeni"], veri()).status_code == 403


def test_yk_yeni_surum_acar_ve_kayda_duser(client, tam_giris, yk, metin):
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form_aydinlatma_yeni")).content.decode()
    assert 'value="Aydınlatma"' in sayfa  # yürürlükteki sürümün kopyasıyla başlar
    yanit = client.post(reverse("panel:form_aydinlatma_yeni"), veri())
    yeni = AydinlatmaMetni.objects.get(surum=2)
    assert yanit["Location"] == reverse("panel:form_aydinlatma_metni", args=[yeni.pk])
    assert yeni.metin == "Yeni metin.\n\nİkinci paragraf." and AydinlatmaMetni.guncel() == yeni
    assert IslemKaydi.objects.filter(eylem=Eylem.AYDINLATMA_METNI, kullanici=yk, nesne_id=str(yeni.pk)).exists()


def test_yanit_almis_surum_degistirilemez(client, tam_giris, yk, metin):
    form = Form.objects.create(baslik="Kayıt", aydinlatma_metni=metin, saklama_gun=30)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form_aydinlatma_metni", args=[metin.pk])).content.decode()
    assert "değiştirilemez" in sayfa and "Sürümü sil" not in sayfa
    assert client.post(reverse("panel:form_aydinlatma_metni", args=[metin.pk]), veri()).status_code == 403
    assert client.post(reverse("panel:form_aydinlatma_sil", args=[metin.pk])).status_code == 403
    metin.refresh_from_db()
    assert metin.baslik == "Aydınlatma"


def test_saklama_kullanan_formdan_kisa_olamaz(client, tam_giris, yk, metin):
    Form.objects.create(baslik="Uzun saklanan", aydinlatma_metni=metin, saklama_gun=365)
    tam_giris(yk)
    yanit = client.post(reverse("panel:form_aydinlatma_metni", args=[metin.pk]), veri(saklama_gun=30))
    assert yanit.status_code == 200 and "Uzun saklanan" in yanit.content.decode()
    metin.refresh_from_db()
    assert metin.saklama_gun == 3650


@pytest.mark.parametrize("adres", ["http://ornek.org", "javascript:alert(1)"])
def test_kaynak_adresi_https_olmali(client, tam_giris, yk, metin, adres):
    tam_giris(yk)
    client.post(reverse("panel:form_aydinlatma_yeni"), veri(kaynak_adresi=adres))
    assert AydinlatmaMetni.objects.count() == 1


def test_kullanilmayan_surum_silinir_kullanilan_silinmez(client, tam_giris, yk, metin):
    bos = AydinlatmaMetni.objects.create(baslik="Boş", metin="x", surum=2, yururluk_tarihi=timezone.localdate(), saklama_gun=30)
    Form.objects.create(baslik="Kayıt", aydinlatma_metni=metin, saklama_gun=30)
    tam_giris(yk)
    assert client.post(reverse("panel:form_aydinlatma_sil", args=[metin.pk])).status_code == 403
    client.post(reverse("panel:form_aydinlatma_sil", args=[bos.pk]))
    assert list(AydinlatmaMetni.objects.values_list("surum", flat=True)) == [1]
