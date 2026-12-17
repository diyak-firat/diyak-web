"""Kaynaklar ekranları (K-36): yetkisiz erişim, düzenleme formu, onay, sıra ve silme istekleri."""

from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.panel.ozet import ozet_gonder
from apps.accounts.models import GOREV_BASKAN, Rol
from apps.kaynaklar import servisler
from apps.kaynaklar.models import Durum, IstekDurumu, Kaynak, SiraIstegi, Tur
from apps.kaynaklar.tests.yardimci import PDF, pdf_dosyasi, veri, yayimla
from apps.onay import akis

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def editor2(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor2@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def baskan(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, email="baskan@ornek.org")


@pytest.fixture
def durum(editor, yk):
    """Bir taslak, bir onay bekleyen, iki yayındaki kaynak; bekleyen sıra ve silme istekleri."""
    taslak = servisler.kaydet_kaynak(editor, veri(baslik="Taslak"), pdf=pdf_dosyasi())
    bekleyen = akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri(baslik="Bekleyen")))
    a, b = yayimla(editor, yk, baslik="A"), yayimla(editor, yk, baslik="B")
    sira = servisler.sira_istegi_gonder(editor, Tur.YAYIN, [b.pk, a.pk])
    silme = servisler.silme_istegi_gonder(editor, a, "Yanlış eklendi.")
    return {"taslak": taslak, "bekleyen": bekleyen, "a": a, "b": b, "sira": sira, "silme": silme}


def okuma_adresleri(d):
    return [
        reverse("panel:kaynaklar"),
        reverse("panel:kaynak", args=[d["taslak"].pk]),
        reverse("panel:kaynak_pdf", args=[d["taslak"].pk]),
        reverse("panel:kaynak_sira_istegi", args=[d["sira"].pk]),
    ]


def degistirme_adresleri(d):
    t, b, a = d["taslak"].pk, d["bekleyen"].pk, d["a"].pk
    return [
        reverse("panel:kaynak_yeni"),
        reverse("panel:kaynak", args=[t]),
        reverse("panel:kaynak_onaya_gonder", args=[t]),
        reverse("panel:kaynak_onayla", args=[b]),
        reverse("panel:kaynak_duzeltme_iste", args=[b]),
        reverse("panel:kaynak_geri_cek", args=[b]),
        reverse("panel:kaynak_yayindan_kaldir", args=[a]),
        reverse("panel:kaynak_sil", args=[t]),
        reverse("panel:kaynak_silme_istegi", args=[a]),
        reverse("panel:kaynak_silme_onayla", args=[a, d["silme"].pk]),
        reverse("panel:kaynak_silme_reddet", args=[a, d["silme"].pk]),
        reverse("panel:kaynak_sira", args=[Tur.YAYIN]),
        reverse("panel:kaynak_sira_onayla", args=[d["sira"].pk]),
        reverse("panel:kaynak_sira_reddet", args=[d["sira"].pk]),
    ]


def degismedi(d):
    assert Kaynak.objects.count() == 4
    assert Kaynak.objects.get(pk=d["bekleyen"].pk).durum == Durum.ONAY_BEKLIYOR
    assert Kaynak.objects.get(pk=d["a"].pk).durum == Durum.YAYINDA
    assert SiraIstegi.objects.get().durum == IstekDurumu.BEKLIYOR


# --- Yetkisiz erişim --------------------------------------------------------------


def test_giris_yapmamis_yonlendirilir(client, durum):
    for adres in okuma_adresleri(durum) + degistirme_adresleri(durum):
        assert client.post(adres, {"not_": "x", "not": "x", "gerekce": "x"})["Location"].startswith(reverse("panel:giris")), adres
    assert client.get(reverse("panel:kaynaklar"))["Location"].startswith(reverse("panel:giris"))
    degismedi(durum)


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_yetkisiz_roller_hicbir_ekrani_acamaz(client, kullanici_yap, tam_giris, durum, rol):
    tam_giris(kullanici_yap(rol))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 403, adres
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, {"not_": "x", "not": "x", "gerekce": "x", "islem": "kaydet"}).status_code == 403, adres
    degismedi(durum)


