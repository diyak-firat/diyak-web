"""Deploy hook (K-39): hangi işlemler derleme ister, birleştirme, adres yoksa hiçbir şey yapılmaz."""

import pytest
from django.core.cache import cache

from apps import site_derleme
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

pytestmark = pytest.mark.django_db


@pytest.fixture
def gonderilenler(monkeypatch, settings):
    settings.SITE_DERLEME_ADRESI = "https://derleme.ornek.org/hook"
    settings.SITE_DERLEME_PENCERESI = 60
    cache.delete_many([site_derleme.KILIT, site_derleme.BEKLEYEN])
    liste, zamanlayicilar = [], []
    monkeypatch.setattr(site_derleme, "_arka_planda", lambda is_: is_())
    monkeypatch.setattr(site_derleme, "_gonder", lambda: liste.append("gonderildi"))

    class SahteZamanlayici:
        def __init__(self, sure, is_):
            self.is_ = is_
            zamanlayicilar.append(self)

        def start(self):
            pass

    monkeypatch.setattr(site_derleme.threading, "Timer", SahteZamanlayici)
    yield liste, zamanlayicilar
    cache.delete_many([site_derleme.KILIT, site_derleme.BEKLEYEN])


def test_yayina_etki_eden_islem_derleme_ister(gonderilenler, django_capture_on_commit_callbacks):
    liste, _ = gonderilenler
    with django_capture_on_commit_callbacks(execute=True):
        kaydet(Eylem.ONAYLAMA)
    assert liste == ["gonderildi"]


@pytest.mark.parametrize("eylem", [Eylem.GIRIS, Eylem.ONAYA_GONDERME, Eylem.YANIT_GORUNTULEME, Eylem.SORUN_BILDIRIMI])
def test_siteyi_degistirmeyen_islem_istemez(gonderilenler, django_capture_on_commit_callbacks, eylem):
    liste, _ = gonderilenler
    with django_capture_on_commit_callbacks(execute=True):
        kaydet(eylem)
    assert liste == []


def test_pencere_icindekiler_birlesir_ve_sonda_bir_kez_daha_istenir(gonderilenler, django_capture_on_commit_callbacks):
    liste, zamanlayicilar = gonderilenler
    with django_capture_on_commit_callbacks(execute=True):
        for _ in range(5):
            kaydet(Eylem.YAYIMLAMA)
    assert liste == ["gonderildi"] and len(zamanlayicilar) == 1  # ilk hemen, gerisi tek bekleyen
    zamanlayicilar[0].is_()
    assert liste == ["gonderildi", "gonderildi"]


def test_adres_yoksa_hicbir_sey_yapilmaz(settings, monkeypatch, django_capture_on_commit_callbacks):
    settings.SITE_DERLEME_ADRESI = ""
    cagrildi = []
    monkeypatch.setattr(site_derleme, "_planla", lambda: cagrildi.append(1))
    with django_capture_on_commit_callbacks(execute=True):
        kaydet(Eylem.ONAYLAMA)
    assert cagrildi == []


def test_islem_geri_alinirsa_derleme_istenmez(gonderilenler):
    from django.db import transaction

    liste, _ = gonderilenler
    with pytest.raises(RuntimeError), transaction.atomic():
        kaydet(Eylem.ONAYLAMA)
        raise RuntimeError
    assert liste == []


def test_gecersiz_sema_gonderilmez(settings, monkeypatch):
    settings.SITE_DERLEME_ADRESI = "file:///etc/passwd"
    acildi = []
    monkeypatch.setattr(site_derleme.urllib.request, "urlopen", lambda *a, **k: acildi.append(1))
    site_derleme._gonder()
    assert acildi == []
