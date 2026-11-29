"""Kaynak modeli ve servisleri (K-36): doğrulama, onay akışı, düzenleme yetkisi, sıra, silme."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from apps.denetim.models import Eylem, IslemKaydi
from apps.kaynaklar import servisler
from apps.kaynaklar.dogrula import baglantilari_dogrula, bibtex_dogrula
from apps.kaynaklar.models import Durum, IstekDurumu, Kaynak, SiraIstegi, Tur
from apps.onay import akis

from .yardimci import pdf_dosyasi, veri, yayimla

pytestmark = pytest.mark.django_db


# --- Doğrulama ------------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    ["javascript:alert(1)", "http://ornek.org", "data:text/html,x", "ftp://ornek.org/a", "//ornek.org", "https://"],
)
def test_https_olmayan_baglanti_reddedilir(url):
    with pytest.raises(ValidationError):
        baglantilari_dogrula([{"ad": "Kod", "url": url}])


def test_baglanti_sayisi_ve_bicimi_sinirli():
    with pytest.raises(ValidationError):
        baglantilari_dogrula([{"ad": f"B{i}", "url": "https://ornek.org"} for i in range(7)])
    with pytest.raises(ValidationError):
        baglantilari_dogrula([{"ad": "", "url": "https://ornek.org"}])
    with pytest.raises(ValidationError):
        baglantilari_dogrula([{"ad": "Kod", "url": "https://ornek.org", "fazla": 1}])
    assert baglantilari_dogrula([{"ad": " Kod ", "url": " https://ornek.org/a "}]) == [{"ad": "Kod", "url": "https://ornek.org/a"}]


@pytest.mark.parametrize("metin", ["inproceedings{a, title={x}}", "@article{a, title={x}", "@article{a}}{"])
def test_gecersiz_bibtex_reddedilir(metin):
    with pytest.raises(ValidationError):
        bibtex_dogrula(metin)


def test_bibtex_bos_olabilir_ve_kirpilir():
    assert bibtex_dogrula("  ") == ""
    assert bibtex_dogrula("\n@misc{a, title={B}}\r\n") == "@misc{a, title={B}}"


def test_model_her_kayitta_dogrular(editor):
    """Admin veya kabuk gibi başka bir yoldan da geçersiz bağlantı girmez."""
    k = Kaynak(baslik="X", bilgi="Y", baglantilar=[{"ad": "Kod", "url": "javascript:alert(1)"}], olusturan=editor)
    with pytest.raises(ValidationError):
        k.save()
    assert not Kaynak.objects.exists()


def test_slug_turkce_ve_benzersiz(editor):
    a = servisler.kaydet_kaynak(editor, veri(baslik="Çağdaş Türkçe Derlemi"))
    b = servisler.kaydet_kaynak(editor, veri(baslik="Çağdaş Türkçe Derlemi"))
    c = servisler.kaydet_kaynak(editor, veri(baslik="!!!"))
    assert (a.slug, b.slug, c.slug) == ("cagdas-turkce-derlemi", "cagdas-turkce-derlemi-2", "kaynak")


# --- Onay akışı ve düzenleme --------------------------------------------------------


def test_editor_yayimlayamaz_yk_yayimlar(editor, yk):
    k = akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri()))
    with pytest.raises(PermissionDenied):
        akis.onayla(editor, k)
    k = akis.onayla(yk, k)
    assert k.durum == Durum.YAYINDA and k.yayin_tarihi is not None and k.onaylayan == yk


def test_bilgi_satiri_bos_kaynak_onaya_gitmez(editor):
    k = servisler.kaydet_kaynak(editor, veri(bilgi=""))
    with pytest.raises(ValidationError):
        akis.onaya_gonder(editor, k)


def test_yayindakini_yalnizca_yk_duzenler_ve_kayda_duser(editor, yk):
    k = yayimla(editor, yk)
    with pytest.raises(PermissionDenied):
        servisler.kaydet_kaynak(editor, {"baslik": "Yeni"}, k)
    servisler.kaydet_kaynak(yk, {"baslik": "Yeni"}, k)
    k.refresh_from_db()
    assert k.baslik == "Yeni" and k.durum == Durum.YAYINDA
    assert IslemKaydi.objects.filter(eylem=Eylem.YAYIMLAMA, nesne_id=str(k.pk), ayrinti__yayindaki_duzenleme=True).exists()


def test_onay_bekleyen_duzenlenemez(editor, yk):
    k = akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri()))
    for kisi in (editor, yk):
        with pytest.raises(PermissionDenied):
            servisler.kaydet_kaynak(kisi, {"baslik": "Yeni"}, k)


def test_kaldirilan_duzenlenince_taslaga_doner(editor, yk):
    k = servisler.yayindan_kaldir(yk, yayimla(editor, yk))
    assert k.durum == Durum.KALDIRILDI
    k = servisler.kaydet_kaynak(editor, {"baslik": "Düzeltildi"}, k)
    assert k.durum == Durum.TASLAK


def test_editor_yayindan_kaldiramaz(editor, yk):
    k = yayimla(editor, yk)
    with pytest.raises(PermissionDenied):
        servisler.yayindan_kaldir(editor, k)


def test_pdf_dogrulanir_degistirilir_ve_kaldirilir(editor, django_capture_on_commit_callbacks):
    with pytest.raises(ValidationError):
        servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi(b"<html>degil</html>"))
    with pytest.raises(ValidationError):
        servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi(b"%PDF-1.4\n/JavaScript (x)\n%%EOF\n"))
    k = servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi())
    ilk = k.pdf.name
    assert k.pdf.storage.exists(ilk)
    with django_capture_on_commit_callbacks(execute=True):
        k = servisler.kaydet_kaynak(editor, {}, k, pdf=pdf_dosyasi())
    assert k.pdf.name != ilk and not k.pdf.storage.exists(ilk)
    depo, ikinci = k.pdf.storage, k.pdf.name
    with django_capture_on_commit_callbacks(execute=True):
        k = servisler.kaydet_kaynak(editor, {}, k, pdf_kaldir=True)
    assert not k.pdf and not depo.exists(ikinci)


# --- Sıra -----------------------------------------------------------------------------


@pytest.fixture
def uc_yayin(editor, yk):
    return [yayimla(editor, yk, baslik=f"Yayın {i}") for i in range(1, 4)]


def kimlikler(tur=Tur.YAYIN):
    return list(servisler.yayindakiler(tur).values_list("pk", flat=True))


def test_yeni_yayimlanan_turun_sonuna_eklenir(editor, yk, uc_yayin):
    arac = yayimla(editor, yk, tur=Tur.ARAC, baslik="Araç")
    assert arac.sira == 1
    assert kimlikler() == [k.pk for k in uc_yayin]
    dorduncu = yayimla(editor, yk, baslik="Yayın 4")
    assert kimlikler()[-1] == dorduncu.pk


def test_editor_sirayi_dogrudan_degistiremez(editor, uc_yayin):
    with pytest.raises(PermissionDenied):
        servisler.sirayi_kaydet(editor, Tur.YAYIN, kimlikler()[::-1])


def test_yk_sirayi_dogrudan_kaydeder(yk, uc_yayin):
    yeni = kimlikler()[::-1]
    servisler.sirayi_kaydet(yk, Tur.YAYIN, yeni)
    assert kimlikler() == yeni
    assert IslemKaydi.objects.filter(eylem=Eylem.SIRALAMA, kullanici=yk).exists()


def test_eksik_veya_yabanci_kimlikli_sira_reddedilir(yk, editor, uc_yayin):
    a, b, c = kimlikler()
    taslak = servisler.kaydet_kaynak(editor, veri(baslik="Taslak"))
    for yanlis in ([a, b], [a, b, b], [a, b, taslak.pk], [a, b, c, taslak.pk]):
        with pytest.raises(ValidationError):
            servisler.sirayi_kaydet(yk, Tur.YAYIN, yanlis)
        with pytest.raises(ValidationError):
            servisler.sira_istegi_gonder(editor, Tur.YAYIN, yanlis)


def test_sira_istegi_onaylaninca_uygulanir(editor, yk, uc_yayin):
    yeni = kimlikler()[::-1]
    istek = servisler.sira_istegi_gonder(editor, Tur.YAYIN, yeni)
    assert kimlikler() != yeni  # onaydan önce değişmez
    with pytest.raises(PermissionDenied):
        servisler.sira_istegini_onayla(editor, istek)
    servisler.sira_istegini_onayla(yk, istek)
    istek.refresh_from_db()
    assert istek.durum == IstekDurumu.ONAYLANDI and kimlikler() == yeni


def test_tur_basina_tek_bekleyen_istek(editor, editor2, uc_yayin):
    servisler.sira_istegi_gonder(editor, Tur.YAYIN, kimlikler()[::-1])
    with pytest.raises(ValidationError):
        servisler.sira_istegi_gonder(editor2, Tur.YAYIN, kimlikler()[1:] + kimlikler()[:1])


def test_degismeyen_sira_istek_olmaz(editor, uc_yayin):
    with pytest.raises(ValidationError):
        servisler.sira_istegi_gonder(editor, Tur.YAYIN, kimlikler())


@pytest.mark.parametrize("degisiklik", ["yeni_yayin", "kaldirma", "dogrudan_sira"])
def test_liste_degisince_istek_gecersiz_olur(editor, yk, uc_yayin, degisiklik):
    istek = servisler.sira_istegi_gonder(editor, Tur.YAYIN, kimlikler()[::-1])
    if degisiklik == "yeni_yayin":
        yayimla(editor, yk, baslik="Yayın 4")
    elif degisiklik == "kaldirma":
        servisler.yayindan_kaldir(yk, uc_yayin[0])
    else:
        servisler.sirayi_kaydet(yk, Tur.YAYIN, kimlikler()[1:] + kimlikler()[:1])
    oncesi = kimlikler()
    with pytest.raises(ValidationError):
        servisler.sira_istegini_onayla(yk, istek)
    istek.refresh_from_db()
    assert istek.durum == IstekDurumu.GECERSIZ and kimlikler() == oncesi
    # Geçersiz istek yeni isteği engellemez.
    servisler.sira_istegi_gonder(editor, Tur.YAYIN, oncesi[::-1])


def test_sira_istegi_reddi_not_ister(editor, yk, uc_yayin):
    istek = servisler.sira_istegi_gonder(editor, Tur.YAYIN, kimlikler()[::-1])
    with pytest.raises(ValidationError):
        servisler.sira_istegini_reddet(yk, istek, " ")
    with pytest.raises(PermissionDenied):
        servisler.sira_istegini_reddet(editor, istek, "Hayır")
    servisler.sira_istegini_reddet(yk, istek, "Eski sıra daha iyi.")
    istek.refresh_from_db()
    assert istek.durum == IstekDurumu.REDDEDILDI and istek.karar_notu == "Eski sıra daha iyi."


def test_tur_degisen_yayindaki_kaynak_yeni_turun_sonuna_gider(editor, yk, uc_yayin):
    arac = yayimla(editor, yk, tur=Tur.ARAC, baslik="Araç")
    k = servisler.kaydet_kaynak(yk, {"tur": Tur.ARAC}, uc_yayin[0])
    assert k.sira == arac.sira + 1
    assert kimlikler(Tur.ARAC) == [arac.pk, k.pk]


# --- Silme ------------------------------------------------------------------------------


def test_hic_yayimlanmamis_kendi_taslagini_editor_siler(editor, editor2):
    k = servisler.kaydet_kaynak(editor, veri())
    assert not servisler.dogrudan_silebilir_mi(editor2, k)
    servisler.sil(editor, k)
    assert not Kaynak.objects.exists()
    assert IslemKaydi.objects.filter(eylem=Eylem.SILME, kullanici=editor).exists()


def test_yayimlanmisi_editor_ve_yk_silemez_istek_gonderir(editor, yk, baskan):
    k = yayimla(editor, yk)
    for kisi in (editor, yk):
        assert not servisler.dogrudan_silebilir_mi(kisi, k)
        with pytest.raises(PermissionDenied):
            servisler.sil(kisi, k)
    # Kaldırılıp taslağa dönen kaynak da bir kez yayımlandığı için istekle silinir.
    servisler.kaydet_kaynak(yk, {"baslik": "x"}, servisler.yayindan_kaldir(yk, k))
    k.refresh_from_db()
    assert not servisler.dogrudan_silebilir_mi(editor, k)
    istek = servisler.silme_istegi_gonder(editor, k, "Yanlış eklendi.")
    with pytest.raises(PermissionDenied):
        servisler.silme_istegini_onayla(yk, istek)
    servisler.silme_istegini_onayla(baskan, istek)
    assert not Kaynak.objects.exists()


def test_silme_istegi_reddedilir_ve_tek_bekleyen_olur(editor, editor2, yk, baskan):
    k = yayimla(editor, yk)
    istek = servisler.silme_istegi_gonder(editor, k, "Gerek yok.")
    assert not servisler.silme_istegi_gonderebilir_mi(editor2, k)
    servisler.silme_istegini_reddet(baskan, istek, "Kalsın.")
    istek.refresh_from_db()
    assert istek.durum == IstekDurumu.REDDEDILDI and Kaynak.objects.exists()
    assert servisler.silme_istegi_gonderebilir_mi(editor2, k)


def test_silinen_kaynagin_pdfi_silinir(editor, baskan, django_capture_on_commit_callbacks):
    k = servisler.kaydet_kaynak(editor, veri(), pdf=pdf_dosyasi())
    depo, ad = k.pdf.storage, k.pdf.name
    with django_capture_on_commit_callbacks(execute=True):
        servisler.sil(baskan, k)
    assert not depo.exists(ad)


def test_suresi_dolmus_yk_hicbir_sey_yapamaz(kullanici_yap, editor):
    from datetime import timedelta

    from django.utils import timezone

    from apps.accounts.models import Rol

    gecmis = timezone.localdate() - timedelta(days=1)
    eski = kullanici_yap(Rol.YONETIM_KURULU, "Başkan", bitis=gecmis, baslangic=gecmis - timedelta(days=30))
    k = akis.onaya_gonder(editor, servisler.kaydet_kaynak(editor, veri()))
    with pytest.raises(PermissionDenied):
        akis.onayla(eski, k)
    with pytest.raises(PermissionDenied):
        servisler.kaydet_kaynak(eski, veri())
    assert not SiraIstegi.objects.exists()


def test_aciklama_duz_metin_ve_paragraflar(editor):
    from apps.kaynaklar.dogrula import aciklama_dogrula

    assert aciklama_dogrula("  Bir   iki\r\nüç.\r\n\r\n\r\nİkinci  paragraf. ") == "Bir iki üç.\n\nİkinci paragraf."
    with pytest.raises(ValidationError):
        aciklama_dogrula("x" * 1501)
    k = servisler.kaydet_kaynak(editor, veri(aciklama="<script>alert(1)</script> Özet."))
    assert k.aciklama == "<script>alert(1)</script> Özet."  # saklanır, her yerde kaçışlanarak gösterilir