def test_danisman_gorur_ama_degistiremez(client, kullanici_yap, tam_giris, durum):
    tam_giris(kullanici_yap(Rol.DANISMAN))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 200, adres
    yanit = client.get(reverse("panel:kaynak", args=[durum["taslak"].pk]))
    assert b"data-kaynak-formu" not in yanit.content  # düzenleme formu değil, görüntüleme
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, {"not_": "x", "not": "x", "gerekce": "x", "islem": "kaydet"}).status_code == 403, adres
    degismedi(durum)


def test_suresi_dolmus_rol_yetki_vermez(client, kullanici_yap, tam_giris, durum):
    gecmis = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, bitis=gecmis, baslangic=gecmis - timedelta(days=30)))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 403, adres
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, {"not_": "x", "not": "x", "gerekce": "x", "islem": "kaydet"}).status_code == 403, adres
    degismedi(durum)


def test_editor_yk_islerini_yapamaz(client, tam_giris, editor, durum):
    tam_giris(editor)
    d = durum
    for adres in (
        reverse("panel:kaynak_onayla", args=[d["bekleyen"].pk]),
        reverse("panel:kaynak_duzeltme_iste", args=[d["bekleyen"].pk]),
        reverse("panel:kaynak_yayindan_kaldir", args=[d["a"].pk]),
        reverse("panel:kaynak_sira_onayla", args=[d["sira"].pk]),
        reverse("panel:kaynak_sira_reddet", args=[d["sira"].pk]),
        reverse("panel:kaynak_silme_onayla", args=[d["a"].pk, d["silme"].pk]),
        reverse("panel:kaynak_silme_reddet", args=[d["a"].pk, d["silme"].pk]),
        reverse("panel:kaynak_sil", args=[d["a"].pk]),
    ):
        assert client.post(adres, {"not_": "x", "not": "x"}).status_code == 403, adres
    # Yayındaki kaynağı düzenleyemez, taslağı doğrudan yayımlayamaz, sırayı doğrudan kaydedemez.
    assert client.post(reverse("panel:kaynak", args=[d["a"].pk]), {**form_verisi(), "islem": "kaydet"}).status_code == 403
    assert client.post(reverse("panel:kaynak", args=[d["taslak"].pk]), {**form_verisi(), "islem": "yayimla"}).status_code == 403
    assert client.post(reverse("panel:kaynak_sira", args=[Tur.YAYIN]), {"islem": "kaydet", f"sira_{d['a'].pk}": 2, f"sira_{d['b'].pk}": 1}).status_code == 403
    degismedi(durum)


def test_baskasinin_taslagini_editor_silemez_ve_geri_cekemez(client, tam_giris, editor2, durum):
    tam_giris(editor2)
    assert client.post(reverse("panel:kaynak_sil", args=[durum["taslak"].pk])).status_code == 403
    assert client.post(reverse("panel:kaynak_geri_cek", args=[durum["bekleyen"].pk])).status_code == 403
    degismedi(durum)


def test_yk_silme_istegine_karar_veremez(client, tam_giris, yk, durum):
    tam_giris(yk)
    a, istek = durum["a"], durum["silme"]
    assert client.post(reverse("panel:kaynak_silme_onayla", args=[a.pk, istek.pk])).status_code == 403
    assert client.post(reverse("panel:kaynak_silme_reddet", args=[a.pk, istek.pk])).status_code == 403
    assert Kaynak.objects.filter(pk=a.pk).exists()


def test_baska_kaynagin_silme_istegi_adresle_kullanilamaz(client, tam_giris, baskan, durum):
    tam_giris(baskan)
    yanit = client.post(reverse("panel:kaynak_silme_onayla", args=[durum["b"].pk, durum["silme"].pk]))
    assert yanit.status_code == 404
    assert Kaynak.objects.count() == 4


# --- Düzenleme ekranı ----------------------------------------------------------------


