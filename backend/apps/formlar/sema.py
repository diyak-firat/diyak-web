"""Form tanımının şeması ve doğrulaması (PANEL.md §7, K-30).

Form tanımı ``{"surum": 1, "alanlar": [...]}`` biçimindedir. Şemaya uymayan tanım kaydedilemez:
``Form.save`` her kayıtta ``tanim_dogrula`` çağırır. Panel, Admin veya başka bir yol fark etmez.

Aydınlatma onayı ve açık rıza tanımda yer almaz. Her formda kendiliğinden bulunurlar ve
kaldırılamazlar (``apps.formlar.cevap``).
"""

import re
import secrets
from datetime import date, datetime

from django.core.exceptions import ValidationError

SURUM = 1


class Tur:
    KISA_METIN = "kisa_metin"
    UZUN_METIN = "uzun_metin"
    EPOSTA = "eposta"
    TEK_SECIM = "tek_secim"
    ACILIR_LISTE = "acilir_liste"
    COKLU_SECIM = "coklu_secim"
    TARIH = "tarih"
    OLCEK = "olcek"
    ONAY = "onay"


TUR_ADLARI = {
    Tur.KISA_METIN: "Kısa metin",
    Tur.UZUN_METIN: "Uzun metin",
    Tur.EPOSTA: "E-posta",
    Tur.TEK_SECIM: "Tek seçim",
    Tur.ACILIR_LISTE: "Açılır liste",
    Tur.COKLU_SECIM: "Çoklu seçim",
    Tur.TARIH: "Tarih",
    Tur.OLCEK: "Ölçek",
    Tur.ONAY: "Onay kutusu",
}
SECIMLI_TURLER = {Tur.TEK_SECIM, Tur.ACILIR_LISTE, Tur.COKLU_SECIM}
# Tekil alan olabilecek türler: aynı kişiyi tanıyan, normalize edilebilen değerler.
TEKIL_OLABILEN_TURLER = {Tur.EPOSTA, Tur.KISA_METIN}

BICIMLER = {"ogrenci_no": "Öğrenci numarası", "telefon": "Telefon"}
TARIH_KIPLERI = {"tarih": "Tarih", "tarih_saat": "Tarih ve saat"}
DIGER = "Diğer"

ETIKET_SINIRI = 200
ACIKLAMA_SINIRI = 500
SECENEK_SINIRI = 150
SECENEK_EN_AZ, SECENEK_EN_COK = 2, 50
UC_ETIKETI_SINIRI = 50

ORTAK_ANAHTARLAR = {"id", "tur", "etiket", "aciklama", "zorunlu", "gorsel"}
TURE_OZGU_ANAHTARLAR = {
    Tur.KISA_METIN: {"bicim"},
    Tur.UZUN_METIN: set(),
    Tur.EPOSTA: set(),
    Tur.TEK_SECIM: {"secenekler", "diger"},
    Tur.ACILIR_LISTE: {"secenekler", "diger"},
    Tur.COKLU_SECIM: {"secenekler", "diger", "en_fazla"},
    Tur.TARIH: {"kip", "en_erken", "en_gec"},
    Tur.OLCEK: {"en_az", "en_cok", "etiket_en_az", "etiket_en_cok"},
    Tur.ONAY: {"ek"},
}

ID_DESENI = re.compile(r"^[a-z][a-z0-9_]{0,19}$")
# Soru görseli yalnızca panelin yükleme akışından gelen dosya adı olabilir (Pillow ile yeniden kodlanmış).
GORSEL_DESENI = re.compile(r"^formlar/gorseller/[0-9a-f]{32}\.jpg$")
# Etiket, açıklama ve seçeneklerde HTML ve bağlantı girilemez (§7). Ekranda zaten kaçışlanır;
# bu kural, forma oltalama bağlantısı veya biçimlendirme sokulmasını engeller.
HTML_DESENI = re.compile(r"<\s*/?\s*[a-zA-Z!?]")
BAGLANTI_DESENI = re.compile(r"(https?://|www\.|mailto:|javascript:)", re.IGNORECASE)
KONTROL_KARAKTERI = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

