"""Yerel tanıtım verisi: paneldeki özellikleri ve sitedeki karşılıklarını göstermek için SAHTE içerik.

    python manage.py tanitim_verisi --sil-ve-kur

Yalnızca yerel geliştirmede (DEBUG) çalışır. Duyuruları, etkinlikleri, formları ve yanıtları, kaynakları
ve ekibi SİLER, yerine anlamlı bir tanıtım akışı kurar. Kullanıcı hesapları ve aydınlatma metni korunur.
Silmeden önce yedek alın (AGENTS.md):

    docker compose exec -T db pg_dump -U diyak -Fc diyak > yerel_yedek_$(date +%Y%m%d_%H%M).dump

Kişiler, e-postalar, yanıtlar ve yayınlar uydurmadır (ornek.org). Görseller sitenin renklerinde,
burada üretilen soyut görsellerdir; PDF'ler burada üretilen kısa belgelerdir.
"""

import io
import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

LACIVERT, LACIVERT_2, MERCAN, ACIK, KAGIT = (30, 33, 66), (40, 44, 85), (229, 83, 58), (238, 238, 243), (255, 255, 255)
HARITA = "https://www.google.com/maps/search/?api=1&query=F%C4%B1rat+%C3%9Cniversitesi+M%C3%BChendislik+Fak%C3%BCltesi"

SAHTE_KISILER = {
    "editor": ("Elif", "Demir", "elif.demir@ornek.org", "editor", "İletişim Birimi"),
    "yk": ("Can", "Öztürk", "can.ozturk@ornek.org", "yonetim_kurulu", "Sayman"),
    "danisman": ("Zeynep", "Kaya", "zeynep.kaya@ornek.org", "danisman", ""),
}
AD_SOYAD = [
    ("Ahmet", "Çelik"), ("Büşra", "Şahin"), ("Cem", "Arslan"), ("Derya", "Koç"), ("Emre", "Kurt"),
    ("Fatma", "Özdemir"), ("Gökhan", "Aslan"), ("Hande", "Doğan"), ("İrem", "Kılıç"), ("Kerem", "Yıldız"),
    ("Leyla", "Aktaş"), ("Murat", "Polat"), ("Nur", "Erdem"), ("Onur", "Güneş"), ("Pelin", "Kaplan"),
    ("Rıza", "Tekin"), ("Selin", "Uçar"), ("Tolga", "Bulut"), ("Ufuk", "Şen"), ("Yasemin", "Kara"),
    ("Zafer", "Acar"), ("Aslı", "Turan"), ("Barış", "Yavuz"), ("Ceren", "Ateş"), ("Deniz", "Öz"),
    ("Ece", "Sarı"), ("Furkan", "Işık"), ("Gizem", "Aydemir"), ("Hakan", "Bozkurt"), ("Işıl", "Tunç"),
]
BOLUMLER = ["Bilgisayar Mühendisliği", "Yazılım Mühendisliği", "Elektrik-Elektronik Mühendisliği", "İstatistik",
            "Matematik", "Türk Dili ve Edebiyatı", "Endüstri Mühendisliği", "Fizik"]


def kisi(i: int) -> dict:
    ad, soyad = AD_SOYAD[i % len(AD_SOYAD)]
    return {"ad": ad, "soyad": soyad, "eposta": f"ogrenci{i + 1}@ornek.org", "bolum": BOLUMLER[i % len(BOLUMLER)],
            "sinif": f"{i % 4 + 1}. sınıf"}


# --- Üretilen dosyalar -----------------------------------------------------------------


def _png(gorsel: Image.Image, ad: str) -> SimpleUploadedFile:
    tampon = io.BytesIO()
    gorsel.save(tampon, format="PNG")
    return SimpleUploadedFile(ad, tampon.getvalue(), content_type="image/png")


def kapak(tohum: int, ad: str) -> SimpleUploadedFile:
    """Logodaki satır motifinden soyut kapak: lacivert zemin, yatay çizgiler, tek mercan çizgi."""
    # Güvenlikle ilgisi yok: yalnızca süsleme, aynı tohum aynı görseli verir.
    r = random.Random(tohum)  # nosec B311
    g = Image.new("RGB", (1600, 800), LACIVERT)
    c = ImageDraw.Draw(g)
    mercan = r.randint(5, 8)
    for i in range(9):
        y = 120 + i * 64
        x0 = 160 + r.randint(0, 3) * 80
        uzunluk = r.randint(5, 14) * 70
        renk = MERCAN if i == mercan else (LACIVERT_2 if i % 3 else (88, 94, 150))
        c.rounded_rectangle((x0, y, min(x0 + uzunluk, 1440), y + 26), radius=13, fill=renk)
    return _png(g, ad)