def form_verisi(**alanlar):
    v = {
        "tur": Tur.VERI_KUMESI,
        "baslik": "TrHaber-NER",
        "bilgi": "Etiketli derlem · 4 MB · CC BY 4.0",
        "bibtex": "",
        "pdf_adi": "PDF",
        "bag_ad_0": "GitHub",
        "bag_url_0": "https://github.com/ornek/trhaber",
        "bag_ad_1": "",
        "bag_url_1": "",
        "islem": "kaydet",
    }
    v.update(alanlar)
    return v


def test_editor_kaynak_olusturur_ve_onaya_gonderir(client, tam_giris, editor, yk):
    tam_giris(editor)
    assert client.get(reverse("panel:kaynak_yeni")).status_code == 200
    yanit = client.post(reverse("panel:kaynak_yeni"), {**form_verisi(islem="onaya_gonder"), "pdf": pdf_dosyasi()})
    k = Kaynak.objects.get()
    assert yanit["Location"] == reverse("panel:kaynak", args=[k.pk])
    assert k.durum == Durum.ONAY_BEKLIYOR and k.tur == Tur.VERI_KUMESI and k.pdf
    assert k.baglantilar == [{"ad": "GitHub", "url": "https://github.com/ornek/trhaber"}]
    assert mail.outbox == []
    ozet_gonder()
    assert [m.to for m in mail.outbox] == [[yk.email]]
    assert "TrHaber-NER" in mail.outbox[0].body and "Etiketli derlem" not in mail.outbox[0].body


@pytest.mark.parametrize(
    "alanlar",
    [
        {"bag_url_0": "javascript:alert(1)"},
        {"bag_url_0": "http://github.com/ornek"},
        {"bag_ad_0": ""},
        {"bibtex": "@misc{a, title={x}"},
        {"bilgi": ""},
    ],
)
def test_gecersiz_form_kaydedilmez(client, tam_giris, editor, alanlar):
    tam_giris(editor)
    yanit = client.post(reverse("panel:kaynak_yeni"), form_verisi(**alanlar))
    assert yanit.status_code == 200 and b"form-hata" in yanit.content
    assert not Kaynak.objects.exists()


def test_pdf_olmayan_dosya_reddedilir(client, tam_giris, editor):
    tam_giris(editor)
    yanit = client.post(reverse("panel:kaynak_yeni"), {**form_verisi(), "pdf": pdf_dosyasi(b"<html></html>", "x.pdf")})
    assert yanit.status_code == 200 and "Dosya PDF değil.".encode() in yanit.content
    assert not Kaynak.objects.exists()


def test_duzenleme_ekrani_ve_kacis(client, tam_giris, editor):
    tam_giris(editor)
    k = servisler.kaydet_kaynak(editor, veri(baslik="<script>alert(1)</script>", bibtex="@misc{a, note={<b>x</b>}}"))
    yanit = client.get(reverse("panel:kaynak", args=[k.pk]))
    assert yanit.status_code == 200
    assert b"<script>alert(1)</script>" not in yanit.content and b"&lt;script&gt;" in yanit.content
    assert b"<b>x</b>" not in yanit.content
    # Kayıtlı bağlantılar forma geri gelir.
    assert b'value="https://github.com/ornek/proje"' in yanit.content


def test_yk_onaylar_ve_okunmamis_hal_onaylanmaz(client, tam_giris, editor, yk):
    k = akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri()))
    tam_giris(yk)
    yanit = client.get(reverse("panel:kaynak", args=[k.pk]))
    assert b"Onayla ve yay" in yanit.content and b"https://github.com/ornek/proje" in yanit.content
    client.post(reverse("panel:kaynak_onayla", args=[k.pk]), {"surum": "eski"})
    assert Kaynak.objects.get().durum == Durum.ONAY_BEKLIYOR
    client.post(reverse("panel:kaynak_onayla", args=[k.pk]), {"surum": akis.surum(k)})
    assert Kaynak.objects.get().durum == Durum.YAYINDA


def test_panel_pdf_indirme_olarak_verilir(client, tam_giris, editor):
    k = servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi())
    tam_giris(editor)
    yanit = client.get(reverse("panel:kaynak_pdf", args=[k.pk]))
    assert yanit.status_code == 200 and yanit["Content-Disposition"].startswith("attachment")
    assert b"".join(yanit.streaming_content) == PDF


