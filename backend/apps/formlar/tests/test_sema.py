import copy

import pytest
from django.core.exceptions import ValidationError

from apps.formlar import sema


def tanim(*alanlar):
    return {"surum": 1, "alanlar": list(alanlar)}


def alan(**ek):
    return {"id": "q1", "tur": "kisa_metin", "etiket": "Soru", "zorunlu": False, **ek}


def hatali(t) -> list[str]:
    with pytest.raises(ValidationError) as hata:
        sema.tanim_dogrula(t)
    return hata.value.messages


def test_varsayilan_tanim_gecerli_ve_eposta_tekil():
    t = sema.tanim_dogrula(sema.varsayilan_tanim())
    assert [a["id"] for a in t["alanlar"]] == ["ad", "soyad", "eposta", "bolum", "sinif"]
    sema.tekil_alan_dogrula(t, sema.VARSAYILAN_TEKIL_ALAN)
    sinif = sema.alan_bul(t, "sinif")
    assert sinif["diger"] is True and "Diğer" not in sinif["secenekler"]


def test_hazir_alanlarin_hepsi_kaldirilabilir():
    assert sema.tanim_dogrula(tanim()) == {"surum": 1, "alanlar": []}


def test_paneldeki_ornek_tanim_gecerli():
    t = tanim(
        alan(id="n3x8", etiket="Öğrenci numarası", bicim="ogrenci_no"),
        alan(id="b2r5", tur="acilir_liste", etiket="Bölüm", secenekler=["Bilgisayar Müh.", "Yazılım Müh."], diger=True),
        alan(id="t6k1", tur="olcek", etiket="Memnuniyet", zorunlu=True, en_az=1, en_cok=5, etiket_en_az="Hiç", etiket_en_cok="Çok"),
        alan(id="c1", tur="coklu_secim", secenekler=["A", "B", "C"], en_fazla=2),
        alan(id="d1", tur="tarih", kip="tarih_saat", en_erken="2026-12-01T09:00", en_gec="2026-12-31T18:00"),
        alan(id="o1", tur="onay", etiket="Fotoğraf çekilebileceğini biliyorum"),
        alan(id="u1", tur="uzun_metin", aciklama="Kısaca yazın"),
        alan(id="e1", tur="eposta"),
    )
    assert len(sema.tanim_dogrula(t)["alanlar"]) == 8


def test_bosluklar_sadelesir():
    t = sema.tanim_dogrula(tanim(alan(etiket="  Ad   soyad ")))
    assert t["alanlar"][0]["etiket"] == "Ad soyad"


@pytest.mark.parametrize(
    "bozuk",
    [
        None,
        [],
        {"surum": 2, "alanlar": []},
        {"surum": 1},
        {"surum": 1, "alanlar": [], "fazla": 1},
    ],
)
def test_tanimin_kendisi_gecersiz(bozuk):
    assert hatali(bozuk)


@pytest.mark.parametrize(
    "bozuk_alan, parca",
    [
        (alan(tur="dosya"), "tür"),
        (alan(id="Q1"), "kimliği"),
        (alan(id="1q"), "kimliği"),
        (alan(id="q" * 21), "kimliği"),
        (alan(etiket=""), "boş"),
        (alan(etiket="x" * 201), "200"),
        (alan(etiket="<b>Ad</b>"), "HTML"),
        (alan(etiket="Ayrıntı: https://kotu.example"), "bağlantı"),
        (alan(aciklama="www.kotu.example adresine gidin"), "bağlantı"),
        (alan(zorunlu="evet"), "evet/hayır"),
        (alan(bicim="tc_kimlik"), "biçim"),
        (alan(tur="uzun_metin", bicim="telefon"), "bilinmeyen"),
        (alan(secenekler=["A", "B"]), "bilinmeyen"),
        (alan(gorsel="../../etc/passwd"), "görsel"),
        (alan(tur="tek_secim", secenekler=["Tek"]), "seçenek olmalı"),
        (alan(tur="tek_secim", secenekler=[str(i) for i in range(51)]), "seçenek olmalı"),
        (alan(tur="tek_secim", secenekler=["Evet", "evet"]), "iki kez"),
        (alan(tur="tek_secim", secenekler=["A", "x" * 151]), "150"),
        (alan(tur="acilir_liste", secenekler=["A", "Diğer"], diger=True), "kendiliğinden"),
        (alan(tur="coklu_secim", secenekler=["A", "B"], en_fazla=3), "en fazla"),
        (alan(tur="coklu_secim", secenekler=["A", "B"], en_fazla=0), "en fazla"),
        (alan(tur="tarih"), "tarih türü"),
        (alan(tur="tarih", kip="tarih", en_erken="01.12.2026"), "geçersiz"),
        (alan(tur="tarih", kip="tarih", en_erken="2026-12-10", en_gec="2026-12-01"), "sonra olamaz"),
        (alan(tur="olcek", en_az=2, en_cok=5), "başı"),
        (alan(tur="olcek", en_az=1, en_cok=11), "sonu"),
        (alan(tur="olcek", en_az=True, en_cok=5), "başı"),
        (alan(tur="olcek", en_az=1, en_cok=5, etiket_en_az="x" * 51), "50"),
    ],
)
def test_gecersiz_alanlar(bozuk_alan, parca):
    mesajlar = hatali(tanim(bozuk_alan))
    assert any(parca in m for m in mesajlar), mesajlar


