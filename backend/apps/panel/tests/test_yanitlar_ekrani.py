"""Yanıtlar: yetki, işlem kaydı, CSV, katılım ve katılmama notu, silme, gece görevleri (PANEL.md §8, §9, §12 A5)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.formlar import yanitlar as kurallar
from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Katilim, Yanit, YanitDurumu

pytestmark = pytest.mark.django_db


@pytest.fixture
def metin():
    return AydinlatmaMetni.objects.get(surum=1)


@pytest.fixture
def sahip(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="sahip@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


def form_yap(metin, sahip=None, **ek):
    ek.setdefault("durum", FormDurumu.ACIK)
    ek.setdefault("kapanis", timezone.now() + timedelta(days=5))
    form = Form.objects.create(baslik=ek.pop("baslik", "Atölye kaydı"), aydinlatma_metni=metin, **ek)
    if sahip:
        form.sahipler.add(sahip)
    return form


def yanit_yap(form, metin, eposta="ornek@firat.edu.tr", **ek):
    cevaplar = {"ad": "Ayşe", "soyad": "Yılmaz", "eposta": eposta, "bolum": None, "sinif": None}
    cevaplar.update(ek.pop("cevaplar", {}))
    return Yanit.objects.create(form=form, cevaplar=cevaplar, tekil_deger=eposta.lower(), aydinlatma_surumu=metin, **ek)


@pytest.fixture
def form(metin, sahip):
    return form_yap(metin, sahip)


def adresler(form, yanit):
    return {
        "liste": reverse("panel:form_yanitlar", args=[form.pk]),
        "csv": reverse("panel:form_yanitlar_csv", args=[form.pk]),
        "sil": reverse("panel:form_yanit_sil", args=[form.pk, yanit.pk]),
    }


# ---------- Yetki ----------


def test_giris_yapmamis(client, form, metin):
    for ad, a in adresler(form, yanit_yap(form, metin)).items():
        istek = client.post if ad == "sil" else client.get
        assert istek(a)["Location"].startswith(reverse("panel:giris")), ad
    assert Yanit.objects.count() == 1


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_rolsuz_ve_teknik_goremez(client, kullanici_yap, tam_giris, form, metin, rol):
    a = adresler(form, yanit_yap(form, metin))
    tam_giris(kullanici_yap(rol))
    assert client.get(a["liste"]).status_code == 403
    assert client.get(a["csv"]).status_code == 403
    assert client.post(a["sil"]).status_code == 403


def test_baska_formun_sahibi_goremez(client, kullanici_yap, tam_giris, form, metin):
    """Kabul ölçütü: form sahibi başka formun yanıtlarını göremez."""
    y = yanit_yap(form, metin)
    baska_sahip = kullanici_yap(Rol.EDITOR)
    form_yap(metin, baska_sahip, baslik="Kendi formu")
    tam_giris(baska_sahip)
    a = adresler(form, y)
    assert client.get(a["liste"]).status_code == 403
    assert client.get(a["csv"]).status_code == 403
    assert client.post(a["liste"], {f"katilim_{y.pk}": "katildi"}).status_code == 403
    y.refresh_from_db()
    assert y.katilim == Katilim.BILINMIYOR
    liste = client.get(reverse("panel:formlar")).content.decode()
    assert a["liste"] not in liste  # listede bağlantı da yok


def test_suresi_dolmus_sahip_goremez(client, kullanici_yap, tam_giris, metin):
    dun = timezone.localdate() - timedelta(days=1)
    eski = kullanici_yap(Rol.EDITOR, baslangic=dun - timedelta(days=100), bitis=dun)
    form = form_yap(metin, eski)
    tam_giris(eski)
    assert client.get(reverse("panel:form_yanitlar", args=[form.pk])).status_code == 403


def test_danisman_gorur_ama_indiremez_isaretleyemez_silemez(client, kullanici_yap, tam_giris, form, metin):
    y = yanit_yap(form, metin)
    tam_giris(kullanici_yap(Rol.DANISMAN))
    a = adresler(form, y)
    sayfa = client.get(a["liste"])
    assert sayfa.status_code == 200 and "Ayşe" in sayfa.content.decode()
    assert "CSV indir" not in sayfa.content.decode() and f'name="katilim_{y.pk}"' not in sayfa.content.decode()
    assert client.get(a["csv"]).status_code == 403
    assert client.post(a["liste"], {f"durum_{y.pk}": "ret"}).status_code == 403
    assert client.post(a["sil"]).status_code == 403
    assert Yanit.objects.filter(pk=y.pk, durum=YanitDurumu.BASVURDU).exists()


def test_sahip_gorur_ve_goruntuleme_kayda_duser(client, tam_giris, sahip, form, metin):
    yanit_yap(form, metin)
    tam_giris(sahip)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[form.pk]))
    assert sayfa.status_code == 200 and sayfa["Cache-Control"].startswith("max-age=0")
    kayit = IslemKaydi.objects.get(eylem=Eylem.YANIT_GORUNTULEME)
    assert kayit.kullanici == sahip and kayit.nesne_id == str(form.pk)
    assert "otomatik silinecek" in sayfa.content.decode()


# ---------- CSV ----------


def test_csv_formul_enjeksiyonu_ve_bom(client, tam_giris, sahip, form, metin):
    """Kabul ölçütü: =HYPERLINK(...) içeren yanıt CSV'de etkisizleşir; indirme kayda düşer."""
    yanit_yap(form, metin, cevaplar={"ad": '=HYPERLINK("http://kotu.example","tıkla")', "soyad": "+90", "bolum": "@SUM(A1)"})
    tam_giris(sahip)
    yanit = client.get(reverse("panel:form_yanitlar_csv", args=[form.pk]))
    icerik = yanit.content
    assert icerik.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM
    metin_ = icerik.decode("utf-8-sig")
    assert "'=HYPERLINK" in metin_ and "'+90" in metin_ and "'@SUM" in metin_
    assert ';=HYPERLINK' not in metin_ and '"=HYPERLINK' not in metin_
    assert yanit["Content-Disposition"].startswith('attachment; filename="yanitlar-')
    assert IslemKaydi.objects.filter(eylem=Eylem.CSV_INDIRME, kullanici=sahip).exists()


