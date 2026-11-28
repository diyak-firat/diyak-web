from datetime import timedelta
from urllib.parse import urlparse

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import QueryDict
from django.utils import timezone

from apps.accounts.models import Rol
from apps.etkinlikler.models import Etkinlik
from apps.formlar.cevap import cevaplari_dogrula, tekil_normalize
from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Katilim, Yanit, YanitDurumu
from apps.onay import akis

pytestmark = pytest.mark.django_db
GELECEK = timezone.now() + timedelta(days=10)


@pytest.fixture
def metin():
    return AydinlatmaMetni.objects.get(surum=1)


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR)


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman")


def form_yap(metin, **ek):
    ek.setdefault("baslik", "NLP atölyesi kaydı")
    ek.setdefault("kapanis", GELECEK)
    return Form.objects.create(aydinlatma_metni=metin, **ek)


def gonderi(**ek):
    veri = {"ad": "Ayşe", "soyad": "Yılmaz", "eposta": "ornek@firat.edu.tr", "aydinlatma_onayi": "on"}
    veri.update(ek)
    return veri


# --- Aydınlatma metni -------------------------------------------------------


def test_ilk_aydinlatma_metni_universitenin_metni(metin):
    assert metin.saklama_gun == 3650
    adres = urlparse(metin.kaynak_adresi)
    assert (adres.scheme, adres.hostname) == ("https", "acikriza.firat.edu.tr")
    assert "6698 sayılı" in metin.metin and "kvkk@firat.edu.tr" in metin.metin
    assert AydinlatmaMetni.guncel() == metin


def test_yanit_almis_metin_degistirilemez_yeni_surum_acilir(metin):
    form = form_yap(metin)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    metin.metin += " Değişiklik."
    with pytest.raises(ValidationError):
        metin.save()
    metin.refresh_from_db()
    metin.yururluk_tarihi = timezone.localdate()  # yürürlük tarihi düzeltmesi serbest
    metin.save()
    yeni = AydinlatmaMetni.objects.create(
        baslik="Etkinlik katılımcısı aydınlatma metni", metin="…", surum=2,
        yururluk_tarihi=timezone.localdate(), saklama_gun=365,
    )
    assert AydinlatmaMetni.guncel() == yeni


# --- Form -------------------------------------------------------------------


def test_yeni_form_hazir_alanlarla_ve_metnin_saklama_suresiyle_gelir(metin):
    form = form_yap(metin)
    assert [a["id"] for a in form.alanlar["alanlar"]] == ["ad", "soyad", "eposta", "bolum", "sinif"]
    assert form.tekil_alan == "eposta"
    assert form.saklama_gun == 3650
    assert form.slug == "nlp-atolyesi-kaydi"
    assert form_yap(metin).slug == "nlp-atolyesi-kaydi-2"
    assert form.durum == FormDurumu.TASLAK


def test_saklama_suresi_metindekinden_uzun_olamaz(metin):
    with pytest.raises(ValidationError):
        form_yap(metin, saklama_gun=3651)
    assert form_yap(metin, saklama_gun=365).saklama_gun == 365


def test_semaya_uymayan_tanim_kaydedilemez(metin):
    with pytest.raises(ValidationError):
        form_yap(metin, alanlar={"surum": 1, "alanlar": [{"id": "x", "tur": "dosya", "etiket": "CV"}]})
    assert not Form.objects.exists()


def test_tekil_alan_tanimla_uyumlu_olmali(metin):
    with pytest.raises(ValidationError):
        form_yap(metin, tekil_alan="sinif")
    # E-posta alanı kaldırılırsa tekil alan da kaldırılmalı.
    with pytest.raises(ValidationError):
        form_yap(metin, alanlar={"surum": 1, "alanlar": []})
    form = form_yap(metin, alanlar={"surum": 1, "alanlar": []}, tekil_alan="")
    assert form.eposta_alani is None


def test_kapanis_acilistan_once_olamaz(metin):
    with pytest.raises(IntegrityError), transaction.atomic():
        form_yap(metin, acilis=GELECEK, kapanis=GELECEK - timedelta(hours=1))


