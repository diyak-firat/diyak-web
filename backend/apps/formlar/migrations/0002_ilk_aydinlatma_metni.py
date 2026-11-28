"""İlk aydınlatma metni: Fırat Üniversitesi "Öğrenci Topluluğu Üyesi İlgili Kişi Aydınlatma Metni".

Metin üniversitenin açık rıza sistemindeki PDF'ten aktarılmıştır (2026-11-28); tablolar düz metne
çevrilmiştir. Yalnızca kayıt ekler, var olan veriye dokunmaz. Geri alınırken yalnızca bu sürüme bağlı
form yoksa silinir (PROTECT).
"""

from datetime import date

from django.db import migrations

KAYNAK = "https://acikriza.firat.edu.tr:444/ar/?aref=116AE14A-45CE-4C4D-8CF8-DD4FC33C923A"

METIN = """\
Bu metin, Fırat Üniversitesi (Fırat Üniversitesi Merkez/Elazığ) tarafından, 6698 sayılı Kişisel Verilerin Korunması Kanunu'nun (bundan sonra "KVKK" olarak anılacaktır) 10. maddesi kapsamında kişisel verilerin işlenmesine ilişkin aydınlatma yükümlülüğünü yerine getirmek için hazırlanmıştır.

Hangi kişisel verilerinizi işliyoruz?
- Kimlik: adı soyadı, imza
- İletişim: telefon numarası
- Diğer (işlem): üniversite, bölüm ve program bilgisi, öğrenci numarası

Kişisel verilerinizi hangi metotlarla ve hukuki sebeplerle topluyoruz?
Veri toplama metotları: dijital olarak (yazılım, e-posta vb.) ve fiziksel olarak (doküman vb.).
Hukuki sebepler:
- 2547 sayılı Yükseköğretim Kanunu
- 6698 sayılı Kanun m. 5/2-ç (hukuki yükümlülük gereği zorunlu olması)
- Yükseköğretim Kurumları Mediko-Sosyal Sağlık, Kültür ve Spor İşleri Dairesi Uygulama Yönetmeliği
- Öğrenci Toplulukları Yönergesi

Kişisel verilerinizi hangi amaçlarla işliyor ve ne kadar saklıyoruz?
Veri işleme amacı: öğrenci topluluğu süreçlerinin yürütülmesi ve yönetilmesi.
Saklama süreleri:
- Faaliyet listesi: dijital olarak 10 yıl
- Üye kayıt listesi: dijital olarak 10 yıl, fiziksel olarak 10 yıl

Kişisel verilerinizi nerelere aktarıyoruz?
- Faaliyet listesi: faaliyetlerin mevzuata uygun yürütülmesi, yetkili kişi, kurum ve kuruluşlara bilgi verilmesi amacıyla yetkili kamu kurum ve kuruluşlarına fiziksel olarak (doküman vb.) veya KEP sistemiyle
- Üye kayıt listesi: yetkili kişi, kurum ve kuruluşlara bilgi verilmesi amacıyla yetkili kamu kurum ve kuruluşlarına fiziksel olarak (doküman vb.) veya KEP sistemiyle

Haklarınız
Tarafımızca işlenen kişisel verilerinize ilişkin olarak KVKK'nın 11. maddesi kapsamındaki taleplerinizi, Veri Sorumlusuna Başvuru Usul ve Esasları Hakkında Tebliğ'e uygun şekilde aşağıdaki iletişim kanalları üzerinden her zaman iletebilirsiniz.

İletişim bilgileri: Fırat Üniversitesi
KEP adresi: firatuniversitesi@firatuniversitesi.hs02.kep.tr
E-posta adresi: kvkk@firat.edu.tr
Adres: Fırat Üniversitesi Merkez/Elazığ"""


def ekle(apps, schema_editor):
    AydinlatmaMetni = apps.get_model("formlar", "AydinlatmaMetni")
    AydinlatmaMetni.objects.get_or_create(
        surum=1,
        defaults={
            "baslik": "Öğrenci Topluluğu Üyesi İlgili Kişi Aydınlatma Metni",
            "metin": METIN,
            "yururluk_tarihi": date(2026, 11, 28),
            "kaynak_adresi": KAYNAK,
            "saklama_gun": 3650,
        },
    )


def geri_al(apps, schema_editor):
    AydinlatmaMetni = apps.get_model("formlar", "AydinlatmaMetni")
    AydinlatmaMetni.objects.filter(surum=1, formlar__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("formlar", "0001_initial")]

    operations = [migrations.RunPython(ekle, geri_al)]
