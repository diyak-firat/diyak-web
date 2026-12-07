"""Blog yazısı modeli, servisleri ve API'si (K-40)."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from apps.blog import servisler
from apps.blog.models import Durum, IstekDurumu, Yazi, konulari_duzenle
from apps.denetim.models import Eylem, IslemKaydi
from apps.onay import akis

from .yardimci import KOD, veri, yayimla

pytestmark = pytest.mark.django_db


# --- Temizleme ----------------------------------------------------------------


def test_kod_blogu_ve_dili_korunur(editor):
    y = servisler.kaydet_yazi(editor, veri())
    assert KOD in y.govde


def test_satir_ici_kod_korunur_izinsiz_sinif_atilir(editor):
    govde = '<p>a <code class="x">f()</code></p><pre><code class="language-cobol">y</code></pre><pre onclick="z"><code>k</code></pre>'
    y = servisler.kaydet_yazi(editor, veri(govde=govde))
    assert y.govde == "<p>a <code>f()</code></p><pre><code>y</code></pre><pre><code>k</code></pre>"


def test_kod_icindeki_html_kacisli_kalir(editor):
    y = servisler.kaydet_yazi(editor, veri(govde='<pre><code class="language-python">&lt;script&gt;alert(1)&lt;/script&gt;</code></pre><script>x</script>'))
    assert "<script" not in y.govde
    assert "&lt;script&gt;" in y.govde


def test_duyuruda_kod_blogu_yok(editor):
    from apps.duyurular.temizle import html_temizle

    assert html_temizle(KOD) == "def f(x):\n    return x &lt; 2"


# --- Alanlar -------------------------------------------------------------------


def test_konular_sadelesir_ve_tekrar_atilir():
    assert konulari_duzenle(" NLP ,nlp,  Derin   öğrenme,,") == ["NLP", "Derin öğrenme"]


@pytest.mark.parametrize("konular", ["a,b,c,d,e,f", "x" * 31, "<b>"])
def test_gecersiz_konular_reddedilir(konular):
    with pytest.raises(ValidationError):
        konulari_duzenle(konular)


def test_makale_baglantisi_https_olmali(editor):
    with pytest.raises(ValidationError):
        servisler.kaydet_yazi(editor, veri(makale_baglanti="http://arxiv.org/abs/1"))
    with pytest.raises(ValidationError):
        servisler.kaydet_yazi(editor, veri(makale_baglanti="javascript:alert(1)"))


def test_eksikler(editor):
    y = servisler.kaydet_yazi(editor, veri(ozet="", govde="", makale_baslik=""))
    assert y.eksikler() == ["Özet boş.", "Metin boş.", "Makale künyesinde makalenin adı boş."]
    with pytest.raises(ValidationError):
        akis.onaya_gonder(editor, y)


def test_kunyesiz_yazi_onaya_gider(editor):
    bos = {"makale_baslik": "", "makale_yazarlar": "", "makale_yer": "", "makale_yil": None, "makale_baglanti": ""}
    y = servisler.kaydet_yazi(editor, veri(**bos))
    assert y.makale is None
    assert akis.onaya_gonder(editor, y).durum == Durum.ONAY_BEKLIYOR


def test_turkce_slug_ve_benzersiz(editor):
    a = servisler.kaydet_yazi(editor, veri(baslik="Dikkat mekanizması: Türkçe örnek"))
    b = servisler.kaydet_yazi(editor, veri(baslik="Dikkat mekanizması: Türkçe örnek"))
    assert a.slug == "dikkat-mekanizmasi-turkce-ornek"
    assert b.slug == "dikkat-mekanizmasi-turkce-ornek-2"


# --- Onay ve düzenleme -------------------------------------------------------------


def test_onay_akisi_ve_yayindaki_duzenleme(editor, yk):
    y = yayimla(editor, yk)
    assert y.durum == Durum.YAYINDA and y.yayin_tarihi is not None
    with pytest.raises(PermissionDenied):
        servisler.kaydet_yazi(editor, {"baslik": "Yeni"}, y)
    servisler.kaydet_yazi(yk, {"baslik": "Yeni"}, y)
    assert IslemKaydi.objects.filter(eylem=Eylem.YAYIMLAMA, nesne_turu="blog.yazi").exists()


def test_kaldirilan_yazi_duzenlenince_taslaga_doner(editor, yk):
    y = servisler.yayindan_kaldir(yk, yayimla(editor, yk))
    assert y.durum == Durum.KALDIRILDI
    assert servisler.kaydet_yazi(editor, {"ozet": "Güncel"}, y).durum == Durum.TASLAK


def test_onay_bekleyen_duzenlenemez(editor, yk):
    y = akis.onaya_gonder(editor, servisler.kaydet_yazi(editor, veri()))
    for k in (editor, yk):
        with pytest.raises(PermissionDenied):
            servisler.kaydet_yazi(k, {"baslik": "x"}, y)


def test_mevcut_konular(editor):
    servisler.kaydet_yazi(editor, veri(konular=["NLP", "Türkçe"]))
    servisler.kaydet_yazi(editor, veri(konular=["nlp", "LLM"]))
    assert servisler.mevcut_konular() == ["LLM", "NLP", "Türkçe"]


# --- Silme ---------------------------------------------------------------------


def test_hazirlayan_hic_yayimlanmamis_taslagi_siler(editor, editor2):
    y = servisler.kaydet_yazi(editor, veri())
    assert not servisler.dogrudan_silebilir_mi(editor2, y)
    servisler.sil(editor, y)
    assert not Yazi.objects.exists()


def test_yayindaki_yazi_istekle_silinir(editor, yk, baskan):
    y = yayimla(editor, yk)
    assert not servisler.dogrudan_silebilir_mi(editor, y)
    istek = servisler.silme_istegi_gonder(editor, y, "Yanlış makale.")
    with pytest.raises(PermissionDenied):
        servisler.silme_istegini_onayla(yk, istek)
    with pytest.raises(PermissionDenied):
        servisler.silme_istegi_gonder(editor, y, "İkinci istek")
    servisler.silme_istegini_onayla(baskan, istek)
    assert not Yazi.objects.exists()
    assert IslemKaydi.objects.filter(eylem=Eylem.SILME, nesne_turu="blog.yazi").exists()


def test_silme_istegi_reddedilir(editor, yk, baskan):
    y = yayimla(editor, yk)
    istek = servisler.silme_istegini_reddet(baskan, servisler.silme_istegi_gonder(editor, y, "x"), "Kalsın.")
    assert istek.durum == IstekDurumu.REDDEDILDI
    assert Yazi.objects.filter(pk=y.pk).exists()


# --- API -------------------------------------------------------------------------


def test_api_yalnizca_yayindakileri_doner(client, editor, yk):
    servisler.kaydet_yazi(editor, veri(baslik="Taslak"))
    akis.onaya_gonder(editor, servisler.kaydet_yazi(editor, veri(baslik="Bekleyen")))
    y = yayimla(editor, yk, baslik="Yayında")
    yanit = client.get(reverse("api_blog"))
    assert yanit.status_code == 200
    [oge] = yanit.json()
    assert oge == {
        "slug": y.slug,
        "baslik": "Yayında",
        "ozet": "Dikkat mekanizmasının özeti.",
        "govde": "<p>Giriş.</p>" + KOD,
        "kapak": None,
        "yayin_tarihi": y.yayin_tarihi.isoformat(),
        "yazar": "Ayşe Yılmaz",
        "konular": ["NLP", "Transformer"],
        "makale": {
            "baslik": "Attention Is All You Need",
            "yazarlar": "A. Vaswani ve diğerleri",
            "yer": "NeurIPS",
            "yil": 2017,
            "baglanti": "https://arxiv.org/abs/1706.03762",
        },
    }


def test_api_panel_ici_bilgi_vermez(client, editor, yk):
    yayimla(editor, yk)
    metin = client.get(reverse("api_blog")).content.decode()
    for gizli in ("editor@ornek.org", "yk@ornek.org", "onay_notu", "olusturan"):
        assert gizli not in metin
