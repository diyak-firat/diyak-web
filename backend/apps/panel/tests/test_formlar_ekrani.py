"""Formlar ekranları: yetkisiz erişim, oluşturucu, onay kontrol listesi, paylaşım, yüklemeler (PANEL.md §5, §7, §8)."""

import io
import json
from datetime import timedelta

import pytest
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.panel.ozet import ozet_gonder
from apps.accounts.models import Rol
from apps.denetim.models import Eylem, IslemKaydi
from apps.duyurular import servisler as duyuru_servisi
from apps.duyurular.models import Etiket
from apps.formlar import sema
from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Yanit
from apps.onay import akis

pytestmark = pytest.mark.django_db
KAPANIS = timezone.now() + timedelta(days=20)


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def metin():
    return AydinlatmaMetni.objects.get(surum=1)


def form_yap(kullanici, metin, **ek):
    form = Form.objects.create(
        baslik=ek.pop("baslik", "Atölye kaydı"), kapanis=KAPANIS, aydinlatma_metni=metin, olusturan=kullanici, **ek
    )
    form.sahipler.add(kullanici)
    return form


@pytest.fixture
def taslak(editor, metin):
    return form_yap(editor, metin)


@pytest.fixture
def bekleyen(editor, taslak):
    return akis.onaya_gonder(editor, taslak)


@pytest.fixture
def acik(yk, bekleyen):
    return akis.onayla(yk, bekleyen)


def gonderi(metin, **ek):
    veri = {
        "baslik": "Atölye kaydı",
        "kayit_usulu": "ilk_gelen",
        "coklu_yanit": "on",
        "tekil_alan": "eposta",
        "aydinlatma_metni": metin.pk,
        "kapanis": (timezone.localtime() + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M"),
        "alanlar": json.dumps(sema.varsayilan_tanim()),
        "islem": "kaydet",
    }
    veri.update(ek)
    return veri


def resim() -> SimpleUploadedFile:
    tampon = io.BytesIO()
    Image.new("RGB", (1500, 900), (30, 40, 90)).save(tampon, format="PNG")
    return SimpleUploadedFile("gorsel.png", tampon.getvalue(), content_type="image/png")


def pdf(icerik=b"") -> SimpleUploadedFile:
    govde = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n" + icerik + b"\ntrailer << >>\n%%EOF\n"
    return SimpleUploadedFile("kosullar.pdf", govde, content_type="application/pdf")


def adresler(f):
    return {
        "liste": ("get", reverse("panel:formlar")),
        "yeni": ("get", reverse("panel:form_yeni")),
        "detay": ("get", reverse("panel:form", args=[f.pk])),
        "onaya_gonder": ("post", reverse("panel:form_onaya_gonder", args=[f.pk])),
        "onayla": ("post", reverse("panel:form_onayla", args=[f.pk])),
        "duzeltme": ("post", reverse("panel:form_duzeltme_iste", args=[f.pk])),
        "geri_cek": ("post", reverse("panel:form_geri_cek", args=[f.pk])),
        "kapat": ("post", reverse("panel:form_kapat", args=[f.pk])),
        "sil": ("post", reverse("panel:form_sil", args=[f.pk])),
        "karekod": ("get", reverse("panel:form_karekod", args=[f.pk, "png"])),
        "gorsel": ("post", reverse("panel:form_gorsel")),
        "ek_ekle": ("post", reverse("panel:form_ek_ekle", args=[f.pk])),
    }


# ---------- Yetkisiz erişim ----------


def test_giris_yapmamis_ve_dogrulanmamis(client, taslak, editor):
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres)["Location"].startswith(reverse("panel:giris")), ad
    client.force_login(editor)
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres)["Location"] == reverse("panel:kurulum"), ad
    assert Form.objects.get().durum == FormDurumu.TASLAK