def test_hatalar_hangi_alanda_oldugunu_soyler_ve_hepsi_birlikte_gelir():
    mesajlar = hatali(tanim(alan(id="a1", etiket="Ad"), alan(id="a1", etiket=""), alan(id="a3", tur="yok")))
    assert any(m.startswith("2. alan") and "tekrar" in m for m in mesajlar)
    assert any(m.startswith("2. alan") and "boş" in m for m in mesajlar)
    assert any(m.startswith("3. alan") for m in mesajlar)


def test_alan_sayisinda_sinir_yok():
    t = tanim(*[alan(id=f"q{i}") for i in range(300)])
    assert len(sema.tanim_dogrula(t)["alanlar"]) == 300


def test_yeni_alan_id_benzersiz_ve_gecerli():
    mevcut = {"ad"}
    for _ in range(50):
        k = sema.yeni_alan_id(mevcut)
        assert sema.ID_DESENI.match(k) and k not in mevcut
        mevcut.add(k)


@pytest.mark.parametrize(
    "alan_id, t, parca",
    [
        ("yok", tanim(alan()), "formda yok"),
        ("q1", tanim(alan(tur="tek_secim", secenekler=["A", "B"], zorunlu=True)), "e-posta veya kısa metin"),
        ("q1", tanim(alan(zorunlu=False)), "zorunlu"),
    ],
)
def test_tekil_alan_kurallari(alan_id, t, parca):
    with pytest.raises(ValidationError) as hata:
        sema.tekil_alan_dogrula(t, alan_id)
    assert parca in hata.value.messages[0]


def test_yanit_gelmis_formda_degisiklik_kurallari():
    eski = sema.tanim_dogrula(
        tanim(
            alan(id="a", etiket="Ad"),
            alan(id="s", tur="tek_secim", etiket="Sınıf", secenekler=["1", "2"], diger=True),
            alan(id="o", tur="olcek", etiket="Puan", en_az=1, en_cok=5),
        )
    )
    yeni = copy.deepcopy(eski)
    yeni["alanlar"][0]["etiket"] = "Adınız"  # etiket düzeltmek serbest
    yeni["alanlar"][1]["secenekler"].append("3")  # seçenek eklemek serbest
    yeni["alanlar"].append(alan(id="yeni"))  # alan eklemek serbest
    sema.degisiklik_dogrula(eski, yeni)

    for bozan, parca in [
        (lambda t: t["alanlar"].pop(0), "silinemez"),
        (lambda t: t["alanlar"][0].update(tur="uzun_metin"), "türü"),
        (lambda t: t["alanlar"][1].update(secenekler=["1", "iki"]), "seçenek çıkarılamaz"),
        (lambda t: t["alanlar"][1].pop("diger"), "Diğer"),
        (lambda t: t["alanlar"][2].update(en_cok=10), "aralığı"),
    ]:
        t = copy.deepcopy(eski)
        bozan(t)
        with pytest.raises(ValidationError) as hata:
            sema.degisiklik_dogrula(eski, t)
        assert parca in hata.value.messages[0]