# "Mezun" yok: tüzüğe göre mezunlar üye olamaz, üye mezun olunca üyeliği düşer (kullanıcı kararı, 2026-12-12).
# 5. ve 6. sınıf: tıp (6 yıl); diş hekimliği, veteriner, eczacılık (5 yıl).
SINIF_SECENEKLERI = ["Hazırlık", "1. sınıf", "2. sınıf", "3. sınıf", "4. sınıf", "5. sınıf", "6. sınıf", "Yüksek lisans", "Doktora"]


def varsayilan_tanim() -> dict:
    """Yeni formda hazır gelen alanlar (§7). Hepsi kaldırılabilir; e-posta varsayılan tekil alandır."""
    return {
        "surum": SURUM,
        "alanlar": [
            {"id": "ad", "tur": Tur.KISA_METIN, "etiket": "Ad", "zorunlu": True},
            {"id": "soyad", "tur": Tur.KISA_METIN, "etiket": "Soyad", "zorunlu": True},
            {"id": "eposta", "tur": Tur.EPOSTA, "etiket": "E-posta", "zorunlu": True},
            {"id": "bolum", "tur": Tur.KISA_METIN, "etiket": "Bölüm", "zorunlu": False},
            {
                "id": "sinif",
                "tur": Tur.TEK_SECIM,
                "etiket": "Sınıf",
                "zorunlu": False,
                "secenekler": list(SINIF_SECENEKLERI),
                "diger": True,
            },
        ],
    }


VARSAYILAN_TEKIL_ALAN = "eposta"


def yeni_alan_id(mevcut) -> str:
    """Form oluşturucuda eklenen alan için tahmin edilemeyen, kısa ve değişmez kimlik."""
    mevcut = set(mevcut)
    while True:
        aday = "q" + secrets.token_hex(3)
        if aday not in mevcut:
            return aday


def _duz_metin(deger, ad: str, sinir: int, hatalar: list, zorunlu: bool = True) -> str:
    if deger is None and not zorunlu:
        return ""
    if not isinstance(deger, str):
        hatalar.append(f"{ad} metin olmalı.")
        return ""
    deger = " ".join(deger.split())
    if zorunlu and not deger:
        hatalar.append(f"{ad} boş olamaz.")
    elif len(deger) > sinir:
        hatalar.append(f"{ad} en fazla {sinir} karakter olabilir.")
    elif HTML_DESENI.search(deger):
        hatalar.append(f"{ad} HTML içeremez.")
    elif BAGLANTI_DESENI.search(deger):
        hatalar.append(f"{ad} bağlantı içeremez.")
    return deger


def _tam_sayi(deger) -> bool:
    return isinstance(deger, int) and not isinstance(deger, bool)


def tarih_coz(metin: str, kip: str):
    """``tarih``: YYYY-AA-GG, ``tarih_saat``: YYYY-AA-GGTSS:DD (tarayıcının datetime-local biçimi)."""
    if not isinstance(metin, str):
        raise ValueError
    if kip == "tarih":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", metin):
            raise ValueError
        return date.fromisoformat(metin)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", metin):
        raise ValueError
    return datetime.fromisoformat(metin)