@pytest.mark.parametrize("rol", [None, Rol.TEKNIK])
def test_rolsuz_ve_teknik_hicbir_ekrani_acamaz(client, kullanici_yap, tam_giris, taslak, rol):
    tam_giris(kullanici_yap(rol))
    for ad, (yontem, adres) in adresler(taslak).items():
        assert getattr(client, yontem)(adres).status_code == 403, ad
    assert Form.objects.get().durum == FormDurumu.TASLAK


def test_suresi_dolmus_editor_giremez(client, kullanici_yap, tam_giris, taslak):
    dun = timezone.localdate() - timedelta(days=1)
    tam_giris(kullanici_yap(Rol.EDITOR, baslangic=dun - timedelta(days=100), bitis=dun))
    assert client.get(reverse("panel:formlar")).status_code == 403
    assert client.post(reverse("panel:form", args=[taslak.pk]), {}).status_code == 403


def test_danisman_gorur_ama_degistiremez(client, kullanici_yap, tam_giris, metin, bekleyen):
    tam_giris(kullanici_yap(Rol.DANISMAN))
    a = adresler(bekleyen)
    assert client.get(a["liste"][1]).status_code == 200
    sayfa = client.get(a["detay"][1])
    assert sayfa.status_code == 200 and "Kontrol listesi" not in sayfa.content.decode()
    assert client.get(a["yeni"][1]).status_code == 403
    for ad in ("detay", "onayla", "duzeltme", "geri_cek", "kapat", "sil", "gorsel", "ek_ekle"):
        assert client.post(a[ad][1], gonderi(metin)).status_code == 403, ad
    assert Form.objects.get().durum == FormDurumu.ONAY_BEKLIYOR


def test_editor_onaylayamaz_ve_acik_formu_duzenleyemez(client, tam_giris, editor, metin, bekleyen, yk):
    tam_giris(editor)
    hepsi = {k: "on" for k in ("gerekli", "ozel_nitelikli", "aydinlatma", "saklama", "sahipler")}
    assert client.post(reverse("panel:form_onayla", args=[bekleyen.pk]), hepsi).status_code == 403
    akis.onayla(yk, bekleyen)
    assert client.post(reverse("panel:form", args=[bekleyen.pk]), gonderi(metin, baslik="Sessiz")).status_code == 403
    assert Form.objects.get().baslik == "Atölye kaydı"


# ---------- Oluşturucu ----------


def test_editor_form_olusturur_ve_onaya_gonderir(client, tam_giris, editor, yk, metin):
    tam_giris(editor)
    sayfa = client.get(reverse("panel:form_yeni"))
    assert sayfa.status_code == 200
    assert json.loads(sayfa.context["ayar"]["alanlar"].value()) == sema.varsayilan_tanim()
    veri = gonderi(metin, islem="onaya_gonder", tesekkur_mesaji="Üyelik kaydınızı yaptınız!",
                   tesekkur_baglantisi="https://chat.whatsapp.com/ORNEK")
    yanit = client.post(reverse("panel:form_yeni"), veri)
    form = Form.objects.get()
    assert yanit["Location"] == reverse("panel:form", args=[form.pk])
    assert form.durum == FormDurumu.ONAY_BEKLIYOR and list(form.sahipler.all()) == [editor]
    assert form.tesekkur_mesaji == "Üyelik kaydınızı yaptınız!" and form.coklu_yanit
    assert mail.outbox == []
    ozet_gonder()
    assert [m.to for m in mail.outbox] == [[yk.email]]


def test_taslak_kaydedince_ikinci_adimda_acilir(client, tam_giris, editor, metin, taslak):
    tam_giris(editor)
    yanit = client.post(reverse("panel:form", args=[taslak.pk]), gonderi(metin, sahipler=[editor.pk]))
    assert yanit["Location"] == reverse("panel:form", args=[taslak.pk]) + "#sekme-ayarlar"
    sayfa = client.get(reverse("panel:form", args=[taslak.pk])).content.decode()
    assert "Taslak olarak kaydet" in sayfa and "Onaya gönder" in sayfa and "Devam: Ayarlar" in sayfa