# --- Sıra ve silme ekranları --------------------------------------------------------------


@pytest.fixture
def iki_yayin(editor, yk):
    return yayimla(editor, yk, baslik="A"), yayimla(editor, yk, baslik="B")


def test_editor_sira_istegi_gonderir_yk_onaylar(client, tam_giris, editor, yk, iki_yayin):
    a, b = iki_yayin
    tam_giris(editor)
    assert client.get(reverse("panel:kaynak_sira", args=[Tur.YAYIN])).status_code == 200
    yanit = client.post(reverse("panel:kaynak_sira", args=[Tur.YAYIN]), {"islem": "istek", f"sira_{a.pk}": 2, f"sira_{b.pk}": 1})
    istek = SiraIstegi.objects.get()
    assert yanit["Location"] == reverse("panel:kaynak_sira_istegi", args=[istek.pk])
    ozet_gonder()
    assert istek.yeni == [b.pk, a.pk] and mail.outbox[-1].to == [yk.email] and "Sıralama isteği" in mail.outbox[-1].body
    tam_giris(yk)
    sayfa = client.get(reverse("panel:kaynak_sira_istegi", args=[istek.pk]))
    assert "Sırayı onayla" in sayfa.content.decode()
    client.post(reverse("panel:kaynak_sira_onayla", args=[istek.pk]))
    assert list(servisler.yayindakiler(Tur.YAYIN).values_list("pk", flat=True)) == [b.pk, a.pk]


def test_sira_reddi_isteyene_bildirilir(client, tam_giris, editor, yk, iki_yayin):
    a, b = iki_yayin
    istek = servisler.sira_istegi_gonder(editor, Tur.YAYIN, [b.pk, a.pk])
    tam_giris(yk)
    client.post(reverse("panel:kaynak_sira_reddet", args=[istek.pk]), {"not_": "Eski sıra kalsın."})
    istek.refresh_from_db()
    assert istek.durum == IstekDurumu.REDDEDILDI
    assert mail.outbox[-1].to == [editor.email] and "Eski sıra kalsın" not in mail.outbox[-1].body


def test_yk_sirayi_dogrudan_kaydeder(client, tam_giris, yk, iki_yayin):
    a, b = iki_yayin
    tam_giris(yk)
    client.post(reverse("panel:kaynak_sira", args=[Tur.YAYIN]), {"islem": "kaydet", f"sira_{a.pk}": 2, f"sira_{b.pk}": 1})
    assert list(servisler.yayindakiler(Tur.YAYIN).values_list("pk", flat=True)) == [b.pk, a.pk]


def test_gecersiz_sira_numarasi(client, tam_giris, yk, iki_yayin):
    a, b = iki_yayin
    tam_giris(yk)
    client.post(reverse("panel:kaynak_sira", args=[Tur.YAYIN]), {"islem": "kaydet", f"sira_{a.pk}": "x", f"sira_{b.pk}": 1})
    assert list(servisler.yayindakiler(Tur.YAYIN).values_list("pk", flat=True)) == [a.pk, b.pk]
    assert client.get(reverse("panel:kaynak_sira", args=["bilinmeyen"])).status_code == 404


def test_silme_istegi_ve_baskan_karari(client, tam_giris, editor, baskan, iki_yayin):
    a, _ = iki_yayin
    tam_giris(editor)
    client.post(reverse("panel:kaynak_silme_istegi", args=[a.pk]), {"gerekce": "Yanlış eklendi."})
    istek = a.silme_istekleri.get()
    ozet_gonder()
    assert mail.outbox[-1].to == [baskan.email] and "Yanlış eklendi" not in mail.outbox[-1].body
    assert "Silme isteği · kaynak" in mail.outbox[-1].body
    tam_giris(baskan)
    assert "Silme isteği" in client.get(reverse("panel:ana")).content.decode()
    client.post(reverse("panel:kaynak_silme_onayla", args=[a.pk, istek.pk]))
    assert not Kaynak.objects.filter(pk=a.pk).exists()
    assert mail.outbox[-1].to == [editor.email] and "onaylandı" in mail.outbox[-1].subject