def _alan_dogrula(alan, sira: int, hatalar: list) -> dict | None:
    if not isinstance(alan, dict):
        hatalar.append(f"{sira}. alan geçersiz.")
        return None
    etiket_ham = alan.get("etiket")
    ad = f"{sira}. alan" + (f" ({etiket_ham[:40]})" if isinstance(etiket_ham, str) and etiket_ham.strip() else "")
    yerel: list[str] = []

    tur = alan.get("tur")
    if tur not in TURE_OZGU_ANAHTARLAR:
        hatalar.append(f"{ad}: alan türü geçersiz.")
        return None
    if fazla := set(alan) - ORTAK_ANAHTARLAR - TURE_OZGU_ANAHTARLAR[tur]:
        yerel.append(f"bilinmeyen ayar: {', '.join(sorted(map(str, fazla)))}.")

    temiz = {"id": alan.get("id"), "tur": tur}
    if not isinstance(temiz["id"], str) or not ID_DESENI.match(temiz["id"]):
        yerel.append("alan kimliği geçersiz.")
    temiz["etiket"] = _duz_metin(etiket_ham, "Etiket", ETIKET_SINIRI, yerel)
    if (aciklama := _duz_metin(alan.get("aciklama"), "Açıklama", ACIKLAMA_SINIRI, yerel, zorunlu=False)):
        temiz["aciklama"] = aciklama
    if not isinstance(alan.get("zorunlu", False), bool):
        yerel.append("zorunlu bilgisi evet/hayır olmalı.")
    temiz["zorunlu"] = alan.get("zorunlu") is True
    if (gorsel := alan.get("gorsel")) is not None:
        if not isinstance(gorsel, str) or not GORSEL_DESENI.match(gorsel):
            yerel.append("görsel geçersiz.")
        else:
            temiz["gorsel"] = gorsel

    if tur == Tur.KISA_METIN and (bicim := alan.get("bicim")) is not None:
        if bicim not in BICIMLER:
            yerel.append("biçim geçersiz.")
        else:
            temiz["bicim"] = bicim

    if tur in SECIMLI_TURLER:
        secenekler = alan.get("secenekler")
        if not isinstance(secenekler, list) or not SECENEK_EN_AZ <= len(secenekler) <= SECENEK_EN_COK:
            yerel.append(f"{SECENEK_EN_AZ}–{SECENEK_EN_COK} seçenek olmalı.")
            secenekler = []
        temiz_secenekler, gorulen = [], set()
        for s in secenekler:
            s = _duz_metin(s, "Seçenek", SECENEK_SINIRI, yerel)
            if s.casefold() in gorulen:
                yerel.append(f"“{s}” seçeneği iki kez yazılmış.")
            gorulen.add(s.casefold())
            temiz_secenekler.append(s)
        temiz["secenekler"] = temiz_secenekler
        if not isinstance(alan.get("diger", False), bool):
            yerel.append("“Diğer” bilgisi evet/hayır olmalı.")
        if alan.get("diger") is True:
            temiz["diger"] = True
            if DIGER.casefold() in gorulen:
                yerel.append("“Diğer” seçeneği kendiliğinden eklenir; listeden çıkarın.")
        if tur == Tur.COKLU_SECIM and (en_fazla := alan.get("en_fazla")) is not None:
            toplam = len(temiz_secenekler) + (1 if temiz.get("diger") else 0)
            if not _tam_sayi(en_fazla) or not 1 <= en_fazla <= toplam:
                yerel.append(f"en fazla seçim sayısı 1 ile {toplam} arasında olmalı.")
            else:
                temiz["en_fazla"] = en_fazla

    if tur == Tur.ONAY and (ek := alan.get("ek")) is not None:
        # Formun PDF eklerinden birinin kimliği: "Kuralları okudum, kabul ediyorum (Kurallar, PDF)".
        # Ekin bu forma ait olduğu Form.dogrula'da denetlenir.
        if not _tam_sayi(ek) or ek < 1:
            yerel.append("bağlı belge geçersiz.")
        else:
            temiz["ek"] = ek

    if tur == Tur.TARIH:
        kip = alan.get("kip")
        if kip not in TARIH_KIPLERI:
            yerel.append("tarih türü (yalnızca tarih / tarih ve saat) seçilmeli.")
        else:
            temiz["kip"] = kip
            sinirlar = {}
            for anahtar in ("en_erken", "en_gec"):
                if (deger := alan.get(anahtar)) is None:
                    continue
                try:
                    sinirlar[anahtar] = tarih_coz(deger, kip)
                    temiz[anahtar] = deger
                except ValueError:
                    yerel.append("en erken / en geç değeri geçersiz.")
            if len(sinirlar) == 2 and sinirlar["en_erken"] > sinirlar["en_gec"]:
                yerel.append("en erken değer en geç değerden sonra olamaz.")

    if tur == Tur.OLCEK:
        en_az, en_cok = alan.get("en_az"), alan.get("en_cok")
        if not _tam_sayi(en_az) or en_az not in (0, 1):
            yerel.append("ölçeğin başı 0 veya 1 olmalı.")
        if not _tam_sayi(en_cok) or not 2 <= en_cok <= 10:
            yerel.append("ölçeğin sonu 2 ile 10 arasında olmalı.")
        temiz["en_az"], temiz["en_cok"] = en_az, en_cok
        for anahtar in ("etiket_en_az", "etiket_en_cok"):
            if (deger := _duz_metin(alan.get(anahtar), "Uç etiketi", UC_ETIKETI_SINIRI, yerel, zorunlu=False)):
                temiz[anahtar] = deger

    hatalar.extend(f"{ad}: {h}" for h in yerel)
    return temiz


