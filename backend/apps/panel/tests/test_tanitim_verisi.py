"""Yerel tanıtım verisi komutu: korumalar ve baştan sona kurulum (komut bozulmasın)."""

import pytest
from django.core.management import CommandError, call_command

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def test_canlida_calismaz(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("tanitim_verisi", "--sil-ve-kur")


def test_bayraksiz_hicbir_sey_silinmez(settings):
    settings.DEBUG = True
    with pytest.raises(CommandError):
        call_command("tanitim_verisi")


def test_kurulum_ve_tanitim_akisi(settings, client):
    from django.urls import reverse

    from apps.duyurular.models import Duyuru
    from apps.formlar.models import Form
    from apps.kaynaklar.models import Kaynak

    settings.DEBUG = True
    call_command("tanitim_verisi", "--sil-ve-kur")
    call_command("tanitim_verisi", "--sil-ve-kur")  # ikinci kez de çalışır (önce siler)
    assert Form.objects.filter(slug="uyelik-kaydi", durum="acik").exists()  # sitedeki "Üye kayıt formu"
    atolye = Form.objects.get(slug="dogal-dil-islemeye-giris-atolyesi-kaydi")
    assert atolye.kontenjan_doldu() and atolye.yanitlar.filter(durum="yedek").count() == 3
    assert Duyuru.objects.filter(durum="onay_bekliyor").exists() and Kaynak.objects.filter(durum="onay_bekliyor").exists()
    duyurular = client.get(reverse("api_duyurular")).json()
    kayitlar = {d["baslik"]: (d["etkinlik"] or {}).get("kayit") for d in duyurular}
    assert kayitlar["Doğal dil işlemeye giriş atölyesi"]["dugme"] == "Yedek listeye kaydol"
    assert kayitlar["Türkçe doğal dil işleme hackathonu"]["dugme"] == "Başvur"
    assert len(client.get(reverse("api_kaynaklar")).json()) == 6