def test_silinme_tarihi_etkinlik_bitisinden_yoksa_kapanistan(metin):
    form = form_yap(metin, saklama_gun=30)
    assert form.silinme_tarihi == GELECEK + timedelta(days=30)
    bitis = GELECEK + timedelta(days=5)
    etkinlik = Etkinlik.objects.create(ad="Atölye", baslangic=GELECEK, bitis=bitis, yer="[Salon]")
    form.etkinlik = etkinlik
    form.save()
    assert form.silinme_tarihi == bitis + timedelta(days=30)


def test_yanit_gelince_alan_silinemez_ama_yeni_alan_eklenebilir(metin):
    form = form_yap(metin)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    form.alanlar["alanlar"].append({"id": "q1", "tur": "uzun_metin", "etiket": "Beklenti", "zorunlu": False})
    form.save()
    form.alanlar["alanlar"] = [a for a in form.alanlar["alanlar"] if a["id"] != "bolum"]
    with pytest.raises(ValidationError):
        form.save()


def test_kapanissiz_form_onaya_gider_erken_kapatilinca_kapanis_bugun(metin, editor, yk):
    """Üyelik kaydı gibi süresiz formlar: kapanış isteğe bağlı; erken kapatılınca kapanış bugündür."""
    from apps.formlar.servisler import erken_kapat

    form = form_yap(metin, kapanis=None, olusturan=editor)
    form.sahipler.add(editor)
    assert form.eksikler() == [] and form.silinme_tarihi is None
    akis.onayla(yk, akis.onaya_gonder(editor, form))
    erken_kapat(editor, form)
    form.refresh_from_db()
    assert form.durum == FormDurumu.KAPALI and form.kapanis is not None
    assert form.silinme_tarihi == form.kapanis + timedelta(days=form.saklama_gun)


def test_onay_akisi_formu_acar(metin, editor, yk):
    form = form_yap(metin, olusturan=editor)
    with pytest.raises(ValidationError):  # sahibi yok
        akis.onaya_gonder(editor, form)
    form.sahipler.add(editor)
    akis.onaya_gonder(editor, form)
    akis.onayla(yk, form)
    form.refresh_from_db()
    assert form.durum == FormDurumu.ACIK and form.onaylayan == yk


@pytest.mark.parametrize(
    "ayar, parca",
    [
        ({"kapanis": timezone.now() - timedelta(days=1)}, "geçmiş"),
        ({"acik_riza_gerekli": True}, "kutunun yanındaki cümle"),
        ({"alanlar": {"surum": 1, "alanlar": []}, "tekil_alan": ""}, "en az bir soru"),
    ],
)
def test_onay_eksikleri(metin, editor, ayar, parca):
    form = form_yap(metin, **ayar)
    form.sahipler.add(editor)
    assert any(parca in e for e in form.eksikler())


# --- Yanıt ------------------------------------------------------------------


def test_varsayilan_olarak_ayni_kisiden_birden_cok_yanit_kabul_edilir(metin):
    form = form_yap(metin)
    assert form.coklu_yanit is True
    for _ in range(2):
        y = Yanit.objects.create(form=form, cevaplar={}, tekil_deger="ornek@firat.edu.tr", aydinlatma_surumu=metin)
        assert y.tekil_kilit is None
    assert Yanit.objects.filter(form=form, tekil_deger="ornek@firat.edu.tr").count() == 2


def test_tek_yanit_kabul_eden_formda_ikinci_yanit_reddedilir(metin):
    form, diger_form = form_yap(metin, coklu_yanit=False), form_yap(metin, coklu_yanit=False)
    Yanit.objects.create(form=form, cevaplar={}, tekil_deger="ornek@firat.edu.tr", aydinlatma_surumu=metin)
    Yanit.objects.create(form=diger_form, cevaplar={}, tekil_deger="ornek@firat.edu.tr", aydinlatma_surumu=metin)
    Yanit.objects.create(form=form, cevaplar={}, tekil_deger=None, aydinlatma_surumu=metin)
    Yanit.objects.create(form=form, cevaplar={}, tekil_deger=None, aydinlatma_surumu=metin)
    with pytest.raises(IntegrityError), transaction.atomic():
        Yanit.objects.create(form=form, cevaplar={}, tekil_deger="ornek@firat.edu.tr", aydinlatma_surumu=metin)