def test_semaya_uymayan_sorular_kaydedilmez(client, tam_giris, editor, metin):
    tam_giris(editor)
    bozuk = {"surum": 1, "alanlar": [{"id": "q1", "tur": "dosya", "etiket": "CV", "zorunlu": True}]}
    yanit = client.post(reverse("panel:form_yeni"), gonderi(metin, alanlar=json.dumps(bozuk), tekil_alan=""))
    assert yanit.status_code == 200 and "alan türü geçersiz" in yanit.content.decode()
    yanit = client.post(reverse("panel:form_yeni"), gonderi(metin, alanlar="{bozuk"))
    assert yanit.status_code == 200 and "Sorular okunamadı" in yanit.content.decode()
    yanit = client.post(reverse("panel:form_yeni"), gonderi(metin, tesekkur_baglantisi="http://ornek.org"))
    assert yanit.status_code == 200 and not Form.objects.exists()


def test_duyurudan_kayit_formu_ekle(client, tam_giris, editor):
    d = duyuru_servisi.kaydet_duyuru(
        editor, {"baslik": "NLP atölyesi", "etiket": Etiket.ETKINLIK, "ozet": "ö", "govde": "<p>x</p>"},
        etkinlik_bilgisi={"baslangic": timezone.now() + timedelta(days=5), "yer": "[Salon]"},
    )
    tam_giris(editor)
    sayfa = client.get(reverse("panel:duyuru", args=[d.pk])).content.decode()
    assert "Kayıt formu ekle" in sayfa and f"?duyuru={d.pk}" in sayfa
    ayar = client.get(reverse("panel:form_yeni"), {"duyuru": d.pk}).context["ayar"]
    assert ayar["etkinlik"].value() == d.etkinlik_id and ayar["baslik"].value() == "NLP atölyesi kaydı"


def test_onay_kontrol_listesi_tam_olmali(client, tam_giris, yk, bekleyen):
    tam_giris(yk)
    assert [r["baslik"] for r in client.get(reverse("panel:ana")).context["onay_satirlari"]] == [bekleyen.baslik]
    adres = reverse("panel:form_onayla", args=[bekleyen.pk])
    client.post(adres, {"gerekli": "on", "ozel_nitelikli": "on"})
    bekleyen.refresh_from_db()
    assert bekleyen.durum == FormDurumu.ONAY_BEKLIYOR
    client.post(adres, {k: "on" for k in ("gerekli", "ozel_nitelikli", "aydinlatma", "saklama", "sahipler")})
    bekleyen.refresh_from_db()
    assert bekleyen.durum == FormDurumu.ACIK and bekleyen.onaylayan == yk


def test_hazirlayan_geri_cekip_duzenler_okunmamis_hal_onaylanmaz(client, tam_giris, editor, yk, metin, bekleyen):
    """Editör yanlışlıkla gönderdiyse geri çeker; YK okurken içerik değiştiyse eski sayfadan onay verilemez."""
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form", args=[bekleyen.pk]))
    okunan = sayfa.context["surum"]
    assert f'name="surum" value="{okunan}"' in sayfa.content.decode()
    tam_giris(editor)
    sayfa = client.get(reverse("panel:form", args=[bekleyen.pk])).content.decode()
    assert "Geri çek ve düzenle" in sayfa.split("Ziyaretçinin göreceği form")[0]  # düğme sayfanın başında
    client.post(reverse("panel:form_geri_cek", args=[bekleyen.pk]))
    client.post(reverse("panel:form", args=[bekleyen.pk]), gonderi(metin, baslik="Düzeltilmiş başlık", islem="onaya_gonder", sahipler=[editor.pk]))
    bekleyen.refresh_from_db()
    assert bekleyen.durum == FormDurumu.ONAY_BEKLIYOR and bekleyen.baslik == "Düzeltilmiş başlık"
    tam_giris(yk)
    hepsi = {k: "on" for k in ("gerekli", "ozel_nitelikli", "aydinlatma", "saklama", "sahipler")}
    yanit = client.post(reverse("panel:form_onayla", args=[bekleyen.pk]), {**hepsi, "surum": okunan}, follow=True)
    assert "siz okurken geri çekildi veya değiştirildi" in yanit.content.decode()
    bekleyen.refresh_from_db()
    assert bekleyen.durum == FormDurumu.ONAY_BEKLIYOR  # okunmamış hal onaylanmadı
    client.post(reverse("panel:form_onayla", args=[bekleyen.pk]), {**hepsi, "surum": yanit.context["surum"]})
    bekleyen.refresh_from_db()
    assert bekleyen.durum == FormDurumu.ACIK