def grafik(ad: str) -> SimpleUploadedFile:
    """Metin içi görsel: açık zeminde basit bir çubuk grafik (ör. "katılımcıların bölümleri")."""
    g = Image.new("RGB", (1200, 600), ACIK)
    c = ImageDraw.Draw(g)
    for i, yukseklik in enumerate([380, 300, 220, 170, 120, 90]):
        x = 140 + i * 160
        c.rounded_rectangle((x, 520 - yukseklik, x + 100, 520), radius=8, fill=MERCAN if i == 0 else LACIVERT)
    c.line((100, 522, 1100, 522), fill=(201, 203, 218), width=4)
    return _png(g, ad)


def pdf(satirlar: list[str], ad: str) -> SimpleUploadedFile:
    """Kısa, düz bir PDF (yalnızca metin). Türkçe harfler ASCII karşılıklarıyla yazılır (Helvetica)."""
    cevir = str.maketrans("çğıöşüÇĞİÖŞÜâ", "cgiosuCGIOSUa")
    akis = "BT /F1 14 Tf 72 760 Td 20 TL " + " ".join(
        "(" + s.translate(cevir).replace("\\", "").replace("(", "").replace(")", "") + ") '" for s in satirlar
    ) + " ET"
    nesneler = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(akis)} >>\nstream\n{akis}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    govde, konumlar = b"%PDF-1.4\n", []
    for i, n in enumerate(nesneler, start=1):
        konumlar.append(len(govde))
        govde += f"{i} 0 obj\n{n}\nendobj\n".encode("latin-1")
    xref = len(govde)
    govde += f"xref\n0 {len(nesneler) + 1}\n0000000000 65535 f \n".encode()
    govde += "".join(f"{k:010d} 00000 n \n" for k in konumlar).encode()
    govde += f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return SimpleUploadedFile(ad, govde, content_type="application/pdf")