def test_yanit_gelince_coklu_yanit_ayari_degismez(metin):
    form = form_yap(metin)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    form.coklu_yanit = False
    with pytest.raises(ValidationError):
        form.save()


def test_yanit_varsayilanlari_ve_kisisel_veri_gostermeyen_adi(metin):
    yanit = Yanit.objects.create(form=form_yap(metin), cevaplar={"ad": "Ayşe"}, aydinlatma_surumu=metin)
    assert yanit.durum == YanitDurumu.BASVURDU and yanit.katilim == Katilim.BILINMIYOR
    assert str(yanit) == f"Yanıt #{yanit.pk}" and "Ayşe" not in str(yanit)


def test_yaniti_olan_form_ve_metin_silinemez(metin):
    form = form_yap(metin)
    Yanit.objects.create(form=form, cevaplar={}, aydinlatma_surumu=metin)
    from django.db.models import ProtectedError

    with pytest.raises(ProtectedError):
        form.delete()
    with pytest.raises(ProtectedError):
        metin.delete()


# --- Yanıt doğrulaması ------------------------------------------------------


def test_varsayilan_formla_gecerli_gonderim(metin):
    sonuc = cevaplari_dogrula(form_yap(metin), gonderi(eposta="  Ornek@Firat.edu.tr "))
    assert sonuc.cevaplar == {
        "ad": "Ayşe", "soyad": "Yılmaz", "eposta": "Ornek@Firat.edu.tr", "bolum": None, "sinif": None,
    }
    assert sonuc.tekil_deger == "ornek@firat.edu.tr"
    assert sonuc.acik_riza is False


def test_aydinlatma_onayi_her_zaman_zorunlu(metin):
    form = form_yap(metin, alanlar={"surum": 1, "alanlar": []}, tekil_alan="")
    with pytest.raises(ValidationError) as hata:
        cevaplari_dogrula(form, {})
    assert "aydinlatma_onayi" in hata.value.message_dict
    assert cevaplari_dogrula(form, {"aydinlatma_onayi": "on"}).cevaplar == {}


def test_acik_riza_istege_bagli(metin):
    """Açık rıza hizmetin ön şartı yapılamaz (K-35): işaretlemeyen de gönderebilir, sonuç kaydedilir."""
    form = form_yap(metin, acik_riza_gerekli=True, acik_riza_metni="Fotoğrafımın paylaşılmasına izin veriyorum.")
    assert cevaplari_dogrula(form, gonderi()).acik_riza is False
    assert cevaplari_dogrula(form, gonderi(acik_riza="on")).acik_riza is True
    # Form açık rıza sormuyorsa gönderilen değer yok sayılır.
    assert cevaplari_dogrula(form_yap(metin), gonderi(acik_riza="on")).acik_riza is False


def test_form_turu_dugme_ve_anket(metin):
    assert form_yap(metin).dugme_yazisi == "Kayıt ol"
    assert form_yap(metin, kayit_usulu="basvuru").tesekkur == "Başvurunuz alındı."
    anket = form_yap(metin, kayit_usulu="anket", kontenjan=40)
    assert anket.dugme_yazisi == "Gönder" and anket.kontenjan is None  # ankette kontenjan yok
    assert form_yap(metin, tesekkur_mesaji="Üyelik kaydınızı yaptınız!").tesekkur == "Üyelik kaydınızı yaptınız!"