def test_yk_acik_formu_duzenler_ve_kayda_gecer(client, tam_giris, yk, metin, acik):
    tam_giris(yk)
    client.post(reverse("panel:form", args=[acik.pk]), gonderi(metin, baslik="Atölye kaydı (güncel)", sahipler=[yk.pk]))
    acik.refresh_from_db()
    assert acik.baslik == "Atölye kaydı (güncel)" and acik.durum == FormDurumu.ACIK
    assert IslemKaydi.objects.filter(eylem=Eylem.YAYIMLAMA, nesne_turu="formlar.form").exists()


def test_yanit_gelince_soru_silinemez(client, tam_giris, yk, metin, acik):
    Yanit.objects.create(form=acik, cevaplar={}, aydinlatma_surumu=metin)
    tam_giris(yk)
    eksik = sema.varsayilan_tanim()
    eksik["alanlar"] = [a for a in eksik["alanlar"] if a["id"] != "bolum"]
    yanit = client.post(reverse("panel:form", args=[acik.pk]), gonderi(metin, alanlar=json.dumps(eksik), sahipler=[yk.pk]))
    assert "silinemez" in yanit.content.decode()
    assert sema.alan_bul(Form.objects.get().alanlar, "bolum")
    assert yanit.context["olusturucu"]["kilitli"] == ["ad", "soyad", "eposta", "bolum", "sinif"]


def test_kapatma_ve_silme(client, tam_giris, editor, kullanici_yap, metin, acik):
    baska = kullanici_yap(Rol.EDITOR)
    tam_giris(baska)
    assert client.post(reverse("panel:form_kapat", args=[acik.pk])).status_code == 403
    tam_giris(editor)  # form sahibi
    client.post(reverse("panel:form_kapat", args=[acik.pk]))
    acik.refresh_from_db()
    assert acik.durum == FormDurumu.KAPALI
    assert client.post(reverse("panel:form_sil", args=[acik.pk])).status_code == 403  # açılmış form silinmez
    taslak = form_yap(editor, metin, baslik="Taslak")
    tam_giris(baska)
    assert client.post(reverse("panel:form_sil", args=[taslak.pk])).status_code == 403
    tam_giris(editor)
    client.post(reverse("panel:form_sil", args=[taslak.pk]))
    assert not Form.objects.filter(pk=taslak.pk).exists()


# ---------- Paylaşım ----------


@pytest.mark.parametrize("bicim, tur", [("png", "image/png"), ("svg", "image/svg+xml")])
def test_karekod(client, tam_giris, editor, settings, taslak, bicim, tur):
    settings.KAYIT_ADRESI = "https://ornek.org"
    tam_giris(editor)
    yanit = client.get(reverse("panel:form_karekod", args=[taslak.pk, bicim]))
    assert yanit["Content-Type"] == tur and yanit["X-Content-Type-Options"] == "nosniff"
    assert yanit["Content-Disposition"] == f'attachment; filename="karekod-{taslak.slug}.{bicim}"'
    assert client.get(reverse("panel:form_karekod", args=[taslak.pk, "pdf"])).status_code == 404
    sayfa = client.get(reverse("panel:form", args=[taslak.pk])).content.decode()
    assert f"https://ornek.org/kayit/{taslak.slug}/" in sayfa and 'aria-label="Bağlantıyı kopyala"' in sayfa


# ---------- Yüklemeler ----------


