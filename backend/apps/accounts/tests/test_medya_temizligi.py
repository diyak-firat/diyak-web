"""Kullanılmayan yüklenmiş dosyaların silinmesi (apps/medya_temizligi.py, gece görevi)."""

import os
import time
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps import medya_temizligi
from apps.blog.models import Yazi
from apps.duyurular.models import Duyuru
from apps.formlar.models import AydinlatmaMetni, Form

pytestmark = pytest.mark.django_db

ESKI = time.time() - 30 * 86400
A, B, C = "a" * 32, "b" * 32, "c" * 32  # yüklenen dosya adları (temizleme kuralına uyar)


@pytest.fixture
def medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path

    def dosya(ad: str, eski: bool = True):
        yol = tmp_path / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(b"deneme")
        if eski:
            os.utime(yol, (ESKI, ESKI))
        return yol

    dosya.kok = tmp_path
    return dosya


def test_kayitta_gecen_dosyalar_kalir_gecmeyenler_silinir(medya):
    metindeki = medya(f"duyurular/gorseller/{A}.jpg")
    pdf = medya(f"duyurular/belgeler/{B}.pdf")
    blogdaki = medya(f"duyurular/gorseller/{C}.jpg")
    kapak = medya("duyurular/kapak/k.jpg")
    soru = medya("formlar/gorseller/" + "d" * 32 + ".jpg")
    sahipsiz = [medya("duyurular/gorseller/eski.jpg"), medya("ekip/eski.jpg"), medya("blog/kapak/eski.jpg")]
    yeni = medya("duyurular/gorseller/yeni.jpg", eski=False)  # editöre az önce yüklendi, metin kaydedilmedi
    baska = medya("arsiv/kalsin.txt")  # temizlenen klasörlerden biri değil

    Duyuru.objects.create(
        baslik="Duyuru", ozet="Özet", kapak_gorseli="duyurular/kapak/k.jpg",
        govde=f'<p><img src="/medya/duyurular/gorseller/{A}.jpg" alt=""></p>'
             f'<p><a href="/medya/duyurular/belgeler/{B}.pdf">Program</a></p>',
    )
    Yazi.objects.create(baslik="Yazı", ozet="Özet", govde=f'<p><img src="/medya/duyurular/gorseller/{C}.jpg" alt=""></p>')
    alanlar = {"surum": 1, "alanlar": [
        {"id": "ad", "tur": "kisa_metin", "etiket": "Ad", "zorunlu": True, "gorsel": "formlar/gorseller/" + "d" * 32 + ".jpg"},
    ]}
    Form.objects.create(baslik="Form", aydinlatma_metni=AydinlatmaMetni.objects.get(surum=1), alanlar=alanlar, tekil_alan="")

    silinen = medya_temizligi.kullanilmayan_dosyalari_sil()

    assert sorted(silinen) == ["blog/kapak/eski.jpg", "duyurular/gorseller/eski.jpg", "ekip/eski.jpg"]
    assert all(not y.exists() for y in sahipsiz)
    # Hemen silinmez: 30 gün silinenler klasöründe bekler (eski yedekten geri yüklemede geri alınır).
    bugun = timezone.localdate().isoformat()
    assert all((medya.kok / medya_temizligi.SILINENLER / bugun / ad).exists() for ad in silinen)
    assert all(y.exists() for y in (metindeki, pdf, blogdaki, kapak, soru, yeni, baska))


def test_ekip_degisikliginin_dondurulmus_halindeki_foto_kalir(medya):
    from datetime import date

    from apps.ekip.models import Degisiklik, Donem

    foto = medya("ekip/onayli.jpg")
    donem = Donem.objects.create(ad="2026–2027", baslangic=date(2026, 9, 1), bitis=date(2027, 8, 31))
    Degisiklik.objects.create(donem=donem, ozet="Yeni üye", veri={"gruplar": [{"kisiler": [{"foto": "ekip/onayli.jpg"}]}]})
    assert medya_temizligi.kullanilmayan_dosyalari_sil() == []
    assert foto.exists()


