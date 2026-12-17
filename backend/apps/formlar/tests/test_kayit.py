"""Formun doldurulan sayfası (herkese açık): görünürlük, gönderim, kontenjan, spam, hatırlama, e-posta."""

import time
from datetime import timedelta

import pytest
from django.core import mail, signing
from django.core.files.base import ContentFile
from django.urls import reverse
from django.utils import timezone

from apps.formlar import kayit
from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, FormEki, Yanit, YanitDurumu

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def temiz_onbellek(settings, tmp_path):
    from django.core.cache import cache

    cache.clear()
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def metin():
    return AydinlatmaMetni.objects.get(surum=1)


def form_yap(metin, **ek):
    ek.setdefault("durum", FormDurumu.ACIK)
    ek.setdefault("kapanis", timezone.now() + timedelta(days=5))
    return Form.objects.create(baslik=ek.pop("baslik", "Atölye kaydı"), aydinlatma_metni=metin, **ek)


def imza(saniye_once=10):
    return signing.dumps(str(time.time() - saniye_once), salt=kayit.CEREZ_TUZU)


def gonderi(**ek):
    veri = {
        "ad": "Ayşe", "soyad": "Yılmaz", "eposta": "ornek@firat.edu.tr", "aydinlatma_onayi": "on",
        kayit.ZAMAN_ALANI: imza(),
    }
    veri.update(ek)
    return veri


def adres(form):
    return reverse("kayit:form", args=[form.slug])


# ---------- Görünürlük ----------


@pytest.mark.parametrize("durum", [FormDurumu.TASLAK, FormDurumu.ONAY_BEKLIYOR, FormDurumu.ARSIV])
def test_onaylanmamis_form_gorunmez(client, metin, durum):
    form = form_yap(metin, durum=durum)
    assert client.get(adres(form)).status_code == 404
    assert client.post(adres(form), gonderi()).status_code == 404
    assert not Yanit.objects.exists()


def test_acik_form_giris_gerektirmez(client, metin):
    sayfa = client.get(adres(form_yap(metin)))
    icerik = sayfa.content.decode()
    assert sayfa.status_code == 200 and "Kayıt ol" in icerik
    assert "Aydınlatma metnini" in icerik and "acikriza.firat.edu.tr" in icerik
    assert "Sağlık Kültür ve Spor Daire Başkanlığı" in icerik  # Tüzük 9/7


def test_head_istegi_kabul_edilir_ve_hicbir_sey_degistirmez(client, metin):
    # İzleme servisi (UptimeRobot) düz HTTP denetiminde HEAD gönderir.
    form = form_yap(metin)
    sayfa = client.head(adres(form))
    assert sayfa.status_code == 200
    assert not Yanit.objects.exists()
    assert client.head(adres(form_yap(metin, durum=FormDurumu.TASLAK, baslik="Taslak"))).status_code == 404


def test_desteklenmeyen_yontem_reddedilir(client, metin):
    assert client.put(adres(form_yap(metin))).status_code == 405


def test_kapali_ve_acilmamis_form(client, metin):
    kapali = form_yap(metin, durum=FormDurumu.KAPALI)
    assert "Kayıtlar kapandı" in client.get(adres(kapali)).content.decode()
    client.post(adres(kapali), gonderi())
    gecmis = form_yap(metin, kapanis=timezone.now() - timedelta(minutes=1), baslik="Geçmiş")
    assert "Kayıtlar kapandı" in client.get(adres(gecmis)).content.decode()
    gelecek = form_yap(metin, acilis=timezone.now() + timedelta(days=1), baslik="Gelecek")
    assert "henüz açılmadı" in client.get(adres(gelecek)).content.decode()
    client.post(adres(gelecek), gonderi())
    assert not Yanit.objects.exists()


# ---------- Gönderim ----------


def test_gecerli_gonderim_kaydedilir_ve_tarayici_hatirlanir(client, metin):
    form = form_yap(metin, coklu_yanit=False, tesekkur_mesaji="Üyelik kaydınızı yaptınız!",
                    tesekkur_baglantisi="https://chat.whatsapp.com/ORNEK")
    yanit = client.post(adres(form), gonderi())
    assert yanit["Location"] == reverse("kayit:tamam", args=[form.slug])
    y = Yanit.objects.get()
    assert y.durum == YanitDurumu.KABUL and y.tekil_deger == "ornek@firat.edu.tr"
    assert y.aydinlatma_surumu == metin and y.cevaplar["ad"] == "Ayşe"
    tamam = client.get(yanit["Location"]).content.decode()
    assert "Üyelik kaydınızı yaptınız!" in tamam and "https://chat.whatsapp.com/ORNEK" in tamam
    assert 'aria-label="Bağlantıyı kopyala"' in tamam
    # Tek yanıtlı form: aynı tarayıcı yeniden gelince form yerine aynı pencere.
    tekrar = client.get(adres(form)).content.decode()
    assert "daha önce doldurdunuz" in tekrar and "https://chat.whatsapp.com/ORNEK" in tekrar and "<form" not in tekrar