# ---------- Katılım ve katılmama notu ----------


def test_katilim_ve_durum_isaretleme(client, tam_giris, sahip, metin):
    form = form_yap(metin, sahip, kayit_usulu="basvuru")
    y = yanit_yap(form, metin)
    tam_giris(sahip)
    client.post(reverse("panel:form_yanitlar", args=[form.pk]), {f"durum_{y.pk}": "kabul", f"katilim_{y.pk}": "katildi"})
    y.refresh_from_db()
    assert (y.durum, y.katilim) == (YanitDurumu.KABUL, Katilim.KATILDI)
    # Başka formun yanıtı bu formun ekranından değiştirilemez.
    baska = yanit_yap(form_yap(metin, baslik="Başka"), metin)
    client.post(reverse("panel:form_yanitlar", args=[form.pk]), {f"katilim_{baska.pk}": "katildi"})
    baska.refresh_from_db()
    assert baska.katilim == Katilim.BILINMIYOR


def test_ankette_durum_ilk_gelende_basvurdu_secilemez(yk, metin):
    anket = form_yap(metin, kayit_usulu="anket")
    y = yanit_yap(anket, metin)
    kurallar.isaretle(yk, anket, {y.pk: {"durum": "ret"}})
    y.refresh_from_db()
    assert y.durum == YanitDurumu.BASVURDU
    kayit = form_yap(metin, baslik="Kayıt")
    y2 = yanit_yap(kayit, metin, durum=YanitDurumu.KABUL)
    kurallar.isaretle(yk, kayit, {y2.pk: {"durum": "basvurdu"}})
    y2.refresh_from_db()
    assert y2.durum == YanitDurumu.KABUL