def test_onay_sorusuna_pdf_baglanir(metin):
    from django.core.files.base import ContentFile

    from apps.formlar.models import FormEki

    form = form_yap(metin)
    baska = form_yap(metin)
    ek = FormEki.objects.create(form=form, ad="Kurallar", dosya=ContentFile(b"%PDF-1.4\n%%EOF", name="k.pdf"))
    baska_ek = FormEki.objects.create(form=baska, ad="Başka", dosya=ContentFile(b"%PDF-1.4\n%%EOF", name="b.pdf"))
    soru = {"id": "kural", "tur": "onay", "etiket": "Kuralları okudum, kabul ediyorum", "zorunlu": True}
    form.alanlar["alanlar"].append({**soru, "ek": baska_ek.pk})
    with pytest.raises(ValidationError):  # başka formun eki bağlanamaz
        form.save()
    form.alanlar["alanlar"][-1]["ek"] = ek.pk
    form.save()
    with pytest.raises(ValidationError):
        form_yap(metin, alanlar={"surum": 1, "alanlar": [{**soru, "ek": "x"}]}, tekil_alan="")

def test_zorunlu_alanlar_ve_bilinmeyen_anahtarlar(metin):
    with pytest.raises(ValidationError) as hata:
        cevaplari_dogrula(form_yap(metin), {"aydinlatma_onayi": "on", "ad": "   ", "sizma": "x"})
    assert set(hata.value.message_dict) == {"ad", "soyad", "eposta"}
    sonuc = cevaplari_dogrula(form_yap(metin), gonderi(sizma="x"))
    assert "sizma" not in sonuc.cevaplar


def tek_alanli(metin, **alan):
    alan = {"id": "q1", "etiket": "Soru", "zorunlu": True, **alan}
    return form_yap(metin, alanlar={"surum": 1, "alanlar": [alan]}, tekil_alan="")


def kontrol(form, deger, **ek):
    veri = {"aydinlatma_onayi": "on", "q1": deger, **ek}
    try:
        return cevaplari_dogrula(form, veri).cevaplar
    except ValidationError as hata:
        return hata.message_dict


@pytest.mark.parametrize(
    "alan, deger, beklenen",
    [
        ({"tur": "kisa_metin"}, "  iki   kelime \n", "iki kelime"),
        ({"tur": "kisa_metin"}, "x" * 201, None),
        ({"tur": "kisa_metin", "bicim": "ogrenci_no"}, "220201001", "220201001"),
        ({"tur": "kisa_metin", "bicim": "ogrenci_no"}, "2202-01", None),
        ({"tur": "kisa_metin", "bicim": "ogrenci_no"}, "1234", None),
        ({"tur": "kisa_metin", "bicim": "telefon"}, "+90 (555) 123-45-67", "+90 (555) 123-45-67"),
        ({"tur": "kisa_metin", "bicim": "telefon"}, "0555 123 45", None),
        ({"tur": "kisa_metin", "bicim": "telefon"}, "0555 123 45 67 x", None),
        ({"tur": "uzun_metin"}, "satır 1\r\nsatır 2\x00", "satır 1\nsatır 2"),
        ({"tur": "uzun_metin"}, "x" * 2001, None),
        ({"tur": "eposta"}, "eposta-degil", None),
        ({"tur": "tek_secim", "secenekler": ["Evet", "Hayır"]}, "Evet", "Evet"),
        ({"tur": "tek_secim", "secenekler": ["Evet", "Hayır"]}, "Belki", None),
        ({"tur": "acilir_liste", "secenekler": ["A", "B"]}, "B", "B"),
        ({"tur": "tarih", "kip": "tarih"}, "2026-12-05", "2026-12-05"),
        ({"tur": "tarih", "kip": "tarih"}, "05.12.2026", None),
        ({"tur": "tarih", "kip": "tarih", "en_gec": "2026-12-01"}, "2026-12-05", None),
        ({"tur": "tarih", "kip": "tarih_saat", "en_erken": "2026-12-05T10:00"}, "2026-12-05T09:59", None),
        ({"tur": "tarih", "kip": "tarih_saat"}, "2026-12-05T10:30", "2026-12-05T10:30"),
        ({"tur": "olcek", "en_az": 1, "en_cok": 5}, "5", 5),
        ({"tur": "olcek", "en_az": 1, "en_cok": 5}, "0", None),
        ({"tur": "olcek", "en_az": 0, "en_cok": 10}, "0", 0),
        ({"tur": "olcek", "en_az": 1, "en_cok": 5}, "3.5", None),
        ({"tur": "onay"}, "on", True),
        ({"tur": "onay"}, "", None),
    ],
)
def test_alan_turleri(metin, alan, deger, beklenen):
    sonuc = kontrol(tek_alanli(metin, **alan), deger)
    if beklenen is None:
        assert "q1" in sonuc, sonuc
    else:
        assert sonuc == {"q1": beklenen}