def test_cogu_dosya_kullanilmiyorsa_hicbiri_silinmez(medya):
    """Boş veya yanlış veritabanı bütün dosyaları sahipsiz gösterir; toplu silme yapılmaz."""
    dosyalar = [medya(f"ekip/{i}.jpg") for i in range(medya_temizligi.GUVENLIK_ESIGI)]
    with pytest.raises(medya_temizligi.FazlaSilme):
        medya_temizligi.kullanilmayan_dosyalari_sil()
    assert all(y.exists() for y in dosyalar)
    with pytest.raises(CommandError):
        call_command("kullanilmayan_dosyalar", "--sil", stdout=StringIO())
    assert all(y.exists() for y in dosyalar)
    assert len(medya_temizligi.kullanilmayan_dosyalari_sil(zorla=True)) == len(dosyalar)


def test_gece_gorevi_fazla_silmede_digerlerini_yine_yapar(medya):
    for i in range(medya_temizligi.GUVENLIK_ESIGI):
        medya(f"ekip/{i}.jpg")
    cikti, hata = StringIO(), StringIO()
    call_command("gece_gorevleri", stdout=cikti, stderr=hata)
    assert "kapanan form" in cikti.getvalue() and "Dosya temizliği atlandı" in hata.getvalue()


def test_listeleme_komutu_silmez(medya):
    yol = medya("ekip/eski.jpg")
    cikti = StringIO()
    call_command("kullanilmayan_dosyalar", stdout=cikti)
    assert "ekip/eski.jpg" in cikti.getvalue() and yol.exists()
    call_command("kullanilmayan_dosyalar", "--sil", stdout=cikti)
    assert not yol.exists()


def test_silinenler_30_gun_sonra_kalici_silinir(medya):
    from datetime import timedelta

    medya("ekip/eski.jpg")
    simdi = timezone.now()
    medya_temizligi.kullanilmayan_dosyalari_sil(simdi=simdi)
    tasinan = medya.kok / medya_temizligi.SILINENLER / timezone.localdate(simdi).isoformat() / "ekip/eski.jpg"
    assert tasinan.exists()
    medya_temizligi.kullanilmayan_dosyalari_sil(simdi=simdi + timedelta(days=29))
    assert tasinan.exists()
    medya_temizligi.kullanilmayan_dosyalari_sil(simdi=simdi + medya_temizligi.BEKLEME)
    assert not tasinan.exists()


def test_silinenler_klasoru_yeniden_taranmaz(medya):
    medya("ekip/eski.jpg")
    medya_temizligi.kullanilmayan_dosyalari_sil()
    assert medya_temizligi.kullanilmayan_dosyalar() == ([], 0)


def test_eski_yedekten_donen_kaydin_dosyasi_geri_alinir(medya):
    """Kayıt silinir, dosyası gece taşınır, veritabanı eski yedekten döner: dosya yerine konur."""
    medya(f"duyurular/gorseller/{A}.jpg")
    medya("ekip/sahipsiz.jpg")
    govde = f'<p><img src="/medya/duyurular/gorseller/{A}.jpg" alt=""></p>'
    duyuru = Duyuru.objects.create(baslik="Duyuru", ozet="Özet", govde=govde)
    duyuru.delete()
    medya_temizligi.kullanilmayan_dosyalari_sil()
    asil = medya.kok / f"duyurular/gorseller/{A}.jpg"
    assert not asil.exists()

    Duyuru.objects.create(baslik="Duyuru", ozet="Özet", govde=govde)  # yedekten geri yüklendi
    cikti = StringIO()
    call_command("silinen_dosyalari_geri_al", stdout=cikti)
    assert "1 dosya geri alınabilir" in cikti.getvalue() and not asil.exists()
    call_command("silinen_dosyalari_geri_al", "--uygula", stdout=cikti)
    assert asil.exists()
    assert medya_temizligi.geri_alinabilecekler() == []  # sahipsiz olan silinenlerde kalır
    bugun = timezone.localdate().isoformat()
    assert (medya.kok / medya_temizligi.SILINENLER / bugun / "ekip/sahipsiz.jpg").exists()