def test_menude_ve_ana_ekranda(client, tam_giris, editor, yk):
    akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri(baslik="Bekleyen kaynak")))
    tam_giris(yk)
    sayfa = client.get(reverse("panel:ana")).content.decode()
    assert reverse("panel:kaynaklar") in sayfa and "Bekleyen kaynak" in sayfa
    tam_giris(editor)
    assert "Bekleyen kaynak" in client.get(reverse("panel:ana")).content.decode()  # taslaklarım


@pytest.mark.parametrize("numaralar", [(2, 2), (1, 1), (0, 1), (1, 3)])
def test_yinelenen_veya_aralik_disi_numara_reddedilir(client, tam_giris, yk, iki_yayin, numaralar):
    """İki satıra aynı numara yazılırsa sessizce eski sıra kalmaz; hata gösterilir (2026-11-29 hatası)."""
    a, b = iki_yayin
    tam_giris(yk)
    yanit = client.post(
        reverse("panel:kaynak_sira", args=[Tur.YAYIN]),
        {"islem": "kaydet", f"sira_{a.pk}": numaralar[0], f"sira_{b.pk}": numaralar[1]},
        follow=True,
    )
    assert "her numara bir kez kullanılmalı" in yanit.content.decode()
    assert list(servisler.yayindakiler(Tur.YAYIN).values_list("pk", flat=True)) == [a.pk, b.pk]


def test_sira_ekrani_surukleme_betigini_ve_jssiz_kutulari_icerir(client, tam_giris, editor, iki_yayin):
    tam_giris(editor)
    sayfa = client.get(reverse("panel:kaynak_sira", args=[Tur.YAYIN])).content.decode()
    assert "panel/sira.js" in sayfa and "data-sira-tutamak" in sayfa
    assert sayfa.count('type="number"') == 2  # JavaScript kapalıyken elle numara


def test_aciklama_formdan_kaydedilir_ve_kacislanir(client, tam_giris, editor):
    tam_giris(editor)
    client.post(reverse("panel:kaynak_yeni"), form_verisi(aciklama="Özet <b>kalın</b>.\r\n\r\nİkinci paragraf."))
    k = Kaynak.objects.get()
    assert k.aciklama == "Özet <b>kalın</b>.\n\nİkinci paragraf."
    sayfa = client.get(reverse("panel:kaynak", args=[k.pk])).content.decode()
    assert "<b>kalın</b>" not in sayfa and "&lt;b&gt;kalın&lt;/b&gt;" in sayfa


def test_ana_ekranda_bekleyenler_tek_tabloda(client, tam_giris, editor, yk, baskan, iki_yayin):
    """Duyuru, kaynak, sıralama ve silme istekleri aynı "Onay bekleyenler" tablosunda, türüyle."""
    from apps.duyurular import servisler as duyuru_servisleri
    from apps.duyurular.models import Etiket

    a, b = iki_yayin
    duyuru = duyuru_servisleri.kaydet_duyuru(editor, {"baslik": "Bekleyen duyuru", "etiket": Etiket.DUYURU, "ozet": "x", "govde": "<p>x</p>"})
    akis.onaya_gonder(editor, duyuru)
    akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri(baslik="Bekleyen kaynak")))
    servisler.sira_istegi_gonder(editor, Tur.YAYIN, [b.pk, a.pk])
    servisler.silme_istegi_gonder(editor, a, "Gerek yok.")
    tam_giris(baskan)
    satirlar = client.get(reverse("panel:ana")).context["onay_satirlari"]
    assert [r["tur"] for r in satirlar] == ["Duyuru", "Kaynak", "Sıralama isteği", "Silme isteği · kaynak"]
    tam_giris(yk)  # Başkan olmayan YK silme isteğini görmez
    assert "Silme isteği · kaynak" not in [r["tur"] for r in client.get(reverse("panel:ana")).context["onay_satirlari"]]
    tam_giris(editor)
    yanit = client.get(reverse("panel:ana"))
    assert yanit.context["onay_satirlari"] is None
    assert [r["tur"] for r in yanit.context["taslak_satirlari"]] == ["Kaynak", "Duyuru"]
