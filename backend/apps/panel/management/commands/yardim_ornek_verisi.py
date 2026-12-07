"""Yardım sayfalarının ekran görüntüleri için SAHTE veri (A6). Yalnızca yerel geliştirmede ve adı
"_yardim" ile biten ayrı bir veritabanında çalışır; gerçek veriye dokunmaz (AGENTS.md: ekran görüntüleri
sahte veriyle alınır). Betik: araclar/yardim_goruntuleri.py.

    DB_NAME=diyak_yardim python manage.py yardim_ornek_verisi             # veriyi kurar (bir kez)
    DB_NAME=diyak_yardim python manage.py yardim_ornek_verisi --oturumlar # kişilerin oturum anahtarları (JSON)

Kişiler, e-postalar ve yanıtlar uydurmadır (ornek.org).
"""

import json
import time
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice

KISILER = {
    "baskan": ("Ayşe", "Yılmaz", "ayse.yilmaz@ornek.org", "yonetim_kurulu", "Başkan"),
    "yk": ("Can", "Öztürk", "can.ozturk@ornek.org", "yonetim_kurulu", "Sayman"),
    "editor": ("Elif", "Demir", "elif.demir@ornek.org", "editor", "İletişim Birimi"),
    "danisman": ("Zeynep", "Kaya", "zeynep.kaya@ornek.org", "danisman", ""),
    "teknik": ("Mert", "Aydın", "mert.aydin@ornek.org", "teknik", ""),
}
KATILIMCILAR = [
    ("Ahmet", "Çelik", "Bilgisayar Mühendisliği"), ("Büşra", "Şahin", "Yazılım Mühendisliği"),
    ("Cem", "Arslan", "Elektrik-Elektronik Mühendisliği"), ("Derya", "Koç", "İstatistik"),
    ("Emre", "Kurt", "Bilgisayar Mühendisliği"), ("Fatma", "Özdemir", "Türk Dili ve Edebiyatı"),
    ("Gökhan", "Aslan", "Matematik"), ("Hande", "Doğan", "Bilgisayar Mühendisliği"),
    ("İrem", "Kılıç", "Yazılım Mühendisliği"), ("Kerem", "Yıldız", "Fizik"),
    ("Leyla", "Aktaş", "Bilgisayar Mühendisliği"), ("Murat", "Polat", "Endüstri Mühendisliği"),
]


