"""Blog ekranları (K-40): yetkisiz erişim, düzenleme formu, onay, silme istekleri, ana ekran."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.panel.ozet import ozet_gonder
from apps.accounts.models import GOREV_BASKAN, Rol
from apps.blog import servisler
from apps.blog.models import Durum, IstekDurumu, SilmeIstegi, Yazi
from apps.blog.tests.yardimci import KOD, veri, yayimla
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
    """Bir taslak, bir onay bekleyen, bir yayındaki yazı ve onun bekleyen silme isteği."""
    taslak = servisler.kaydet_yazi(editor, veri(baslik="Taslak"))
    bekleyen = akis.onaya_gonder(editor, servisler.kaydet_yazi(editor, veri(baslik="Bekleyen")))
    a = yayimla(editor, yk, baslik="A")
    silme = servisler.silme_istegi_gonder(editor, a, "Yanlış makale.")
    return {"taslak": taslak, "bekleyen": bekleyen, "a": a, "silme": silme}


def okuma_adresleri(d):
    return [
        reverse("panel:blog"),
        reverse("panel:blog_yazi", args=[d["taslak"].pk]),
        reverse("panel:blog_onizleme", args=[d["taslak"].pk]),
    ]


def degistirme_adresleri(d):
    t, b, a = d["taslak"].pk, d["bekleyen"].pk, d["a"].pk
    return [
        reverse("panel:blog_yeni"),
        reverse("panel:blog_yazi", args=[t]),
        reverse("panel:blog_onaya_gonder", args=[t]),
        reverse("panel:blog_onayla", args=[b]),
        reverse("panel:blog_duzeltme_iste", args=[b]),
        reverse("panel:blog_geri_cek", args=[b]),
        reverse("panel:blog_yayindan_kaldir", args=[a]),
        reverse("panel:blog_sil", args=[t]),
        reverse("panel:blog_silme_istegi", args=[a]),
        reverse("panel:blog_silme_onayla", args=[a, d["silme"].pk]),
        reverse("panel:blog_silme_reddet", args=[a, d["silme"].pk]),
    ]


def degismedi(d):
    assert Yazi.objects.count() == 3
    assert Yazi.objects.get(pk=d["taslak"].pk).baslik == "Taslak"
    assert Yazi.objects.get(pk=d["bekleyen"].pk).durum == Durum.ONAY_BEKLIYOR
    assert Yazi.objects.get(pk=d["a"].pk).durum == Durum.YAYINDA
    assert SilmeIstegi.objects.get().durum == IstekDurumu.BEKLIYOR


POST = {"not_": "x", "not": "x", "gerekce": "x", "islem": "kaydet", "baslik": "Değişti"}


# --- Yetkisiz erişim --------------------------------------------------------------


def test_giris_yapmamis_yonlendirilir(client, durum):
    for adres in okuma_adresleri(durum) + degistirme_adresleri(durum):
        assert client.post(adres, POST)["Location"].startswith(reverse("panel:giris")), adres
    for adres in okuma_adresleri(durum):
        assert client.get(adres)["Location"].startswith(reverse("panel:giris")), adres
    degismedi(durum)


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_yetkisiz_roller_hicbir_ekrani_acamaz(client, kullanici_yap, tam_giris, durum, rol):
    tam_giris(kullanici_yap(rol))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 403, adres
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, POST).status_code == 403, adres
    degismedi(durum)


def test_danisman_gorur_ama_degistiremez(client, kullanici_yap, tam_giris, durum):
    tam_giris(kullanici_yap(Rol.DANISMAN))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 200, adres
    assert b"data-blog-formu" not in client.get(reverse("panel:blog_yazi", args=[durum["taslak"].pk])).content
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, POST).status_code == 403, adres
    degismedi(durum)


def test_suresi_dolmus_rol_yetki_vermez(client, kullanici_yap, tam_giris, durum):
    gecmis = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, bitis=gecmis, baslangic=gecmis - timedelta(days=30)))
    for adres in okuma_adresleri(durum):
        assert client.get(adres).status_code == 403, adres
    for adres in degistirme_adresleri(durum):
        assert client.post(adres, POST).status_code == 403, adres
    degismedi(durum)


def test_editor_yk_islerini_yapamaz(client, tam_giris, editor, durum):
    tam_giris(editor)
    d = durum
    for adres in (
        reverse("panel:blog_onayla", args=[d["bekleyen"].pk]),
        reverse("panel:blog_duzeltme_iste", args=[d["bekleyen"].pk]),
        reverse("panel:blog_yayindan_kaldir", args=[d["a"].pk]),
        reverse("panel:blog_silme_onayla", args=[d["a"].pk, d["silme"].pk]),
        reverse("panel:blog_silme_reddet", args=[d["a"].pk, d["silme"].pk]),
        reverse("panel:blog_sil", args=[d["a"].pk]),
    ):
        assert client.post(adres, POST).status_code == 403, adres
    # Yayındaki yazıyı düzenleyemez, taslağı doğrudan yayımlayamaz.
    assert client.post(reverse("panel:blog_yazi", args=[d["a"].pk]), form_verisi()).status_code == 403
    assert client.post(reverse("panel:blog_yazi", args=[d["taslak"].pk]), form_verisi(islem="yayimla")).status_code == 403
    degismedi(durum)


def test_baskasinin_taslagini_editor_silemez_ve_geri_cekemez(client, tam_giris, editor2, durum):
    tam_giris(editor2)
    assert client.post(reverse("panel:blog_sil", args=[durum["taslak"].pk])).status_code == 403
    assert client.post(reverse("panel:blog_geri_cek", args=[durum["bekleyen"].pk])).status_code == 403
    degismedi(durum)


def test_yk_silme_istegine_karar_veremez(client, tam_giris, yk, durum):
    tam_giris(yk)
    a, istek = durum["a"], durum["silme"]
    assert client.post(reverse("panel:blog_silme_onayla", args=[a.pk, istek.pk])).status_code == 403
    assert client.post(reverse("panel:blog_silme_reddet", args=[a.pk, istek.pk])).status_code == 403
    degismedi(durum)


def test_baska_yazinin_silme_istegi_adresle_kullanilamaz(client, tam_giris, baskan, durum):
    tam_giris(baskan)
    yanit = client.post(reverse("panel:blog_silme_onayla", args=[durum["taslak"].pk, durum["silme"].pk]))
    assert yanit.status_code == 404
    degismedi(durum)


# --- Düzenleme ekranı ----------------------------------------------------------------


def form_verisi(**alanlar):
    v = {
        "baslik": "BERTurk ile duygu analizi",
        "ozet": "Türkçe BERT modelinin ince ayarı.",
        "yazar": "Mehmet Demir",
        "konular": "NLP, Türkçe, nlp",
        "makale_baslik": "BERT: Pre-training of Deep Bidirectional Transformers",
        "makale_yazarlar": "J. Devlin ve diğerleri",
        "makale_yer": "NAACL",
        "makale_yil": "2019",
        "makale_baglanti": "https://arxiv.org/abs/1810.04805",
        "govde": "<p>Kod:</p>" + KOD,
        "kapak_alt": "",
        "islem": "kaydet",
    }
    v.update(alanlar)
    return v


def test_editor_yazi_olusturur_ve_onaya_gonderir(client, tam_giris, editor, yk, mailoutbox):
    tam_giris(editor)
    sayfa = client.get(reverse("panel:blog_yeni")).content.decode()
    assert "data-kod" in sayfa and 'id="kod-dilleri"' in sayfa
    yanit = client.post(reverse("panel:blog_yeni"), form_verisi(islem="onaya_gonder"))
    y = Yazi.objects.get()
    assert yanit["Location"] == reverse("panel:blog_yazi", args=[y.pk])
    assert y.durum == Durum.ONAY_BEKLIYOR
    assert y.konular == ["NLP", "Türkçe"]
    assert y.makale_yil == 2019
    assert KOD in y.govde
    assert mailoutbox == []
    ozet_gonder()
    assert [m.to for m in mailoutbox] == [["yk@ornek.org"]]
    assert "Blog yazısı" in mailoutbox[0].body


def test_hatali_form_kaydedilmez(client, tam_giris, editor):
    tam_giris(editor)
    for alanlar, hata in [
        ({"makale_baglanti": "http://ornek.org"}, "https://"),
        ({"konular": "a,b,c,d,e,f"}, "En fazla 5"),
        ({"makale_yil": "1500"}, "1900"),
    ]:
        yanit = client.post(reverse("panel:blog_yeni"), form_verisi(**alanlar))
        assert yanit.status_code == 200
        assert hata in yanit.content.decode()
    assert not Yazi.objects.exists()


def test_yk_onaylar_ve_onizleme_kodu_gosterir(client, tam_giris, editor, yk):
    y = akis.onaya_gonder(editor, servisler.kaydet_yazi(editor, veri()))
    tam_giris(yk)
    sayfa = client.get(reverse("panel:blog_yazi", args=[y.pk])).content.decode()
    assert KOD in sayfa and "Attention Is All You Need" in sayfa and "Yazan:" in sayfa
    client.post(reverse("panel:blog_onayla", args=[y.pk]), {"surum": akis.surum(y)})
    assert Yazi.objects.get(pk=y.pk).durum == Durum.YAYINDA


def test_baskan_istegi_onaylayinca_silinir(client, tam_giris, baskan, durum, mailoutbox):
    tam_giris(baskan)
    a, istek = durum["a"], durum["silme"]
    yanit = client.post(reverse("panel:blog_silme_onayla", args=[a.pk, istek.pk]))
    assert yanit["Location"] == reverse("panel:blog")
    assert not Yazi.objects.filter(pk=a.pk).exists()
    assert mailoutbox[-1].to == ["editor@ornek.org"]


def test_menu_ve_ana_ekran(client, tam_giris, baskan, durum):
    tam_giris(baskan)
    sayfa = client.get(reverse("panel:ana")).content.decode()
    assert reverse("panel:blog") in sayfa
    assert "Blog yazısı" in sayfa and "Silme isteği · blog" in sayfa