def test_istege_bagli_bos_alanlar(metin):
    for alan, bos in [
        ({"tur": "kisa_metin"}, None),
        ({"tur": "olcek", "en_az": 1, "en_cok": 5}, None),
        ({"tur": "coklu_secim", "secenekler": ["A", "B"]}, []),
        ({"tur": "onay"}, False),
    ]:
        assert kontrol(tek_alanli(metin, zorunlu=False, **alan), "") == {"q1": bos}


def test_diger_secenegi(metin):
    form = tek_alanli(metin, tur="tek_secim", secenekler=["A", "B"], diger=True)
    assert kontrol(form, "__diger__", q1__diger="  Kendi cevabım ") == {"q1": "Diğer", "q1__diger": "Kendi cevabım"}
    assert "q1" in kontrol(form, "__diger__")  # metin boşsa zorunlu
    assert "q1" in kontrol(form, "__diger__", q1__diger="x" * 151)
    assert kontrol(form, "A", q1__diger="yok sayılır") == {"q1": "A"}
    form_digersiz = tek_alanli(metin, tur="tek_secim", secenekler=["A", "B"])
    assert "q1" in kontrol(form_digersiz, "__diger__", q1__diger="x")


def test_coklu_secim(metin):
    form = tek_alanli(metin, tur="coklu_secim", secenekler=["A", "B", "C"], diger=True, en_fazla=2)
    veri = QueryDict(mutable=True)
    veri.update({"aydinlatma_onayi": "on"})
    veri.setlist("q1", ["C", "A", "A"])
    assert cevaplari_dogrula(form, veri).cevaplar == {"q1": ["A", "C"]}
    veri.setlist("q1", ["B", "__diger__"])
    veri["q1__diger"] = "D"
    assert cevaplari_dogrula(form, veri).cevaplar == {"q1": ["B", "Diğer"], "q1__diger": "D"}
    for bozuk in (["A", "B", "C"], ["A", "Z"], []):
        veri.setlist("q1", bozuk)
        with pytest.raises(ValidationError):
            cevaplari_dogrula(form, veri)


@pytest.mark.parametrize(
    "alan, a, b",
    [
        ({"tur": "eposta"}, "Ornek@Firat.EDU.tr", "ornek@firat.edu.tr"),
        ({"tur": "kisa_metin", "bicim": "telefon"}, "+90 555 123 45 67", "0555-123-4567"),
        ({"tur": "kisa_metin", "bicim": "telefon"}, "5551234567", "(0555) 123 45 67"),
        ({"tur": "kisa_metin"}, "IŞIK  İnce", "ışık ince"),
    ],
)
def test_tekil_normalize_ayni_kisiyi_eslestirir(alan, a, b):
    assert tekil_normalize(alan, a) == tekil_normalize(alan, b)


def test_tekil_deger_ogrenci_numarasindan(metin):
    alanlar = {"surum": 1, "alanlar": [{"id": "no", "tur": "kisa_metin", "etiket": "No", "zorunlu": True, "bicim": "ogrenci_no"}]}
    form = form_yap(metin, alanlar=alanlar, tekil_alan="no")
    assert cevaplari_dogrula(form, {"aydinlatma_onayi": "on", "no": " 220201001 "}).tekil_deger == "220201001"
