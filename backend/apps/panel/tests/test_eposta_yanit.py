"""Panelin e-postalarında Reply-To: gönderen adresinin (noreply) gelen kutusu yoktur."""

from apps.panel.eposta import gonder

def test_yanit_adresi_tanimliysa_reply_to_eklenir(settings, mailoutbox):
    settings.EPOSTA_YANIT_ADRESI = "iletisim@ornek.org"
    assert gonder("Konu", "Metin", ["ayse@ornek.org"])
    assert mailoutbox[0].reply_to == ["iletisim@ornek.org"]
    assert "Reply-To: iletisim@ornek.org" in mailoutbox[0].message().as_string()


def test_yanit_adresi_bossa_reply_to_eklenmez(settings, mailoutbox):
    settings.EPOSTA_YANIT_ADRESI = ""
    assert gonder("Konu", "Metin", ["ayse@ornek.org"])
    assert mailoutbox[0].reply_to == []
    assert "Reply-To" not in mailoutbox[0].message().as_string()



def test_yk_bildirimi_haric_adreslere_gitmez(settings, kullanici_yap):
    from apps.accounts.models import Rol
    from apps.panel.eposta import _yk_epostalari

    kullanici_yap(Rol.YONETIM_KURULU, email="ayse@ornek.org")
    kullanici_yap(Rol.YONETIM_KURULU, email="Mehmet@ornek.org")
    settings.YK_BILDIRIMI_HARIC = frozenset({"mehmet@ornek.org"})
    assert _yk_epostalari() == ["ayse@ornek.org"]
    settings.YK_BILDIRIMI_HARIC = frozenset()
    assert len(_yk_epostalari()) == 2
