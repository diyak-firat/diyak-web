"""Gece görevlerinin zamanlayıcısı (gece_zamanlayici)."""

from datetime import UTC, datetime

import pytest
from django.core.management import CommandError
from django.utils import timezone

from apps.accounts.management.commands import gece_zamanlayici as z


def yerel(*parcalar):
    return timezone.make_aware(datetime(*parcalar))


@pytest.mark.parametrize(
    ("simdi", "beklenen"),
    [
        (yerel(2026, 12, 8, 1, 0), yerel(2026, 12, 8, 3, 30)),  # aynı gece
        (yerel(2026, 12, 8, 3, 30), yerel(2026, 12, 9, 3, 30)),  # tam o an: ertesi gün
        (yerel(2026, 12, 31, 22, 0), yerel(2027, 1, 1, 3, 30)),  # yıl dönümü
    ],
)
def test_sonraki_calisma(simdi, beklenen):
    assert z.sonraki_calisma(simdi, 3, 30) == beklenen


def test_sonraki_calisma_utc_verilse_de_turkiye_saatiyle():
    simdi = datetime(2026, 12, 8, 0, 0, tzinfo=UTC)  # Türkiye'de 03:00
    assert z.sonraki_calisma(simdi, 3, 30) == yerel(2026, 12, 8, 3, 30)


@pytest.mark.parametrize("metin", ["3", "25:00", "03:75", "gece"])
def test_gecersiz_saat(metin):
    with pytest.raises(CommandError):
        z.saati_coz(metin)


def test_basarida_ve_hatada_izlemeye_bildirir(monkeypatch, settings):
    settings.GECE_IZLEME_ADRESI = "https://izleme.ornek.org/ping/abc"
    adresler = []

    class Yanit:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(z.urllib.request, "urlopen", lambda adres, timeout: adresler.append(adres) or Yanit())
    monkeypatch.setattr(z, "call_command", lambda ad: None)
    assert z.bir_kez_calistir() is True

    def bozuk(ad):
        raise RuntimeError("veritabanı yok")

    monkeypatch.setattr(z, "call_command", bozuk)
    assert z.bir_kez_calistir() is False
    assert adresler == ["https://izleme.ornek.org/ping/abc", "https://izleme.ornek.org/ping/abc/fail"]


def test_izleme_adresi_yoksa_ya_da_https_degilse_istek_atilmaz(monkeypatch, settings):
    monkeypatch.setattr(z.urllib.request, "urlopen", lambda *a, **k: pytest.fail("istek atılmamalı"))
    settings.GECE_IZLEME_ADRESI = ""
    z.izlemeye_bildir(True)
    settings.GECE_IZLEME_ADRESI = "file:///etc/passwd"
    z.izlemeye_bildir(True)


def test_izleme_servisine_ulasilamazsa_gorev_basarili_sayilir(monkeypatch, settings):
    settings.GECE_IZLEME_ADRESI = "https://izleme.ornek.org/ping/abc"

    def ulasilamaz(*a, **k):
        raise OSError("ağ yok")

    monkeypatch.setattr(z.urllib.request, "urlopen", ulasilamaz)
    monkeypatch.setattr(z, "call_command", lambda ad: None)
    assert z.bir_kez_calistir() is True


def test_aksam_ozeti_ve_gece_gorevleri_sirayla():
    gorevler = [("gece", (3, 30), "g"), ("özet", (18, 0), "o")]
    assert z.siradaki(yerel(2026, 12, 8, 12, 0), gorevler)[1:] == ("özet", "o")
    assert z.siradaki(yerel(2026, 12, 8, 18, 0), gorevler) == (yerel(2026, 12, 9, 3, 30), "gece", "g")


def test_ozet_hatasi_sureci_durdurmaz(monkeypatch):
    def patla(*_a, **_k):
        raise RuntimeError("x")

    monkeypatch.setattr(z, "call_command", patla)
    assert z.ozet_calistir() is False