def test_katilmama_notu_yalnizca_eslesen_tekil_degerde_ve_csvye_cikmaz(client, tam_giris, sahip, metin):
    eski_form = form_yap(metin, baslik="Eski atölye", durum=FormDurumu.KAPALI)
    yanit_yap(eski_form, metin, eposta="gelmeyen@ornek.org", katilim=Katilim.KATILMADI)
    yanit_yap(eski_form, metin, eposta="gelen@ornek.org", katilim=Katilim.KATILDI)
    yeni = form_yap(metin, sahip, baslik="Yeni atölye")
    yanit_yap(yeni, metin, eposta="GELMEYEN@ornek.org")
    yanit_yap(yeni, metin, eposta="gelen@ornek.org")
    tam_giris(sahip)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[yeni.pk])).content.decode()
    assert sayfa.count("Daha önce 1 etkinliğe kayıt olup katılmadı") == 1
    csv_ = client.get(reverse("panel:form_yanitlar_csv", args=[yeni.pk])).content.decode("utf-8-sig")
    assert "katılmadı" not in csv_.lower().replace("katılım", "")
    # Herkese açık sayfa ve API'de yok.
    assert "kayıt olup katılmadı" not in client.get(reverse("kayit:form", args=[yeni.slug])).content.decode()
    tekilsiz = form_yap(metin, sahip, baslik="Tekilsiz", tekil_alan="")
    yanit_yap(tekilsiz, metin, eposta="gelmeyen@ornek.org")
    assert "kayıt olup katılmadı" not in client.get(reverse("panel:form_yanitlar", args=[tekilsiz.pk])).content.decode()


def test_ayni_kisinin_eski_yaniti_isaretlenir(client, tam_giris, sahip, form, metin):
    yanit_yap(form, metin, gonderim=timezone.now() - timedelta(hours=2))
    yanit_yap(form, metin)
    tam_giris(sahip)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[form.pk])).content.decode()
    assert sayfa.count("eski yanıt</span>") == 1


def test_uzun_soru_ve_cevap_inceleme_alani_icin_tam_metinle_gelir(client, tam_giris, sahip, metin):
    """Başlık ve hücreler ekranda kısaltılır (JS); tam metin sayfada bulunur ve inceleme alanında gösterilir."""
    uzun_soru = "Bu atölyeye katılmak istemenizin temel nedeni nedir ve sonrasında hangi projelerde kullanacaksınız?"
    alanlar = {"surum": 1, "alanlar": [
        {"id": "eposta", "tur": "eposta", "etiket": "E-posta", "zorunlu": True},
        {"id": "neden", "tur": "uzun_metin", "etiket": uzun_soru, "zorunlu": False},
    ]}
    form = form_yap(metin, sahip, alanlar=alanlar)
    uzun_cevap = "Türkçe metin sınıflandırma üzerine bir bitirme projesi yapıyorum. " * 5
    Yanit.objects.create(form=form, cevaplar={"eposta": "a@ornek.org", "neden": uzun_cevap}, tekil_deger="a@ornek.org", aydinlatma_surumu=metin)
    tam_giris(sahip)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[form.pk])).content.decode()
    assert "data-inceleme" in sayfa and 'data-yanit-tablosu' in sayfa and "yanit_inceleme.js" in sayfa
    assert f'data-incele-soru="1" title="{uzun_soru}">{uzun_soru}</button>' in sayfa
    assert uzun_cevap.strip() in sayfa  # hücrede tam metin; kısaltma yalnızca görünümde
    assert "{#" not in sayfa


def test_arama(client, tam_giris, sahip, form, metin):
    yanit_yap(form, metin, cevaplar={"ad": "Zeynep"}, eposta="z@ornek.org")
    yanit_yap(form, metin, eposta="baska@ornek.org")
    tam_giris(sahip)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[form.pk]), {"ara": "zeynep"}).content.decode()
    assert "Zeynep" in sayfa and "baska@ornek.org" not in sayfa


# ---------- Silme ----------


def test_tek_yanit_silme_yalnizca_yk_ve_kayitta_kimlik(client, tam_giris, sahip, yk, form, metin):
    y = yanit_yap(form, metin)
    a = adresler(form, y)
    tam_giris(sahip)
    assert client.post(a["sil"]).status_code == 403
    tam_giris(yk)
    client.post(a["sil"])
    assert not Yanit.objects.filter(pk=y.pk).exists()
    kayit = IslemKaydi.objects.get(eylem=Eylem.YANIT_SILME)
    assert kayit.nesne_id == str(y.pk) and "Ayşe" not in str(kayit.ayrinti) and "ornek@" not in str(kayit.ayrinti)