def test_tamam_sayfasi_cerezsiz_forma_doner(client, metin):
    form = form_yap(metin)
    assert client.get(reverse("kayit:tamam", args=[form.slug]))["Location"] == adres(form)


def test_birden_cok_yanit_kabul_eden_formda_yeniden_gonderilir(client, metin):
    form = form_yap(metin)
    client.post(adres(form), gonderi())
    sayfa = client.get(adres(form)).content.decode()
    assert "<form" in sayfa  # form yeniden açılır
    assert "Başka bir yanıt gönder" in client.get(reverse("kayit:tamam", args=[form.slug])).content.decode()
    client.post(adres(form), gonderi(soyad="Yılmaz-Düzeltilmiş"))
    assert Yanit.objects.filter(form=form).count() == 2


def test_tek_yanitli_formda_ayni_kisi_reddedilir(client, metin):
    form = form_yap(metin, coklu_yanit=False)
    client.post(adres(form), gonderi())
    client.cookies.clear()  # başka tarayıcıdan
    yanit = client.post(adres(form), gonderi(eposta="ORNEK@firat.edu.tr"))
    assert yanit.status_code == 400 and "Bu e-posta ile zaten kayıt olunmuş." in yanit.content.decode()
    assert Yanit.objects.count() == 1


def test_hatali_gonderim_degerleri_korur_ve_kacislar(client, metin):
    form = form_yap(metin)
    yanit = client.post(adres(form), gonderi(eposta="gecersiz", ad='<script>alert(1)</script>', aydinlatma_onayi=""))
    icerik = yanit.content.decode()
    assert yanit.status_code == 400 and not Yanit.objects.exists()
    assert "<script>alert(1)</script>" not in icerik and "&lt;script&gt;" in icerik
    assert "aydınlatma metnini okuduğunuzu onaylayın" in icerik
    assert 'id="hata-ozeti"' in icerik


def test_acik_riza_istege_bagli_ve_kaydedilir(client, metin):
    form = form_yap(metin, acik_riza_gerekli=True, acik_riza_metni="Fotoğrafımın paylaşılmasına izin veriyorum.")
    assert "(isteğe bağlı)" in client.get(adres(form)).content.decode()
    client.post(adres(form), gonderi())
    client.post(adres(form), gonderi(eposta="b@ornek.org", acik_riza="on"))
    assert list(Yanit.objects.order_by("pk").values_list("acik_riza", flat=True)) == [False, True]


# ---------- Kontenjan (K-30, K-33) ----------


def test_kontenjan_dolunca_yedek_ayni_kisi_tek_sayilir(client, metin):
    form = form_yap(metin, kontenjan=1)
    client.post(adres(form), gonderi())
    client.post(adres(form), gonderi(soyad="Düzeltme"))  # aynı kişi yeniden: yeri korunur
    assert "Kontenjan doldu" in client.get(adres(form)).content.decode()
    client.post(adres(form), gonderi(eposta="baska@ornek.org"))
    durumlar = list(Yanit.objects.order_by("pk").values_list("durum", flat=True))
    assert durumlar == [YanitDurumu.KABUL, YanitDurumu.KABUL, YanitDurumu.YEDEK]
    assert "yedek listedesiniz" in client.get(reverse("kayit:tamam", args=[form.slug])).content.decode()


def test_basvuru_ve_anket_durumu(client, metin):
    for tur, dugme in [("basvuru", "Başvur"), ("anket", "Gönder")]:
        form = form_yap(metin, kayit_usulu=tur, baslik=tur, kontenjan=None)
        assert f">{dugme}</button>" in client.get(adres(form)).content.decode()
        client.post(adres(form), gonderi())
        assert Yanit.objects.filter(form=form).get().durum == YanitDurumu.BASVURDU


# ---------- Spam koruması ----------


def test_tuzak_alani_dolduran_bot_kaydedilmez(client, metin):
    form = form_yap(metin)
    yanit = client.post(adres(form), gonderi(**{kayit.TUZAK_ALANI: "http://spam.example"}))
    assert yanit.status_code == 200 and not Yanit.objects.exists()


@pytest.mark.parametrize("zaman", [lambda: imza(saniye_once=0), lambda: "bozuk", lambda: ""])
def test_cok_hizli_veya_imzasiz_gonderim_kaydedilmez(client, metin, zaman):
    form = form_yap(metin)
    client.post(adres(form), gonderi(**{kayit.ZAMAN_ALANI: zaman()}))
    assert not Yanit.objects.exists()


