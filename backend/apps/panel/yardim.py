"""Panel içi Yardım (A6). Kısa bilgi ve rolüne göre süzülmüş görev anlatımları; her anlatım ayrı sayfa.

İçerik Django şablonlarındadır (templates/panel/yardim/). Ekran görüntüleri sahte veriyle alınır:
araclar/yardim_goruntuleri.py. Ekranların başlığındaki "Bu ekran nasıl kullanılır?" bağlantısı
_baglanti.html ile verilir.
"""

from dataclasses import dataclass
from typing import Callable

from django.http import Http404
from django.shortcuts import render

from apps.accounts import yetki
from apps.accounts.models import Rol, RolAtamasi

from .erisim import panel_gerekli


@dataclass(frozen=True)
class Anlatim:
    adres: str
    baslik: str
    ozet: str
    gorebilir: Callable


ANLATIMLAR = [
    Anlatim("etkinlik-duyurusu", "Etkinlik duyurusu ve kayıt formu",
            "Etkinliği duyurmak, kayıt formu bağlamak ve sitede “Kayıt ol” düğmesi çıkarmak.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("form-olusturma", "Form oluşturma",
            "Üç adımda form: sorular, form türü ve ayarlar, paylaşım bağlantısı ve karekod.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("onay-sureci", "Onaya gönderme, geri çekme, düzeltme",
            "Hazırladığınız içerik onaya gittikten sonra ne olur, nasıl geri alınır.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("yanitlar", "Yanıtları değerlendirme",
            "Kabul, yedek ve ret; katılım işaretleme; CSV ve kişi talebiyle silme.", yetki.icerigi_gorebilir_mi),
    Anlatim("onaylama", "Onaylama ve kontrol listesi",
            "Yönetim Kurulu için: onay ekranı, form kontrol listesi, düzeltme isteme.", yetki.onaylayabilir_mi),
    Anlatim("silme", "Silme isteği ve iptal",
            "Neyi kim siler, silme isteği nasıl gönderilir, yanıtı olan etkinlik neden iptal edilir.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("ekip-sayfasi", "Ekip sayfası ve yeni dönem",
            "Kişi ekleme, yazılı yayın onayı, yeni dönemi açma ve onaya gönderme.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("kaynaklar", "Kaynak ekleme ve sıralama",
            "Yayın, veri kümesi ve araç ekleme; sitedeki sırayı değiştirme.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("blog", "Blog yazısı ve kod blokları",
            "Makale özeti yazma, makale künyesi, konular; kod bloğu ekleme ve dilini seçme.", yetki.icerik_hazirlayabilir_mi),
    Anlatim("davet-ve-roller", "Davet ve rol verme",
            "Başkan ve Başkan Yardımcısı için: kişi davet etme, rol atama ve kaldırma.", yetki.kullanicilari_yonetebilir_mi),
]
ADRESLER = {a.adres: a for a in ANLATIMLAR}


@panel_gerekli()
def ana(request):
    k = request.user
    roller = RolAtamasi.objects.etkin().filter(kullanici=k).order_by("rol")
    return render(
        request,
        "panel/yardim/ana.html",
        {
            "anlatimlar": [a for a in ANLATIMLAR if a.gorebilir(k)],
            "rollerim": roller,
            "teknik": yetki.rolu_var(k, Rol.TEKNIK),
        },
    )


@panel_gerekli()
def anlatim(request, adres: str):
    # Anlatımlar herkese açıktır (gizli bilgi içermez); giriş sayfası yalnızca rolüne uygun olanları listeler.
    a = ADRESLER.get(adres)
    if a is None:
        raise Http404
    return render(request, f"panel/yardim/{adres}.html", {"anlatim": a, "rolune_uygun": a.gorebilir(request.user)})