def test_tablo_ve_csv_yanit_numarasina_gore_siralanir(client, tam_giris, yk, form, metin):
    """2026-12-07 hatası: tablo gönderim saatine göre sıralanıyordu; numaralar 3 2 1 6 5 4 diye görünüyordu."""
    simdi = timezone.now()
    for i, ad in enumerate(["Birinci", "İkinci", "Üçüncü"]):
        # Sonra gelen yanıta daha erken bir gönderim saati (tanıtım verisindeki durum).
        yanit_yap(form, metin, eposta=f"k{i}@firat.edu.tr", cevaplar={"ad": ad}, gonderim=simdi - timedelta(hours=i))
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[form.pk])).content.decode()
    assert sayfa.index('data-satir="#1"') < sayfa.index('data-satir="#2"') < sayfa.index('data-satir="#3"')
    assert sayfa.index("Birinci") < sayfa.index("İkinci") < sayfa.index("Üçüncü")
    csv = client.get(reverse("panel:form_yanitlar_csv", args=[form.pk])).content.decode("utf-8-sig").splitlines()
    assert [satir.split(";")[0] for satir in csv[1:]] == ["1", "2", "3"]


def test_islem_kaydinda_silinen_yanit_numarasiyla_gorunur(client, tam_giris, yk, metin):
    """İşlem kaydı, silinen yanıtı veritabanı kimliğiyle değil, formdaki numarası ve formun adıyla gösterir."""
    baska = form_yap(metin, baslik="Başka form")
    for i in range(4):
        yanit_yap(baska, metin, eposta=f"b{i}@firat.edu.tr")
    form = form_yap(metin, baslik="Üyelik kaydı")
    yanit_yap(form, metin, eposta="a@firat.edu.tr")
    y = yanit_yap(form, metin, eposta="b@firat.edu.tr")
    tam_giris(yk)
    client.post(adresler(form, y)["sil"])
    assert IslemKaydi.objects.get(eylem=Eylem.YANIT_SILME).ayrinti == {"form": form.pk, "yanit_no": 2}
    sayfa = client.get(reverse("panel:islem_kaydi")).content.decode()
    assert "Yanıt #2 · Üyelik kaydı" in sayfa
    assert f"formlar.yanit #{y.pk}" not in sayfa and "yanit_no" not in sayfa


# ---------- Gece görevleri ----------


def test_gece_kapanisi_gecen_form_kapanir(metin):
    form = form_yap(metin)
    Form.objects.filter(pk=form.pk).update(kapanis=timezone.now() - timedelta(minutes=1))
    assert kurallar.suresi_dolan_formlari_kapat() == 1
    form.refresh_from_db()
    assert form.durum == FormDurumu.KAPALI


def test_gece_silinme_tarihi_gecen_yanitlar_silinir(metin):
    """Kabul ölçütü: silinme tarihi geçen yanıtlar gece görevinde silinir, form arşivlenir."""
    form = form_yap(metin, durum=FormDurumu.KAPALI)
    yanit_yap(form, metin)
    dursun = form_yap(metin, baslik="Süresi dolmamış")
    yanit_yap(dursun, metin)
    Form.objects.filter(pk=form.pk).update(silinme_tarihi=timezone.now() - timedelta(days=1))
    assert kurallar.suresi_dolan_yanitlari_sil() == 1
    form.refresh_from_db()
    assert form.durum == FormDurumu.ARSIV and not form.yanitlar.exists()
    assert dursun.yanitlar.count() == 1


def test_gece_kapanissiz_formda_her_yanit_kendi_suresiyle_silinir(metin):
    form = form_yap(metin, kapanis=None, saklama_gun=30)
    assert form.silinme_tarihi is None
    yanit_yap(form, metin, eposta="eski@ornek.org", gonderim=timezone.now() - timedelta(days=31))
    yanit_yap(form, metin, eposta="yeni@ornek.org")
    assert kurallar.suresi_dolan_yanitlari_sil() == 1
    assert list(form.yanitlar.values_list("tekil_deger", flat=True)) == ["yeni@ornek.org"]


def test_gece_gorevleri_komutu(metin):
    from io import StringIO

    from django.core.management import call_command

    cikti = StringIO()
    call_command("gece_gorevleri", stdout=cikti)
    assert "kapanan form" in cikti.getvalue() and "form_yaniti=" in cikti.getvalue()