def test_ip_ve_form_basina_sinir(client, metin, settings):
    settings.KAYIT_IP_SINIRI = 2
    form, diger = form_yap(metin), form_yap(metin, baslik="Diğer form")
    for i in range(2):
        client.post(adres(form), gonderi(eposta=f"k{i}@ornek.org"))
    yanit = client.post(adres(form), gonderi(eposta="k3@ornek.org"))
    assert yanit.status_code == 400 and "çok fazla gönderim" in yanit.content.decode()
    assert Yanit.objects.filter(form=form).count() == 2
    client.post(adres(diger), gonderi())  # sınır form başına: başka form etkilenmez
    assert Yanit.objects.filter(form=diger).count() == 1


def test_vekil_arkasinda_ziyaretci_ip_si_basliktan_okunur(client, metin, settings):
    """Canlıda REMOTE_ADDR herkes için Caddy'dir; sınır Caddy'nin yazdığı X-Real-IP'ye göre uygulanır."""
    settings.KAYIT_IP_SINIRI = 1
    settings.ISTEMCI_IP_BASLIGI = "HTTP_X_REAL_IP"
    form = form_yap(metin)
    vekil = {"REMOTE_ADDR": "172.18.0.5"}
    client.post(adres(form), gonderi(eposta="a@ornek.org"), HTTP_X_REAL_IP="198.51.100.1", **vekil)
    client.post(adres(form), gonderi(eposta="b@ornek.org"), HTTP_X_REAL_IP="198.51.100.2", **vekil)
    assert Yanit.objects.filter(form=form).count() == 2  # aynı vekil, farklı ziyaretçi: ikisi de geçer
    yanit = client.post(adres(form), gonderi(eposta="c@ornek.org"), HTTP_X_REAL_IP="198.51.100.1", **vekil)
    assert yanit.status_code == 400 and Yanit.objects.filter(form=form).count() == 2


def test_ip_basligi_yerelde_kullanilmaz(rf, settings):
    """Yerelde (başlık ayarı boş) istemcinin gönderdiği X-Real-IP sınırı atlatmaya yaramaz."""
    settings.ISTEMCI_IP_BASLIGI = ""
    istek = rf.get("/", REMOTE_ADDR="192.0.2.9", HTTP_X_REAL_IP="198.51.100.1")
    assert kayit.istemci_ip(istek) == "192.0.2.9"


def test_uretimde_ip_basligi_x_real_ip():
    from config.settings import production

    assert production.ISTEMCI_IP_BASLIGI == "HTTP_X_REAL_IP"


def test_varsayilan_sinir_kampus_agina_yeter(settings):
    """Kampüste çok kişi aynı IP'yi paylaşır; sınır form açıldığındaki yoğunluğu kaldırmalı."""
    assert settings.KAYIT_IP_SINIRI >= 300 and settings.KAYIT_IP_PENCERESI <= 600


def test_sayac_calismazsa_kayit_yine_alinir(client, metin, monkeypatch):
    def bozuk(*a, **k):
        raise ConnectionError("valkey yok")

    monkeypatch.setattr(kayit.cache, "incr", bozuk)
    client.post(adres(form_yap(metin)), gonderi())
    assert Yanit.objects.count() == 1


def test_ip_veritabanina_yazilmaz(client, metin):
    client.post(adres(form_yap(metin)), gonderi(), REMOTE_ADDR="203.0.113.7")
    y = Yanit.objects.get()
    assert "203.0.113.7" not in str(y.cevaplar) and "203.0.113.7" not in str(vars(y))


# ---------- E-posta ve belgeler ----------


def test_gonderene_eposta_gitmez(client, metin):
    """Form doldurulunca otomatik e-posta gönderilmez (kullanıcı kararı, 2026-11-29)."""
    client.post(adres(form_yap(metin)), gonderi())
    assert Yanit.objects.count() == 1 and not mail.outbox


def test_pdf_herkese_acik_formda_indirilir(client, metin):
    form = form_yap(metin)
    ek = FormEki.objects.create(form=form, ad="Katılım koşulları", dosya=ContentFile(b"%PDF-1.4\n%%EOF", name="k.pdf"))
    yanit = client.get(reverse("kayit:ek", args=[form.slug, ek.pk]))
    assert yanit["Content-Disposition"].startswith("attachment") and yanit["Content-Type"] == "application/pdf"
    taslak = form_yap(metin, durum=FormDurumu.TASLAK, baslik="Taslak")
    ek2 = FormEki.objects.create(form=taslak, ad="Gizli", dosya=ContentFile(b"%PDF-1.4\n%%EOF", name="g.pdf"))
    assert client.get(reverse("kayit:ek", args=[taslak.slug, ek2.pk])).status_code == 404
    assert client.get(reverse("kayit:ek", args=[form.slug, ek2.pk])).status_code == 404  # başka formun eki
