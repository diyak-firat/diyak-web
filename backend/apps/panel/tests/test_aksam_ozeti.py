"""Akşam özeti (apps/panel/ozet.py): onay bekleyenler, silme ve düzeltme istekleri kişi başına tek e-postada."""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.duyurular import servisler
from apps.duyurular.models import Duyuru, Etiket
from apps.onay import akis
from apps.panel.models import EpostaSayaci
from apps.panel.ozet import ozet_gonder

pytestmark = pytest.mark.django_db

VERI = {"baslik": "Okuma grubu", "etiket": Etiket.DUYURU, "ozet": "Kısa özet.", "govde": "<p>Metin</p>"}


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


def onaya(kisi, **ek):
    return akis.onaya_gonder(kisi, servisler.kaydet_duyuru(kisi, {**VERI, **ek}))


def alicilar(outbox):
    return sorted(m.to[0] for m in outbox)


def test_yeni_is_yoksa_eposta_gitmez(mailoutbox, editor, yk):
    servisler.kaydet_duyuru(editor, VERI)  # taslak
    assert ozet_gonder() == 0 and mailoutbox == []


def test_birden_cok_is_tek_epostada(mailoutbox, editor, yk):
    onaya(editor, baslik="Birinci")
    onaya(editor, baslik="İkinci")
    assert ozet_gonder() == 1
    [e] = mailoutbox
    assert e.to == ["yk@ornek.org"] and "2 iş" in e.subject
    assert "Birinci" in e.body and "İkinci" in e.body and "<p>Metin</p>" not in e.body


def test_geri_cekilen_is_ozete_girmez(mailoutbox, editor, yk):
    d = onaya(editor)
    akis.geri_cek(editor, d)
    assert ozet_gonder() == 0


def test_kendi_gonderdigi_is_kendisine_bildirilmez(mailoutbox, kullanici_yap, yk):
    diger = kullanici_yap(Rol.YONETIM_KURULU, "Başkan Yardımcısı", email="diger@ornek.org")
    onaya(diger)
    ozet_gonder()
    assert alicilar(mailoutbox) == ["yk@ornek.org"]


def test_onceki_gunlerden_kalanlar_yalnizca_sayi_olarak(mailoutbox, editor, yk):
    eski = onaya(editor, baslik="Eski iş")
    Duyuru.objects.filter(pk=eski.pk).update(guncelleme=timezone.now() - timedelta(days=2))
    assert ozet_gonder() == 0  # yalnızca eski iş varsa hatırlatma gitmez (ana ekranda görünür)
    onaya(editor, baslik="Yeni iş")
    ozet_gonder()
    [e] = mailoutbox
    assert "Yeni iş" in e.body and "Eski iş" not in e.body and "1 iş daha" in e.body


def test_yetkisi_olmayana_gitmez(mailoutbox, editor, yk, kullanici_yap):
    kullanici_yap(Rol.TEKNIK, email="teknik@ornek.org")
    kullanici_yap(Rol.EDITOR, email="editor2@ornek.org")
    pasif = kullanici_yap(Rol.YONETIM_KURULU, email="pasif@ornek.org")
    pasif.is_active = False
    pasif.save()
    dun = timezone.localdate() - timedelta(days=1)
    kullanici_yap(Rol.YONETIM_KURULU, email="suresi-dolmus@ornek.org", baslangic=dun - timedelta(days=100), bitis=dun)
    onaya(editor)
    ozet_gonder()
    assert alicilar(mailoutbox) == ["yk@ornek.org"]


def test_yk_bildirimi_haric_yalnizca_silme_isteklerini_alir(settings, mailoutbox, editor, yk, baskan):
    settings.YK_BILDIRIMI_HARIC = frozenset({"baskan@ornek.org"})
    onaya(editor)
    ozet_gonder()
    assert alicilar(mailoutbox) == ["yk@ornek.org"]
    yayinda = akis.onayla(yk, onaya(editor, baslik="Yayındaki"))
    servisler.silme_istegi_gonder(editor, yayinda, "Ertelendi.")
    mailoutbox.clear()
    ozet_gonder()
    assert "baskan@ornek.org" in alicilar(mailoutbox)
    e = next(m for m in mailoutbox if m.to == ["baskan@ornek.org"])
    assert "Silme isteği · duyuru" in e.body and "Okuma grubu" not in e.body and "Ertelendi" not in e.body


def test_duzeltme_hazirlayana_bildirilir_yeniden_gonderilince_bildirilmez(mailoutbox, editor, yk):
    d = akis.duzeltme_iste(yk, onaya(editor), "Tarih eksik.")
    ozet_gonder()
    [e] = mailoutbox
    assert e.to == ["editor@ornek.org"] and "düzeltme istenenler" in e.body and "Tarih eksik" not in e.body
    mailoutbox.clear()
    akis.onaya_gonder(editor, d)
    ozet_gonder()
    assert alicilar(mailoutbox) == ["yk@ornek.org"]


def test_kota_dolarken_ozet_gitmez_kayda_duser(settings, mailoutbox, editor, yk):
    settings.EPOSTA_GUNLUK_SINIR = 100
    EpostaSayaci.objects.create(tarih=timezone.localdate(), adet=70)
    onaya(editor)
    assert ozet_gonder() == 0 and mailoutbox == []
    assert IslemKaydi.objects.get(eylem=Eylem.EPOSTA_ATLANDI).ayrinti["oncelik"] == 3


def test_komut(mailoutbox, editor, yk):
    onaya(editor)
    cikti = StringIO()
    call_command("aksam_ozeti", stdout=cikti)
    assert "akşam özeti: 1 e-posta" in cikti.getvalue()