def test_soru_gorseli_yeniden_kodlanir(client, tam_giris, editor):
    tam_giris(editor)
    yanit = client.post(reverse("panel:form_gorsel"), {"dosya": resim()})
    yol = yanit.json()["gorsel"]
    assert sema.GORSEL_DESENI.match(yol)
    yanit = client.post(reverse("panel:form_gorsel"), {"dosya": SimpleUploadedFile("x.png", b"<script>", content_type="image/png")})
    assert yanit.status_code == 400 and "geçerli bir görsel" in yanit.json()["hata"]


def test_kapak_gorseli(client, tam_giris, editor, metin, taslak):
    tam_giris(editor)
    client.post(reverse("panel:form", args=[taslak.pk]), {**gonderi(metin, sahipler=[editor.pk]), "kapak": resim()})
    taslak.refresh_from_db()
    assert taslak.kapak_gorseli.name.endswith(".jpg")
    with Image.open(taslak.kapak_gorseli) as g:
        assert g.format == "JPEG" and g.width == 1500


def test_pdf_ekleri(client, tam_giris, editor, taslak):
    tam_giris(editor)
    adres = reverse("panel:form_ek_ekle", args=[taslak.pk])
    client.post(adres, {"ad": "Katılım koşulları", "dosya": pdf()})
    assert taslak.ekler.get().dosya.name.endswith(".pdf")
    client.post(adres, {"ad": "Sahte", "dosya": SimpleUploadedFile("x.pdf", b"MZ\x90\x00", content_type="application/pdf")})
    client.post(adres, {"ad": "Betikli", "dosya": pdf(b"/OpenAction << /S /JavaScript /JS (app.alert(1)) >>")})
    assert taslak.ekler.count() == 1
    ek = taslak.ekler.get()
    # Onay sorusuna bağlı PDF kaldırılamaz; önce sorudan ayrılır.
    taslak.alanlar["alanlar"].append({"id": "kural", "tur": "onay", "etiket": "Kuralları okudum", "zorunlu": True, "ek": ek.pk})
    taslak.save()
    sayfa = client.get(reverse("panel:form", args=[taslak.pk]))
    adres = reverse("panel:form_ek_indir", args=[taslak.pk, ek.pk])
    assert {"id": ek.pk, "ad": "Katılım koşulları", "adres": adres} in sayfa.context["olusturucu"]["ekler"]
    indir = client.get(adres)
    # İndirme olarak ve görünen adıyla (Türkçe harfler RFC 5987 ile kodlanır).
    assert indir["Content-Disposition"].startswith("attachment") and "Kat%C4%B1l%C4%B1m%20ko%C5%9Fullar%C4%B1.pdf" in indir["Content-Disposition"]
    assert indir["Content-Type"] == "application/pdf" and indir["X-Content-Type-Options"] == "nosniff"
    yanit = client.post(reverse("panel:form_ek_sil", args=[taslak.pk, ek.pk]), follow=True)
    assert "sorusuna bağlı" in yanit.content.decode() and taslak.ekler.exists()
    taslak.alanlar["alanlar"].pop()
    taslak.save()
    client.post(reverse("panel:form_ek_sil", args=[taslak.pk, ek.pk]))
    assert not taslak.ekler.exists()


def test_pdf_ekleri_json_ile(client, tam_giris, editor, taslak):
    """Oluşturucu PDF'leri sayfadan ayrılmadan yükler ve kaldırır."""
    tam_giris(editor)
    json_basligi = {"HTTP_ACCEPT": "application/json"}
    yanit = client.post(reverse("panel:form_ek_ekle", args=[taslak.pk]), {"ad": "Kurallar", "dosya": pdf()}, **json_basligi)
    ek = yanit.json()
    assert ek["ad"] == "Kurallar" and ek["adres"] == reverse("panel:form_ek_indir", args=[taslak.pk, ek["id"]])
    yanit = client.post(reverse("panel:form_ek_ekle", args=[taslak.pk]), {"ad": "Sahte", "dosya": SimpleUploadedFile("x.pdf", b"MZ", content_type="application/pdf")}, **json_basligi)
    assert yanit.status_code == 400 and yanit.json()["hata"] == "Dosya PDF değil."
    yanit = client.post(reverse("panel:form_ek_sil", args=[taslak.pk, ek["id"]]), **json_basligi)
    assert yanit.json() == {"tamam": True} and not taslak.ekler.exists()