def tanim_dogrula(tanim) -> dict:
    """Tanımı doğrular ve sadeleştirilmiş (boşlukları temizlenmiş, bilinen anahtarlı) halini döndürür.

    Hata varsa hepsini birlikte ``ValidationError`` olarak verir.
    """
    if not isinstance(tanim, dict) or tanim.get("surum") != SURUM or not isinstance(tanim.get("alanlar"), list):
        raise ValidationError("Form tanımı geçersiz.")
    if set(tanim) - {"surum", "alanlar"}:
        raise ValidationError("Form tanımında bilinmeyen bölüm var.")
    hatalar: list[str] = []
    alanlar, kimlikler = [], set()
    for sira, alan in enumerate(tanim["alanlar"], start=1):
        temiz = _alan_dogrula(alan, sira, hatalar)
        if temiz is None:
            continue
        if temiz["id"] in kimlikler:
            hatalar.append(f"{sira}. alan: alan kimliği tekrar ediyor.")
        kimlikler.add(temiz["id"])
        alanlar.append(temiz)
    if hatalar:
        raise ValidationError(hatalar)
    return {"surum": SURUM, "alanlar": alanlar}


def alan_bul(tanim: dict, alan_id: str) -> dict | None:
    return next((a for a in tanim.get("alanlar", []) if a.get("id") == alan_id), None)


def tekil_alan_dogrula(tanim: dict, alan_id: str) -> None:
    """Tekil alan, zorunlu bir e-posta veya kısa metin alanı olmalı (boş değerle engel aşılmasın)."""
    if not alan_id:
        return
    alan = alan_bul(tanim, alan_id)
    if alan is None:
        raise ValidationError("Tekil alan formda yok.")
    if alan["tur"] not in TEKIL_OLABILEN_TURLER:
        raise ValidationError("Tekil alan e-posta veya kısa metin olmalı.")
    if not alan["zorunlu"]:
        raise ValidationError("Tekil alan zorunlu olmalı.")


def degisiklik_dogrula(eski: dict, yeni: dict) -> None:
    """Yanıt gelmiş formda yalnızca yeni alan eklenebilir ve etiketler düzeltilebilir (§7).

    Var olan alan silinemez, türü değişemez; seçenekler çıkarılamaz veya yeniden adlandırılamaz
    (eski yanıtlar seçeneğin metnini taşır); ölçeğin aralığı ve tarih kipi değişemez.
    """
    hatalar = []
    for alan in eski.get("alanlar", []):
        karsilik = alan_bul(yeni, alan["id"])
        ad = f"“{alan['etiket']}”"
        if karsilik is None:
            hatalar.append(f"{ad} alanı yanıt geldiği için silinemez.")
            continue
        if karsilik["tur"] != alan["tur"]:
            hatalar.append(f"{ad} alanının türü yanıt geldiği için değiştirilemez.")
            continue
        if eksik := [s for s in alan.get("secenekler", []) if s not in karsilik.get("secenekler", [])]:
            hatalar.append(f"{ad} alanından yanıt geldiği için seçenek çıkarılamaz: {', '.join(eksik)}.")
        if alan.get("diger") and not karsilik.get("diger"):
            hatalar.append(f"{ad} alanındaki “Diğer” seçeneği yanıt geldiği için kaldırılamaz.")
        for anahtar in ("en_az", "en_cok", "kip"):
            if alan.get(anahtar) != karsilik.get(anahtar):
                hatalar.append(f"{ad} alanının aralığı veya tarih türü yanıt geldiği için değiştirilemez.")
                break
    if hatalar:
        raise ValidationError(hatalar)