class Command(BaseCommand):
    help = "Yerel tanıtım verisi kurar (içeriği SİLER). Yalnızca DEBUG'da."

    def add_arguments(self, parser):
        parser.add_argument("--sil-ve-kur", action="store_true", help="Var olan içeriği silip tanıtım verisini kur.")

    def handle(self, *args, **opts):
        if not settings.DEBUG:
            raise CommandError("Yalnızca yerel geliştirmede (DEBUG) çalışır.")
        if not opts["sil_ve_kur"]:
            raise CommandError("İçerik silinecek. Yedek aldıysanız --sil-ve-kur ile çalıştırın.")
        with transaction.atomic():
            self._sil()
            k = self._kisiler()
            self._kur(k)
        self.stdout.write(self.style.SUCCESS("Tanıtım verisi kuruldu."))

    def _sil(self):
        from apps.duyurular.models import Duyuru
        from apps.ekip.models import Degisiklik, Donem
        from apps.etkinlikler.models import Etkinlik
        from apps.formlar.models import Form, Yanit
        from apps.kaynaklar.models import Kaynak, SiraIstegi

        Yanit.objects.all().delete()
        Form.objects.all().delete()
        Duyuru.objects.all().delete()
        Etkinlik.objects.all().delete()
        SiraIstegi.objects.all().delete()
        Kaynak.objects.all().delete()
        Degisiklik.objects.all().delete()
        Donem.objects.all().delete()

    def _kisiler(self) -> dict:
        from apps.accounts.models import RolAtamasi

        Kullanici = get_user_model()
        bugun = timezone.localdate()
        sonuc = {}
        for anahtar, (ad, soyad, eposta, rol, gorev) in SAHTE_KISILER.items():
            k, yeni = Kullanici.objects.get_or_create(email=eposta, defaults={"first_name": ad, "last_name": soyad})
            if yeni:
                k.set_unusable_password()
                k.save()
            if not RolAtamasi.objects.etkin().filter(kullanici=k, rol=rol).exists():
                RolAtamasi.objects.create(kullanici=k, rol=rol, gorev_adi=gorev, baslangic=bugun - timedelta(days=60),
                                          bitis=bugun + timedelta(days=300))
            sonuc[anahtar] = k
        return sonuc

    # --- Akış ---------------------------------------------------------------------------

    def _kur(self, k):
        from apps.duyurular import servisler as duyuru
        from apps.duyurular.models import Etiket
        from apps.formlar import servisler as form
        from apps.formlar.models import AydinlatmaMetni, FormDurumu, KayitUsulu, Yanit
        from apps.onay import akis

        ed, yk = k["editor"], k["yk"]
        simdi = timezone.now()
        bugun = timezone.localtime().replace(minute=0, second=0, microsecond=0)

        def gun(fark: int, saat: int):
            """Bugünden ``fark`` gün sonra, yerel saatle ``saat``:00 (tanıtımda tam saatler)."""
            return (bugun + timedelta(days=fark)).replace(hour=saat)

        yayinlar = []  # (duyuru, kaç gün önce yayımlandı): gündem tek güne yığılmasın
        metin = AydinlatmaMetni.guncel()
        saklama = metin.saklama_gun

        def yayimla(nesne):
            return akis.onayla(yk, akis.onaya_gonder(ed, nesne))

        def yanit(f, i, gun_once, **alanlar):
            v = kisi(i)
            cevaplar = {a["id"]: v[a["id"]] for a in f.alanlar["alanlar"] if a["id"] in v}
            cevaplar.update(alanlar.pop("cevaplar", {}))
            # Saat, oluşturma sırasıyla ilerler: yanıt numarası (geliş sırası) gönderim saatiyle aynı sırada olur.
            sonraki = f.yanitlar.count()
            return Yanit.objects.create(form=f, cevaplar=cevaplar, aydinlatma_surumu=metin, tekil_deger=v["eposta"],
                                        gonderim=simdi - timedelta(days=gun_once) + timedelta(minutes=sonraki * 37),
                                        **alanlar)

        # 1) Geçmiş söyleşi: kapanmış kayıt formu, katılım işaretli; memnuniyet anketi açık
        soylesi = duyuru.kaydet_duyuru(
            ed,
            {"baslik": "Konuşma tanıma üzerine söyleşi", "etiket": Etiket.ETKINLIK,
             "ozet": "Türkçe konuşma tanıma sistemlerinin bugünü ve yarını üzerine bir söyleşi; kayıtlar kapandı.",
             "govde": "<p>Konuğumuzla Türkçe konuşma tanımadaki veri sorunlarını ve açık veri kümelerinin önemini "
                      "konuştuk. Katılan herkese teşekkürler; memnuniyet anketimize katılırsanız sevinir.</p>"},
            etkinlik_bilgisi={"baslangic": gun(-14, 15), "bitis": gun(-14, 17),
                              "yer": "Mühendislik Fakültesi, Konferans Salonu", "cevrim_ici": False,
                              "harita_baglantisi": HARITA},
            kapak=kapak(3, "soylesi.png"),
        )
        yayimla(soylesi)
        yayinlar.append((soylesi, 26))
        soylesi_kayit = form.kaydet_form(ed, {
            "baslik": "Konuşma tanıma söyleşisi kaydı", "etkinlik": soylesi.etkinlik, "kayit_usulu": KayitUsulu.ILK_GELEN,
            "kontenjan": 60, "aydinlatma_metni": metin, "saklama_gun": saklama, "tekil_alan": "eposta"})
        yayimla(soylesi_kayit)
        for i in range(14):
            yanit(soylesi_kayit, i, 20 - i // 3, durum="kabul", katilim="katilmadi" if i in (2, 7) else "katildi")
        soylesi_kayit.durum = FormDurumu.KAPALI
        soylesi_kayit.kapanis = simdi - timedelta(days=15)
        soylesi_kayit.save()
        anket = form.kaydet_form(ed, {
            "baslik": "Söyleşi memnuniyet anketi", "etkinlik": soylesi.etkinlik, "kayit_usulu": KayitUsulu.ANKET,
            "aydinlatma_metni": metin, "saklama_gun": 365, "coklu_yanit": False, "tekil_alan": "",
            "alanlar": {"surum": 1, "alanlar": [
                {"id": "genel", "tur": "olcek", "etiket": "Söyleşiyi genel olarak nasıl buldunuz?", "zorunlu": True,
                 "en_az": 1, "en_cok": 5, "etiket_en_az": "Hiç beğenmedim", "etiket_en_cok": "Çok beğendim"},
                {"id": "konu", "tur": "coklu_secim", "etiket": "Sonraki etkinliklerde hangi konuları görmek istersiniz?",
                 "zorunlu": False, "secenekler": ["Dil modelleri", "Konuşma işleme", "Veri etiketleme", "Kariyer"], "diger": True},
                {"id": "oneri", "tur": "uzun_metin", "etiket": "Önerileriniz", "zorunlu": False},
            ]}})
        yayimla(anket)
        for i, (puan, konu, oneri) in enumerate([
            (5, ["Dil modelleri"], "Uygulamalı bir atölye de olsun."), (4, ["Konuşma işleme", "Kariyer"], ""),
            (5, ["Veri etiketleme"], "Salon biraz küçüktü."), (3, ["Dil modelleri"], ""), (4, ["Kariyer"], "Teşekkürler!"),
        ]):
            Yanit.objects.create(form=anket, aydinlatma_surumu=metin, gonderim=simdi - timedelta(days=13 - i),
                                 cevaplar={"genel": puan, "konu": konu, "oneri": oneri})

        # 2) Yaklaşan atölye: kapak, harita, metin içi görsel ve PDF; kontenjan doldu, yedek liste
        gorsel_adresi = duyuru.metin_gorseli_kaydet(ed, grafik("bolumler.png"))
        program = duyuru.metin_belgesi_kaydet(ed, pdf([
            "Dogal dil islemeye giris atolyesi - Program", "",
            "14.00  Acilis ve tanisma", "14.15  Metin on isleme: temizleme, belirtecleme",
            "15.00  Ara", "15.15  Basit bir duygu analizi modeli", "16.15  Soru ve cevap"], "program.pdf"))
        atolye = duyuru.kaydet_duyuru(
            ed,
            {"baslik": "Doğal dil işlemeye giriş atölyesi", "etiket": Etiket.ETKINLIK,
             "ozet": "Python ile metin ön işleme ve basit bir duygu analizi modeli. Ön bilgi gerekmez; dizüstü bilgisayarınızı getirin.",
             "govde": "<p>Doğal dil işlemeye yeni başlayanlar için uygulamalı bir atölye. Gerçek bir Türkçe ürün yorumu "
                      "veri kümesiyle metni temizleyecek, belirteçlere ayıracak ve basit bir duygu analizi modeli kuracağız.</p>"
                      "<h2>Kimler katılabilir?</h2><ul><li>Python'a az da olsa aşina olan herkes</li>"
                      "<li>Bölüm ve sınıf fark etmez</li></ul>"
                      f'<figure><img src="{gorsel_adresi}" alt=""><figcaption>Geçen dönem atölyelerimize katılanların '
                      "bölümleri: en çok bilgisayar mühendisliği, ardından istatistik ve dilbilim.</figcaption></figure>"
                      f'<p>Ayrıntılı programı indirebilirsiniz: <a href="{program}">Atölye programı (PDF)</a></p>'
                      "<blockquote><p>Kontenjan sınırlıdır; kontenjan dolunca yeni kayıtlar yedek listeye alınır.</p></blockquote>"},
            etkinlik_bilgisi={"baslangic": gun(10, 14), "bitis": gun(10, 17),
                              "yer": "Mühendislik Fakültesi, D-101", "cevrim_ici": False, "harita_baglantisi": HARITA},
            kapak=kapak(7, "atolye.png"),
        )
        yayimla(atolye)
        yayinlar.append((atolye, 8))
        atolye_kayit = form.kaydet_form(ed, {
            "baslik": "Doğal dil işlemeye giriş atölyesi kaydı", "etkinlik": atolye.etkinlik, "kayit_usulu": KayitUsulu.ILK_GELEN,
            "kontenjan": 20, "aydinlatma_metni": metin, "saklama_gun": saklama, "tekil_alan": "eposta",
            "kapanis": gun(9, 23),
            "tesekkur_mesaji": "Kaydınız alındı! Atölyeden bir gün önce hatırlatma için duyuru grubumuzu takip edin.",
            "tesekkur_baglantisi": "https://chat.whatsapp.com/ornek"})
        yayimla(atolye_kayit)
        # 2 ve 7 numaralı kişiler söyleşiye kayıt olup gelmemişti: tabloda "daha önce katılmadı" notu çıkar.
        for sira, i in enumerate([2, 15, 16, 7, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 0, 1, 3, 4, 5, 6]):
            yanit(atolye_kayit, i, 6 - sira // 4, durum="kabul" if sira < 20 else "yedek")

        # 3) Hackathon: çevrim içi, başvuru usulü
        hackathon = duyuru.kaydet_duyuru(
            ed,
            {"baslik": "Türkçe doğal dil işleme hackathonu", "etiket": Etiket.ETKINLIK,
             "ozet": "48 saatte Türkçe metinler için açık kaynak bir araç geliştiriyoruz. Takımlar başvuruyla seçilecek.",
             "govde": "<p>Üç kişilik takımlar halinde ya da tek başınıza başvurabilirsiniz; takımı olmayanları eşleştiriyoruz. "
                      "Başvurular kapandıktan sonra değerlendirme sonuçları e-postayla bildirilecek.</p>"},
            etkinlik_bilgisi={"baslangic": gun(30, 10), "bitis": gun(32, 18),
                              "yer": "Google Meet", "cevrim_ici": True},
            kapak=kapak(11, "hackathon.png"),
        )
        yayimla(hackathon)
        yayinlar.append((hackathon, 3))
        basvuru = form.kaydet_form(ed, {
            "baslik": "Hackathon başvurusu", "etkinlik": hackathon.etkinlik, "kayit_usulu": KayitUsulu.BASVURU,
            "kontenjan": 30, "aydinlatma_metni": metin, "saklama_gun": saklama, "tekil_alan": "eposta",
            "kapanis": gun(20, 23)})
        yayimla(basvuru)
        for i, durum in enumerate(["kabul", "kabul", "basvurdu", "yedek", "basvurdu", "ret", "kabul", "basvurdu"]):
            yanit(basvuru, i + 8, 3 - i // 3, durum=durum)

        # 4) Üyelik kaydı (sitedeki "Üye kayıt formu" düğmesi: /kayit/uyelik-kaydi/)
        uyelik = form.kaydet_form(ed, {
            "baslik": "Üyelik kaydı", "kayit_usulu": KayitUsulu.ILK_GELEN, "aydinlatma_metni": metin,
            "saklama_gun": saklama, "coklu_yanit": False, "tekil_alan": "eposta",
            "aciklama": "Fırat Üniversitesine kayıtlı her öğrenci üye olabilir. Formu bir kez doldurmanız yeterli.",
            "tesekkur_mesaji": "Üyelik kaydınızı yaptınız! Duyurularımızı kaçırmamak için topluluk grubuna katılın.",
            "tesekkur_baglantisi": "https://chat.whatsapp.com/ornek"})
        yayimla(uyelik)
        for i in range(11):
            yanit(uyelik, i, 25 - 2 * i, durum="kabul")

        # 5) Duyuru, çağrı, yayın; panelde bekleyenler
        uye_duyurusu = yayimla(duyuru.kaydet_duyuru(ed, {
            "baslik": "2026–2027 dönemi üye kayıtları başladı", "etiket": Etiket.DUYURU,
            "ozet": "Yeni dönemde topluluğumuza katılmak isteyenler sitedeki üye kayıt formunu çevrim içi doldurabilir.",
            "govde": "<p>Üye kayıt formuna sitenin Hakkımızda bölümündeki <strong>Üye kayıt formu</strong> düğmesinden "
                     "ulaşabilirsiniz. Kayıttan sonra topluluk grubumuzun bağlantısını göreceksiniz.</p>"}))
        yayinlar.append((uye_duyurusu, 30))
        gonullu = yayimla(duyuru.kaydet_duyuru(ed, {
            "baslik": "Veri etiketleme gönüllüleri arıyoruz", "etiket": Etiket.CAGRI,
            "ozet": "Türkçe haber metinleri için hazırladığımız veri kümesinde etiketleme yapacak gönüllüler arıyoruz.",
            "govde": "<p>Haftada iki saat ayırabilecek gönüllüler arıyoruz; etiketleme kılavuzu ve kısa bir eğitim veriyoruz. "
                     "Katkı verenlerin adları veri kümesinin teşekkür bölümünde yer alacak.</p>"}))
        yayinlar.append((gonullu, 12))
        bildiri = yayimla(duyuru.kaydet_duyuru(ed, {
            "baslik": "Varlık tanıma bildirimiz kabul edildi", "etiket": Etiket.YAYIN,
            "ozet": "Türkçe haber metinlerinde varlık tanıma üzerine hazırladığımız bildiri kabul edildi.",
            "govde": "<p>Üyelerimizin hazırladığı bildiri, Kaynaklar sayfasındaki <em>Yayınlar</em> bölümünde; BibTeX kaydını "
                     "oradan kopyalayabilirsiniz.</p>"}))
        yayinlar.append((bildiri, 5))
        bekleyen = duyuru.kaydet_duyuru(ed, {
            "baslik": "Okuma grubu: Türkçe dil modelleri", "etiket": Etiket.ETKINLIK,
            "ozet": "Bu ay Türkçe için eğitilmiş açık dil modellerini anlatan makaleleri tartışıyoruz.",
            "govde": "<p>Okunacak makalelerin listesi kayıt olanlara gönderilecek.</p>"},
            etkinlik_bilgisi={"baslangic": gun(17, 19), "yer": "Google Meet", "cevrim_ici": True})
        akis.onaya_gonder(ed, bekleyen)
        duzeltme = duyuru.kaydet_duyuru(ed, {
            "baslik": "Proje takımlarına katılım çağrısı", "etiket": Etiket.CAGRI,
            "ozet": "Dönemin proje takımları için başvurular açıldı.", "govde": "<p>Ayrıntılar yakında.</p>"})
        akis.duzeltme_iste(yk, akis.onaya_gonder(ed, duzeltme), "Son başvuru tarihini ve takımların konularını da yazalım.")
        mukerrer = duyuru.kaydet_duyuru(ed, {
            "baslik": "Tanışma toplantısı", "etiket": Etiket.DUYURU, "ozet": "Yeni dönemin ilk toplantısı.",
            "govde": "<p>Herkesi bekliyoruz.</p>"})
        yayimla(mukerrer)
        yayinlar.append((mukerrer, 1))
        duyuru.silme_istegi_gonder(ed, mukerrer, "Bu duyuru üye kayıtları duyurusuyla aynı; ikisinden biri yeter.")

        # Tanıtım için yayın tarihleri geçmişe yayılır (onay bugün verildi; gündem tek güne yığılmasın).
        from apps.duyurular.models import Duyuru

        for d, gun_once in yayinlar:
            Duyuru.objects.filter(pk=d.pk).update(yayin_tarihi=simdi - timedelta(days=gun_once, hours=gun_once % 5))
        self._kaynaklar(k, yayimla)
        self._ekip(k)

    def _kaynaklar(self, k, yayimla):
        from apps.kaynaklar import servisler as kaynak
        from apps.kaynaklar.models import Tur
        from apps.onay import akis

        ed = k["editor"]
        liste = [
            dict(tur=Tur.YAYIN, baslik="Türkçe haber metinlerinde varlık tanıma için açık bir veri kümesi",
                 bilgi="Elif Demir, Ahmet Çelik, Zeynep Kaya · Örnek Doğal Dil İşleme Konferansı, 2026",
                 aciklama="Türkçe haber metinlerinde kişi, kurum ve yer adlarını işaretleyen 20 bin cümlelik bir veri kümesi "
                          "ve bu veri kümesiyle eğitilmiş temel modellerin karşılaştırması.",
                 baglantilar=[{"ad": "Kod", "url": "https://github.com/ornek/trhaber-ner"}],
                 bibtex="@inproceedings{demir2026trhaber,\n  title     = {T{\\\"u}rk{\\c{c}}e Haber Metinlerinde Varl{\\i}k Tan{\\i}ma},\n"
                        "  author    = {Demir, Elif and {\\c{C}}elik, Ahmet and Kaya, Zeynep},\n"
                        "  booktitle = {{\\\"O}rnek Do{\\u{g}}al Dil {\\.I}{\\c{s}}leme Konferans{\\i}},\n  year      = {2026}\n}",
                 pdf_dosyasi=pdf(["Turkce haber metinlerinde varlik tanima", "", "Ornek bildiri metni (tanitim)."], "bildiri.pdf")),
            dict(tur=Tur.YAYIN, baslik="Türkçe ürün yorumlarında duygu analizi: kural tabanlı ve öğrenmeli yöntemler",
                 bilgi="Büşra Şahin, Can Öztürk · Örnek Bilişim Dergisi, 2025",
                 aciklama="Aynı veri üzerinde sözlük tabanlı bir yöntemle iki öğrenmeli modeli karşılaştırıyoruz.",
                 baglantilar=[{"ad": "Makale", "url": "https://ornek.org/makale"}],
                 bibtex="@article{sahin2025duygu,\n  title   = {T{\\\"u}rk{\\c{c}}e {\\\"U}r{\\\"u}n Yorumlar{\\i}nda Duygu Analizi},\n"
                        "  author  = {{\\c{S}}ahin, B{\\\"u}{\\c{s}}ra and {\\\"O}zt{\\\"u}rk, Can},\n  journal = {{\\\"O}rnek Bili{\\c{s}}im Dergisi},\n  year    = {2025}\n}"),
            dict(tur=Tur.VERI_KUMESI, baslik="TrHaber-NER", bilgi="20 bin etiketli haber cümlesi · 8 MB · CC BY 4.0",
                 aciklama="Kişi, kurum ve yer etiketleri; eğitim, doğrulama ve test bölmeleriyle.",
                 baglantilar=[{"ad": "GitHub", "url": "https://github.com/ornek/trhaber-ner"},
                              {"ad": "Hugging Face", "url": "https://huggingface.co/datasets/ornek/trhaber-ner"}]),
            dict(tur=Tur.VERI_KUMESI, baslik="TrYorum-1K", bilgi="1000 etiketli ürün yorumu · 2 MB · CC BY 4.0",
                 aciklama="Olumlu, olumsuz ve nötr etiketli, atölyelerde kullandığımız küçük bir veri kümesi.",
                 baglantilar=[{"ad": "Kaggle", "url": "https://www.kaggle.com/datasets/ornek/tryorum"}]),
            dict(tur=Tur.ARAC, baslik="metintemiz", bilgi="Türkçe metin temizleme için Python paketi · MIT",
                 aciklama="Türkçe karakterleri, büyük-küçük harf dönüşümünü ve sosyal medya metinlerindeki gürültüyü doğru ele alır.",
                 baglantilar=[{"ad": "GitHub", "url": "https://github.com/ornek/metintemiz"},
                              {"ad": "Belgeler", "url": "https://ornek.org/metintemiz"}]),
            dict(tur=Tur.ARAC, baslik="Etiketçi", bilgi="Tarayıcıda çalışan veri etiketleme aracı · Apache 2.0",
                 aciklama="Gönüllülerin varlık ve duygu etiketlemesi yapabildiği, sunucu gerektirmeyen bir arayüz.",
                 baglantilar=[{"ad": "GitHub", "url": "https://github.com/ornek/etiketci"}]),
        ]
        for v in liste:
            dosya = v.pop("pdf_dosyasi", None)
            yayimla(kaynak.kaydet_kaynak(ed, v, pdf=dosya))
        akis.onaya_gonder(ed, kaynak.kaydet_kaynak(ed, dict(
            tur=Tur.ARAC, baslik="Hece", bilgi="Türkçe heceleme kütüphanesi · MIT",
            aciklama="Sözcükleri Türkçe hece kurallarına göre böler.", baglantilar=[{"ad": "GitHub", "url": "https://github.com/ornek/hece"}])))
        yayinlar = list(kaynak.yayindakiler(Tur.VERI_KUMESI).values_list("pk", flat=True))
        kaynak.sira_istegi_gonder(ed, Tur.VERI_KUMESI, yayinlar[::-1])

    def _ekip(self, k):
        from apps.ekip import servisler as ekip
        from apps.ekip.models import GrupTuru

        ed, yk = k["editor"], k["yk"]
        bugun = timezone.localdate()
        donem = ekip.donem_olustur(yk, "2026–2027", bugun - timedelta(days=60), bugun + timedelta(days=300))
        for ad, tur, kisiler in [
            ("Akademik Danışman", GrupTuru.DANISMAN, [("Dr. Zeynep Kaya", "Akademik Danışman")]),
            ("Yönetim", GrupTuru.YONETIM, [("Can Öztürk", "Sayman")]),
            ("İletişim Birimi", GrupTuru.BIRIM, [("Elif Demir", "Birim Sorumlusu"), ("Kerem Yıldız", "Üye")]),
        ]:
            grup = ekip.grup_kaydet(yk, donem, ad, tur)
            for kisi_adi, gorev in kisiler:
                ekip.kisi_kaydet(yk, grup, {"ad": kisi_adi, "gorev": gorev, "yayin_onayi_tarihi": bugun})
        # Sitede ekip sayfası gerçek veri gelene kadar ekip.json'dan gelir: değişiklik onay bekler.
        ekip.onaya_gonder(ed, donem, "2026–2027 dönemi ekibi (tanıtım)")
