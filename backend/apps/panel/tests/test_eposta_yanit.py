"""Panelin e-postalarında Reply-To: gönderen adresinin (noreply) gelen kutusu yoktur."""

import pytest

from apps.panel.eposta import gonder
from apps.panel.kota import Oncelik

pytestmark = pytest.mark.django_db


def test_yanit_adresi_tanimliysa_reply_to_eklenir(settings, mailoutbox):
    settings.EPOSTA_YANIT_ADRESI = "iletisim@ornek.org"
    assert gonder("Konu", "Metin", ["ayse@ornek.org"], Oncelik.KRITIK)
    assert mailoutbox[0].reply_to == ["iletisim@ornek.org"]
    assert "Reply-To: iletisim@ornek.org" in mailoutbox[0].message().as_string()


def test_yanit_adresi_bossa_reply_to_eklenmez(settings, mailoutbox):
    settings.EPOSTA_YANIT_ADRESI = ""
    assert gonder("Konu", "Metin", ["ayse@ornek.org"], Oncelik.KRITIK)
    assert mailoutbox[0].reply_to == []
    assert "Reply-To" not in mailoutbox[0].message().as_string()