def test_onizlemede_pdf_bagli_onay_ve_istege_bagli_riza(client, tam_giris, editor, yk, metin, taslak):
    from django.core.files.base import ContentFile

    from apps.formlar.models import FormEki

    ek = FormEki.objects.create(form=taslak, ad="Kurallar", dosya=ContentFile(b"%PDF-1.4\n%%EOF", name="k.pdf"))
    taslak.alanlar["alanlar"].append({"id": "kural", "tur": "onay", "etiket": "Kuralları okudum, kabul ediyorum", "zorunlu": True, "ek": ek.pk})
    taslak.acik_riza_gerekli, taslak.acik_riza_metni = True, "Fotoğrafımın paylaşılmasına izin veriyorum."
    taslak.kayit_usulu = "anket"
    taslak.save()
    akis.onaya_gonder(editor, taslak)
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form", args=[taslak.pk])).content.decode()
    assert "Kuralları okudum, kabul ediyorum (<a" in sayfa and "Kurallar, PDF</a>)" in sayfa
    assert "(isteğe bağlı)" in sayfa and ">Gönder</button>" in sayfa
    assert "Metnin resmî kaynağı" in sayfa and "acikriza.firat.edu.tr" in sayfa
    assert "Kurallar (PDF)" not in sayfa  # soruya bağlı ek başta ayrıca listelenmez


# ---------- Site API'si: duyurunun altındaki düğme ----------


def test_api_kayit_dugmesi(client, editor, yk, metin):
    d = duyuru_servisi.kaydet_duyuru(
        editor, {"baslik": "NLP atölyesi", "etiket": Etiket.ETKINLIK, "ozet": "ö", "govde": "<p>x</p>"},
        etkinlik_bilgisi={"baslangic": timezone.now() + timedelta(days=5), "yer": "[Salon]"},
    )
    akis.onayla(yk, akis.onaya_gonder(editor, d))
    form = form_yap(editor, metin, etkinlik=d.etkinlik, kontenjan=1)
    kayit = lambda: client.get("/api/duyurular/").json()[0]["etkinlik"]["kayit"]  # noqa: E731
    assert kayit() is None  # taslak form sitede görünmez
    akis.onayla(yk, akis.onaya_gonder(editor, form))
    assert kayit()["dugme"] == "Kayıt ol" and kayit()["adres"].endswith(f"/kayit/{form.slug}/")
    Yanit.objects.create(form=form, cevaplar={}, tekil_deger="a@ornek.org", aydinlatma_surumu=metin, durum="kabul")
    assert kayit()["dugme"] == "Yedek listeye kaydol" and kayit()["yedek_liste"] is True
    Form.objects.filter(pk=form.pk).update(kayit_usulu="basvuru")
    assert kayit()["dugme"] == "Başvur"
    Form.objects.filter(pk=form.pk).update(kayit_usulu="anket")
    assert kayit() is None  # anket sitede "Kayıt ol" düğmesi çıkarmaz
    Form.objects.filter(pk=form.pk).update(durum=FormDurumu.KAPALI)
    assert kayit() is None