class Command(BaseCommand):
    help = "Yardım ekran görüntüleri için sahte veri kurar (yalnızca *_yardim veritabanında)."

    def add_arguments(self, parser):
        parser.add_argument("--oturumlar", action="store_true", help="Kişilerin oturum anahtarlarını JSON olarak yaz.")

    def handle(self, *args, **opts):
        if not settings.DEBUG or not str(settings.DATABASES["default"]["NAME"]).endswith("_yardim"):
            raise CommandError("Yalnızca yerel geliştirmede ve adı _yardim ile biten veritabanında çalışır.")
        kisiler = self._kisiler()
        if opts["oturumlar"]:
            self.stdout.write(json.dumps({ad: self._oturum(k) for ad, k in kisiler.items()}))
            return
        from apps.blog.models import Yazi
        from apps.duyurular.models import Duyuru

        if not Yazi.objects.exists():
            self._blog(kisiler)  # blog sonradan eklendi; eski sahte veritabanına da kurulur
        if Duyuru.objects.exists():
            self.stdout.write("Sahte veri zaten kurulu.")
            return
        self._icerik(kisiler)
        self.stdout.write(self.style.SUCCESS("Sahte veri kuruldu."))

    # --- Kişiler ve oturumlar -----------------------------------------------------

    def _kisiler(self) -> dict:
        from apps.accounts.models import RolAtamasi

        Kullanici = get_user_model()
        bugun = timezone.localdate()
        sonuc = {}
        for anahtar, (ad, soyad, eposta, rol, gorev) in KISILER.items():
            k, yeni = Kullanici.objects.get_or_create(email=eposta, defaults={"first_name": ad, "last_name": soyad})
            if yeni:
                k.set_unusable_password()
                k.save()
                RolAtamasi.objects.create(
                    kullanici=k, rol=rol, gorev_adi=gorev, baslangic=bugun - timedelta(days=60), bitis=bugun + timedelta(days=300)
                )
                TOTPDevice.objects.create(user=k, name="Telefon", confirmed=True)
            sonuc[anahtar] = k
        return sonuc

    def _oturum(self, k) -> str:
        cihaz = TOTPDevice.objects.filter(user=k, confirmed=True).first()
        s = SessionStore()
        s[SESSION_KEY] = str(k.pk)
        s[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
        s[HASH_SESSION_KEY] = k.get_session_auth_hash()
        s[DEVICE_ID_SESSION_KEY] = cihaz.persistent_id
        s["panel_giris_zamani"] = s["panel_son_etkinlik"] = int(time.time())
        s.create()
        return s.session_key

    # --- İçerik ---------------------------------------------------------------------

    def _icerik(self, k: dict) -> None:
        from apps.duyurular import servisler as duyuru
        from apps.duyurular.models import Etiket
        from apps.formlar import servisler as form_servis
        from apps.formlar.models import AydinlatmaMetni, KayitUsulu, Yanit
        from apps.kaynaklar import servisler as kaynak
        from apps.kaynaklar.models import Tur
        from apps.onay import akis

        simdi = timezone.now()
        # Etkinlik duyurusu ve açık kayıt formu
        atolye = duyuru.kaydet_duyuru(
            k["editor"],
            {"baslik": "Doğal dil işlemeye giriş atölyesi", "etiket": Etiket.ETKINLIK,
             "ozet": "Python ile metin ön işleme ve basit bir duygu analizi modeli; dizüstü bilgisayarınızı getirin.",
             "govde": "<p>Atölyede metin temizleme, belirteçleme ve basit bir sınıflandırıcı kuracağız. "
                      "Ön bilgi gerekmez; Python kurulu bir dizüstü bilgisayar yeterli.</p>"
                      "<h2>Program</h2><ul><li>Metin ön işleme</li><li>Duygu analizi</li><li>Soru ve cevap</li></ul>"},
            etkinlik_bilgisi={"baslangic": simdi + timedelta(days=12), "bitis": simdi + timedelta(days=12, hours=2),
                              "yer": "Mühendislik Fakültesi, D-101", "cevrim_ici": False,
                              "harita_baglantisi": "https://maps.app.goo.gl/ornek"},
        )
        akis.onayla(k["baskan"], akis.onaya_gonder(k["editor"], atolye))
        metin = AydinlatmaMetni.guncel()
        kayit = form_servis.kaydet_form(
            k["editor"],
            {"baslik": "Doğal dil işlemeye giriş atölyesi kaydı", "etkinlik": atolye.etkinlik, "kontenjan": 30,
             "kayit_usulu": KayitUsulu.ILK_GELEN, "aydinlatma_metni": metin, "saklama_gun": metin.saklama_gun,
             "kapanis": simdi + timedelta(days=11), "tekil_alan": "eposta",
             "tesekkur_mesaji": "Kaydınız alındı! Atölye günü görüşmek üzere.",
             "tesekkur_baglantisi": "https://chat.whatsapp.com/ornek"},
        )
        akis.onayla(k["baskan"], akis.onaya_gonder(k["editor"], kayit))
        for i, (ad, soyad, bolum) in enumerate(KATILIMCILAR):
            Yanit.objects.create(
                form=kayit, aydinlatma_surumu=metin, durum="kabul", gonderim=simdi - timedelta(hours=(len(KATILIMCILAR) - i) * 11),
                cevaplar={"ad": ad, "soyad": soyad, "eposta": f"ogrenci{i + 1}@ornek.org", "bolum": bolum,
                          "sinif": f"{i % 4 + 1}. sınıf"},
                tekil_deger=f"ogrenci{i + 1}@ornek.org",
            )
        # Üyelik kaydı (kapanışsız) ve taslak anket
        uyelik = form_servis.kaydet_form(
            k["editor"],
            {"baslik": "Üyelik kaydı 2026–2027", "kayit_usulu": KayitUsulu.ILK_GELEN, "aydinlatma_metni": metin,
             "saklama_gun": metin.saklama_gun, "coklu_yanit": False, "tekil_alan": "eposta",
             "tesekkur_mesaji": "Üyelik kaydınızı yaptınız!"},
        )
        akis.onayla(k["baskan"], akis.onaya_gonder(k["editor"], uyelik))
        anket = form_servis.kaydet_form(
            k["editor"],
            {"baslik": "Atölye memnuniyet anketi", "etkinlik": atolye.etkinlik, "kayit_usulu": KayitUsulu.ANKET,
             "aydinlatma_metni": metin, "saklama_gun": 365},
        )
        akis.onaya_gonder(k["editor"], anket)
        # Onay bekleyen ve düzeltme istenen duyurular
        okuma = duyuru.kaydet_duyuru(
            k["editor"],
            {"baslik": "Okuma grubu: Türkçe dil modelleri", "etiket": Etiket.ETKINLIK,
             "ozet": "Bu ay Türkçe için eğitilmiş dil modellerini tartışıyoruz.", "govde": "<p>Makale listesi yakında.</p>"},
            etkinlik_bilgisi={"baslangic": simdi + timedelta(days=20), "yer": "Google Meet", "cevrim_ici": True},
        )
        akis.onaya_gonder(k["editor"], okuma)
        cagri = duyuru.kaydet_duyuru(
            k["editor"],
            {"baslik": "Proje takımlarına üye çağrısı", "etiket": Etiket.CAGRI,
             "ozet": "Dönemin proje takımları için başvurular açıldı.", "govde": "<p>Ayrıntılar yakında.</p>"},
        )
        akis.duzeltme_iste(k["baskan"], akis.onaya_gonder(k["editor"], cagri), "Son başvuru tarihini özete de ekleyelim.")
        # Kaynaklar
        for baslik, tur, bilgi in [
            ("Türkçe haber metinlerinde varlık tanıma", Tur.YAYIN, "E. Demir, C. Öztürk · Örnek Konferansı, 2026"),
            ("Türkçe ürün yorumlarında duygu analizi", Tur.YAYIN, "A. Yılmaz · Örnek Dergisi, 2025"),
            ("TrYorum-1K", Tur.VERI_KUMESI, "1000 etiketli ürün yorumu · 2 MB · CC BY 4.0"),
        ]:
            x = kaynak.kaydet_kaynak(k["editor"], {"tur": tur, "baslik": baslik, "bilgi": bilgi,
                                                    "baglantilar": [{"ad": "GitHub", "url": "https://github.com/ornek/depo"}]})
            akis.onayla(k["baskan"], akis.onaya_gonder(k["editor"], x))
        bekleyen = kaynak.kaydet_kaynak(k["editor"], {"tur": Tur.ARAC, "baslik": "Türkçe metin temizleyici",
                                                      "bilgi": "Python paketi · MIT"})
        akis.onaya_gonder(k["editor"], bekleyen)
        # Silme isteği
        eski = duyuru.kaydet_duyuru(k["editor"], {"baslik": "Tanışma toplantısı", "etiket": Etiket.DUYURU,
                                                   "ozet": "Yeni dönemin ilk toplantısı.", "govde": "<p>Herkesi bekliyoruz.</p>"})
        akis.onayla(k["baskan"], akis.onaya_gonder(k["editor"], eski))
        duyuru.silme_istegi_gonder(k["editor"], eski, "Aynı duyuru iki kez yayımlanmış; diğeri kalsın.")
        self._ekip(k)

    def _blog(self, k: dict) -> None:
        """Kod bloklu taslak yazı (blog/1)."""
        from apps.blog import servisler as blog

        blog.kaydet_yazi(k["editor"], {
            "baslik": "Attention Is All You Need: Transformer'ı kısaca okumak",
            "ozet": "Dikkat mekanizmasını tek başına kullanan mimarinin özeti ve küçük bir PyTorch örneği.",
            "yazar": "Ayşe Yılmaz", "konular": ["NLP", "Transformer"],
            "makale_baslik": "Attention Is All You Need", "makale_yazarlar": "A. Vaswani ve diğerleri",
            "makale_yer": "NeurIPS", "makale_yil": 2017, "makale_baglanti": "https://arxiv.org/abs/1706.03762",
            "govde": '<p>Ölçeklenmiş nokta çarpımı dikkati:</p><pre><code class="language-python">import torch\n\n'
                     'def dikkat(q, k, v):\n    skor = q @ k.transpose(-2, -1) / k.size(-1) ** 0.5\n'
                     '    return torch.softmax(skor, dim=-1) @ v\n</code></pre>',
        })

    def _ekip(self, k: dict) -> None:
        from apps.ekip import servisler as ekip
        from apps.ekip.models import GrupTuru
        from apps.onay import akis

        bugun = timezone.localdate()
        donem = ekip.donem_olustur(k["baskan"], "2026–2027", bugun - timedelta(days=60), bugun + timedelta(days=300))
        gruplar = [
            ("Akademik Danışman", GrupTuru.DANISMAN, [("Dr. Zeynep Kaya", "Akademik Danışman")]),
            ("Yönetim", GrupTuru.YONETIM, [("Ayşe Yılmaz", "Başkan"), ("Can Öztürk", "Sayman")]),
            ("İletişim Birimi", GrupTuru.BIRIM, [("Elif Demir", "Birim Sorumlusu"), ("Kerem Yıldız", "Üye")]),
        ]
        for ad, tur, kisiler in gruplar:
            grup = ekip.grup_kaydet(k["baskan"], donem, ad, tur)
            for kisi_adi, gorev in kisiler:
                ekip.kisi_kaydet(k["baskan"], grup, {"ad": kisi_adi, "gorev": gorev, "yayin_onayi_tarihi": bugun})
        degisiklik = ekip.onaya_gonder(k["editor"], donem, "2026–2027 dönemi ekibi")
        akis.onayla(k["baskan"], degisiklik)
