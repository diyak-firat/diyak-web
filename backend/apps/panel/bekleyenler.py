"""Bir kişinin onayını bekleyen işler: ana ekrandaki "Onay bekleyenler" tablosu ve akşam özeti (ozet.py) aynı
listeyi kullanır. Kişi yalnızca rolünün yetki verdiği işleri görür (onay: Yönetim Kurulu; silme istekleri:
Başkan ve Başkan Yardımcısı).
"""

from django.urls import reverse


def _satir(tur, baslik, adres, kisi, zaman, nesne=None) -> dict:
    return {"tur": tur, "baslik": baslik, "adres": adres, "kisi": kisi, "zaman": zaman, "nesne": nesne}


def onay_satirlari(k, kaynak: dict | None = None, blog: dict | None = None) -> list[dict] | None:
    """Türü ne olursa olsun tek liste, en eski en üstte. Kişi onay veremiyor ve silme isteklerini de
    karara bağlayamıyorsa None (ana ekranda bölüm hiç görünmez)."""
    from apps.accounts.yetki import baskan_veya_yardimcisi_mi, onaylayabilir_mi
    from apps.duyurular.models import Durum, Duyuru, SilmeIstegi, SilmeIstegiDurumu
    from apps.ekip.models import Degisiklik, DegisiklikDurumu
    from apps.formlar.models import Form, FormDurumu

    from .blog import ana_ekran_ozeti as blog_ozeti
    from .kaynaklar import ana_ekran_ozeti as kaynak_ozeti

    yk = onaylayabilir_mi(k)
    baskan = baskan_veya_yardimcisi_mi(k)
    if not yk and not baskan:
        return None
    kaynak = kaynak if kaynak is not None else kaynak_ozeti(k)
    blog = blog if blog is not None else blog_ozeti(k)
    satirlar = []
    if yk:
        satirlar += [
            _satir("Duyuru", d.baslik, reverse("panel:duyuru", args=[d.pk]), d.olusturan, d.guncelleme)
            for d in Duyuru.objects.filter(durum=Durum.ONAY_BEKLIYOR).select_related("olusturan")
        ]
        satirlar += [
            _satir("Form", f.baslik, reverse("panel:form", args=[f.pk]), f.olusturan, f.guncelleme)
            for f in Form.objects.filter(durum=FormDurumu.ONAY_BEKLIYOR).select_related("olusturan")
        ]
        ekip = Degisiklik.objects.filter(durum=DegisiklikDurumu.ONAY_BEKLIYOR).select_related("olusturan").first()
        if ekip is not None:
            satirlar.append(
                _satir("Ekip değişikliği", ekip.ozet, reverse("panel:ekip_degisiklik", args=[ekip.pk]), ekip.olusturan, ekip.guncelleme)
            )
    satirlar += [_satir("Kaynak", x.baslik, reverse("panel:kaynak", args=[x.pk]), x.olusturan, x.guncelleme) for x in kaynak["kaynak_bekleyenler"]]
    satirlar += [_satir("Blog yazısı", y.baslik, reverse("panel:blog_yazi", args=[y.pk]), y.olusturan, y.guncelleme) for y in blog["blog_bekleyenler"]]
    satirlar += [
        _satir("Sıralama isteği", i.baslik, reverse("panel:kaynak_sira_istegi", args=[i.pk]), i.isteyen, i.olusturma)
        for i in kaynak["sira_istekleri"]
    ]
    if baskan:
        satirlar += [
            _satir("Silme isteği · duyuru", i.duyuru.baslik, reverse("panel:duyuru", args=[i.duyuru_id]), i.isteyen, i.olusturma)
            for i in SilmeIstegi.objects.filter(durum=SilmeIstegiDurumu.BEKLIYOR).select_related("duyuru", "isteyen")
        ]
    satirlar += [
        _satir("Silme isteği · kaynak", i.kaynak.baslik, reverse("panel:kaynak", args=[i.kaynak_id]), i.isteyen, i.olusturma)
        for i in kaynak["kaynak_silme_istekleri"]
    ]
    satirlar += [
        _satir("Silme isteği · blog", i.yazi.baslik, reverse("panel:blog_yazi", args=[i.yazi_id]), i.isteyen, i.olusturma)
        for i in blog["blog_silme_istekleri"]
    ]
    return sorted(satirlar, key=lambda r: r["zaman"])
