"""Yardım (A6): erişim, role göre anlatımlar, tüm sayfaların ve görsellerin varlığı, sahte veri komutunun kilidi."""

import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import GOREV_BASKAN, Rol
from apps.panel.yardim import ANLATIMLAR

pytestmark = pytest.mark.django_db
STATIK = Path(__file__).resolve().parent.parent / "static/panel/yardim"


def test_giris_yapmamis_yonlendirilir(client):
    for adres in (reverse("panel:yardim"), reverse("panel:yardim_anlatim", args=["form-olusturma"])):
        assert client.get(adres)["Location"].startswith(reverse("panel:giris"))


def test_rolsuz_ve_suresi_dolmus_rol_goremez(client, kullanici_yap, tam_giris):
    gecmis = timezone.localdate() - timedelta(days=1)
    for kisi in (kullanici_yap(None), kullanici_yap(Rol.EDITOR, bitis=gecmis, baslangic=gecmis - timedelta(days=30))):
        tam_giris(kisi)
        assert client.get(reverse("panel:yardim")).status_code == 403


@pytest.mark.parametrize(
    "rol,gorev,beklenen,olmamali",
    [
        (Rol.EDITOR, "", {"form-olusturma", "yanitlar", "kaynaklar"}, {"onaylama", "davet-ve-roller"}),
        (Rol.YONETIM_KURULU, "Sayman", {"onaylama", "form-olusturma"}, {"davet-ve-roller"}),
        (Rol.YONETIM_KURULU, GOREV_BASKAN, {"onaylama", "davet-ve-roller"}, set()),
        (Rol.DANISMAN, "", {"yanitlar"}, {"form-olusturma", "onaylama", "davet-ve-roller"}),
        (Rol.TEKNIK, "", {"davet-ve-roller"}, {"form-olusturma", "yanitlar"}),
    ],
)
def test_role_gore_anlatimlar(client, kullanici_yap, tam_giris, rol, gorev, beklenen, olmamali):
    tam_giris(kullanici_yap(rol, gorev))
    gorunen = {a.adres for a in client.get(reverse("panel:yardim")).context["anlatimlar"]}
    assert beklenen <= gorunen and not (olmamali & gorunen)


def test_butun_anlatimlar_acilir_ve_gorselleri_var(client, kullanici_yap, tam_giris):
    tam_giris(kullanici_yap(Rol.EDITOR))
    denetlenen = 0
    for a in ANLATIMLAR:
        sayfa = client.get(reverse("panel:yardim_anlatim", args=[a.adres]))
        assert sayfa.status_code == 200, a.adres
        icerik = sayfa.content.decode()
        for dosya in re.findall(r'src="/static/panel/yardim/([a-z0-9-]+\.png)', icerik):
            assert (STATIK / dosya).is_file(), dosya
            denetlenen += 1
        for alt in re.findall(r'<img src="/static/panel/yardim/[^"]+" alt="([^"]*)"', icerik):
            assert alt.strip(), a.adres  # her görselin açıklaması var
    assert denetlenen >= 15


def test_rol_disi_anlatim_bilgi_notuyla_acilir(client, kullanici_yap, tam_giris):
    tam_giris(kullanici_yap(Rol.EDITOR))
    assert "rolünüzün dışında" in client.get(reverse("panel:yardim_anlatim", args=["onaylama"])).content.decode()


def test_bilinmeyen_anlatim_404(client, kullanici_yap, tam_giris):
    tam_giris(kullanici_yap(Rol.EDITOR))
    assert client.get(reverse("panel:yardim_anlatim", args=["yok-boyle-bir-sey"])).status_code == 404


def test_ekranlarda_baglamsal_baglanti_ve_menude_yardim(client, kullanici_yap, tam_giris):
    tam_giris(kullanici_yap(Rol.EDITOR))
    sayfa = client.get(reverse("panel:kaynaklar")).content.decode()
    assert reverse("panel:yardim_anlatim", args=["kaynaklar"]) in sayfa and reverse("panel:yardim") in sayfa


def test_sahte_veri_komutu_baska_veritabaninda_calismaz(settings):
    settings.DEBUG = True  # test veritabanının adı _yardim ile bitmez
    with pytest.raises(CommandError):
        call_command("yardim_ornek_verisi")