def test_ana_ekranda_acik_formlar_doluluk_ve_son_yedi_gun(client, kullanici_yap, tam_giris):
    """PANEL.md §5: açık formlar, kontenjan doluluğu ve son 7 günün yanıt sayısı; yalnızca sayılar."""
    from datetime import timedelta

    from django.utils import timezone

    from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Yanit

    yk = kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk-ana@ornek.org")
    metin = AydinlatmaMetni.objects.create(baslik="A", metin="m", surum=99, yururluk_tarihi=timezone.localdate(), saklama_gun=30)
    acik = Form.objects.create(baslik="Atölye kaydı", durum=FormDurumu.ACIK, kontenjan=4, aydinlatma_metni=metin, saklama_gun=30)
    Form.objects.create(baslik="Taslak form", aydinlatma_metni=metin, saklama_gun=30)
    simdi = timezone.now()
    for i, (durum, gun) in enumerate([("kabul", 1), ("kabul", 2), ("yedek", 3), ("ret", 1), ("kabul", 10)]):
        Yanit.objects.create(form=acik, cevaplar={"ad": f"Kişi {i}"}, aydinlatma_surumu=metin, durum=durum,
                             gonderim=simdi - timedelta(days=gun))
    tam_giris(yk)
    satirlar = client.get(reverse("panel:ana")).context["acik_formlar"]
    assert [r["form"].baslik for r in satirlar] == ["Atölye kaydı"]
    r = satirlar[0]
    assert (r["form"].yanit_sayisi, r["dolu"], r["yuzde"], r["son_yedi_gun"], r["yanit_gorebilir"]) == (5, 3, 75, 4, True)
    assert reverse("panel:form_yanitlar", args=[acik.pk]) in client.get(reverse("panel:ana")).content.decode()
    sayfa = client.get(reverse("panel:ana")).content.decode()
    assert "Kişi 0" not in sayfa  # kişisel veri yok


def test_ana_ekranda_acik_formlar_yetkiye_gore(client, kullanici_yap, tam_giris):
    from django.utils import timezone

    from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu

    metin = AydinlatmaMetni.objects.create(baslik="A", metin="m", surum=98, yururluk_tarihi=timezone.localdate(), saklama_gun=30)
    Form.objects.create(baslik="Anket", durum=FormDurumu.ACIK, aydinlatma_metni=metin, saklama_gun=30)
    tam_giris(kullanici_yap(Rol.EDITOR, email="ed-ana@ornek.org"))
    r = client.get(reverse("panel:ana")).context["acik_formlar"][0]
    assert r["yanit_gorebilir"] is False and r["dolu"] is None  # sahibi değil; kontenjansız
    tam_giris(kullanici_yap(Rol.TEKNIK, email="tek-ana@ornek.org"))
    assert client.get(reverse("panel:ana")).context["acik_formlar"] is None


def test_yanit_numarasi_her_formda_birden_baslar(client, kullanici_yap, tam_giris):
    """2026-11-29 hatası: yanıt numarası genel kimlikti; ikinci form #4'ten başlıyordu."""
    from apps.formlar.models import AydinlatmaMetni, Form, FormDurumu, Yanit

    yk = kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk-no@ornek.org")
    metin = AydinlatmaMetni.objects.get(surum=1)
    birinci = Form.objects.create(baslik="Birinci", durum=FormDurumu.ACIK, aydinlatma_metni=metin, saklama_gun=30)
    ikinci = Form.objects.create(baslik="İkinci", durum=FormDurumu.ACIK, aydinlatma_metni=metin, saklama_gun=30)
    for _ in range(3):
        Yanit.objects.create(form=birinci, cevaplar={}, aydinlatma_surumu=metin)
    y1 = Yanit.objects.create(form=ikinci, cevaplar={}, aydinlatma_surumu=metin)
    y2 = Yanit.objects.create(form=ikinci, cevaplar={}, aydinlatma_surumu=metin)
    assert (y1.sira, y2.sira) == (1, 2)
    tam_giris(yk)
    sayfa = client.get(reverse("panel:form_yanitlar", args=[ikinci.pk])).content.decode()
    assert "#1" in sayfa and "#2" in sayfa and f"#{y1.pk}<" not in sayfa
    csv = client.get(reverse("panel:form_yanitlar_csv", args=[ikinci.pk])).content.decode("utf-8-sig").splitlines()
    assert [satir.split(";")[0] for satir in csv[1:]] == ["1", "2"]
    # Aradan bir yanıt silinince diğer numaralar kaymaz; yeni yanıt en büyük numaranın ardından gelir.
    y1.delete()
    assert Yanit.objects.create(form=ikinci, cevaplar={}, aydinlatma_surumu=metin).sira == 3
