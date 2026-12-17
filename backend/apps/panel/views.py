"""Giriş, 2FA ve davet kabul ekranları (PANEL.md §3, §9)."""

from base64 import b32encode

import segno
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.template.loader import render_to_string
from django.utils import timezone
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST
from django_otp import login as otp_login
from django_otp import match_token
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts import servisler
from apps.accounts.yetki import panel_kullanicisi_mi
from apps.denetim.kayit import kaydet
from apps.denetim.models import Eylem

from .cihaz import cihazi_tani
from .erisim import ikinci_adim_adresi, onayli_cihazi_var, panel_gerekli
from .eposta import gonder
from .kota import Oncelik
from .forms import DavetKabulFormu, GirisFormu, KodFormu, SifreBelirlemeFormu
from .middleware import OTURUM_DOLDU

SONRAKI = "panel_sonraki"
DAVET = "panel_davet"
SIFRE_BAGLANTISI = "panel_sifre_baglantisi"


def _sonraki_adres(request) -> str:
    adres = request.session.pop(SONRAKI, "")
    if adres and url_has_allowed_host_and_scheme(adres, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return adres
    if panel_kullanicisi_mi(request.user):
        return reverse("panel:ana")
    if request.user.is_staff:
        return reverse("admin:index")
    return reverse("panel:ana")


@never_cache
@sensitive_post_parameters("password")
def giris(request):
    if request.user.is_authenticated:
        if request.user.is_verified():
            return redirect(_sonraki_adres(request))
        return redirect(ikinci_adim_adresi(request.user))
    oturum_doldu = request.session.pop(OTURUM_DOLDU, False)
    form = GirisFormu(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        sonraki = request.GET.get("next", "")
        login(request, form.get_user())
        request.session[SONRAKI] = sonraki
        return redirect(ikinci_adim_adresi(request.user))
    return render(request, "panel/giris.html", {"form": form, "oturum_doldu": oturum_doldu})


def _sifre_asamasi_gecilmis(request):
    """2FA ekranları yalnızca şifre adımını geçmiş ama henüz doğrulanmamış oturuma açılır."""
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    if request.user.is_verified():
        return redirect(_sonraki_adres(request))
    return None


@never_cache
def iki_adim(request):
    if (yonlendir := _sifre_asamasi_gecilmis(request)) is not None:
        return yonlendir
    if not onayli_cihazi_var(request.user):
        return redirect("panel:kurulum")
    form = KodFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cihaz = match_token(request.user, form.cleaned_data["kod"])
        if cihaz is not None:
            otp_login(request, cihaz)
            kaydet(Eylem.GIRIS, kullanici=request.user)
            yanit = redirect(_sonraki_adres(request))
            cihazi_tani(request, yanit, request.user)
            return yanit
        kaydet(Eylem.BASARISIZ_GIRIS, kullanici=request.user, ayrinti={"asama": "iki_adim"})
        form.add_error("kod", "Kod hatalı veya süresi geçmiş. Uygulamadaki güncel kodu girin.")
    return render(request, "panel/iki_adim.html", {"form": form})


@never_cache
def kurulum(request):
    """İlk girişte TOTP kurulumu. Onaylı cihazı olan kullanıcı buraya giremez."""
    if (yonlendir := _sifre_asamasi_gecilmis(request)) is not None:
        return yonlendir
    if onayli_cihazi_var(request.user):
        return redirect("panel:iki_adim")
    cihaz = TOTPDevice.objects.filter(user=request.user, confirmed=False).first()
    if cihaz is None:
        cihaz = TOTPDevice.objects.create(user=request.user, name="Telefon", confirmed=False)
    form = KodFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if cihaz.verify_token(form.cleaned_data["kod"]):
            cihaz.confirmed = True
            cihaz.save(update_fields=["confirmed"])
            otp_login(request, cihaz)
            kaydet(Eylem.GIRIS, kullanici=request.user, ayrinti={"ilk_kurulum": True})
            yanit = redirect(_sonraki_adres(request))
            cihazi_tani(request, yanit, request.user, uyar=False)
            return yanit
        form.add_error("kod", "Kod doğrulanamadı. Uygulamaya eklediğiniz hesabın güncel kodunu girin.")
    return render(
        request,
        "panel/kurulum.html",
        {
            "form": form,
            "karekod": segno.make(cihaz.config_url, error="m").png_data_uri(scale=5, border=2),
            "anahtar": b32encode(cihaz.bin_key).decode("ascii").rstrip("="),
        },
    )


@require_POST
def cikis(request):
    logout(request)
    return redirect("panel:giris")


@never_cache
def davet(request, token: str):
    """Bağlantıdaki belirteç oturuma alınır ve adres çubuğundan silinir (Referer ile sızmasın)."""
    if servisler.davet_bul(token) is None:
        return render(request, "panel/davet_gecersiz.html", status=404)
    if request.user.is_authenticated:
        logout(request)
    request.session[DAVET] = token
    return redirect("panel:davet_kabul")


@never_cache
@sensitive_post_parameters("sifre1", "sifre2")
def davet_kabul(request):
    token = request.session.get(DAVET, "")
    davet_kaydi = servisler.davet_bul(token)
    if davet_kaydi is None:
        request.session.pop(DAVET, None)
        return render(request, "panel/davet_gecersiz.html", status=404)
    form = DavetKabulFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            kullanici = servisler.daveti_kullan(
                token, form.cleaned_data["sifre1"], form.cleaned_data["ad"], form.cleaned_data["soyad"]
            )
        except ValidationError as hata:
            form.add_error("sifre1", hata)
        else:
            request.session.pop(DAVET, None)
            login(request, kullanici, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("panel:kurulum")
    return render(request, "panel/davet_kabul.html", {"form": form, "davet": davet_kaydi})


@never_cache
def sifre_baglantisi(request, token: str):
    """Davetteki gibi: belirteç oturuma alınır ve adres çubuğundan silinir."""
    if servisler.sifre_baglantisi_bul(token) is None:
        return render(request, "panel/sifre_gecersiz.html", status=404)
    if request.user.is_authenticated:
        logout(request)
    request.session[SIFRE_BAGLANTISI] = token
    return redirect("panel:sifre_belirle")


@never_cache
@sensitive_post_parameters("sifre1", "sifre2")
def sifre_belirle(request):
    token = request.session.get(SIFRE_BAGLANTISI, "")
    kayit = servisler.sifre_baglantisi_bul(token)
    if kayit is None:
        request.session.pop(SIFRE_BAGLANTISI, None)
        return render(request, "panel/sifre_gecersiz.html", status=404)
    form = SifreBelirlemeFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            kullanici = servisler.sifreyi_belirle(token, form.cleaned_data["sifre1"])
        except ValidationError as hata:
            form.add_error("sifre1", hata)
        else:
            request.session.pop(SIFRE_BAGLANTISI, None)
            metin = render_to_string("panel/eposta/sifre_degisti.txt", {"zaman": timezone.localtime()})
            gonder("DİYAK Panel: şifreniz değiştirildi", metin, [kullanici.email], Oncelik.KRITIK)
            messages.success(request, "Şifreniz belirlendi. E-postanız ve yeni şifrenizle giriş yapın.")
            return redirect("panel:giris")
    return render(request, "panel/sifre_belirle.html", {"form": form, "kayit": kayit})


def _taslak_satirlari(duyurular, kaynaklar, yazilar) -> list[dict] | None:
    from .bekleyenler import _satir

    if duyurular is None:
        return None
    satirlar = [_satir("Duyuru", d.baslik, reverse("panel:duyuru", args=[d.pk]), None, d.guncelleme, d) for d in duyurular]
    satirlar += [_satir("Kaynak", x.baslik, reverse("panel:kaynak", args=[x.pk]), None, x.guncelleme, x) for x in kaynaklar]
    satirlar += [_satir("Blog yazısı", y.baslik, reverse("panel:blog_yazi", args=[y.pk]), None, y.guncelleme, y) for y in yazilar]
    return sorted(satirlar, key=lambda r: r["zaman"], reverse=True)


@panel_gerekli()
def ana(request):
    from apps.accounts.models import RolAtamasi
    from apps.accounts.yetki import icerik_hazirlayabilir_mi, teknik_mi
    from apps.duyurular.models import Durum, Duyuru

    from . import kota
    from .bekleyenler import onay_satirlari
    from .blog import ana_ekran_ozeti as blog_ozeti
    from .formlar import ana_ekran_formlari
    from .kaynaklar import ana_ekran_ozeti as kaynak_ozeti

    k = request.user
    kaynak = kaynak_ozeti(k)
    blog = blog_ozeti(k)
    taslaklarim = (
        Duyuru.objects.filter(olusturan=k, durum__in=[Durum.TASLAK, Durum.ONAY_BEKLIYOR]).order_by("-guncelleme")
        if icerik_hazirlayabilir_mi(k)
        else None
    )
    return render(
        request,
        "panel/ana.html",
        {
            "acik_formlar": ana_ekran_formlari(k),
            "onay_satirlari": onay_satirlari(k, kaynak=kaynak, blog=blog),
            "taslak_satirlari": _taslak_satirlari(taslaklarim, kaynak["kaynak_taslaklarim"], blog["blog_taslaklarim"]),
            "rollerim": RolAtamasi.objects.etkin().filter(kullanici=k).order_by("rol"),
            "eposta_kotasi": kota.durum() if teknik_mi(k) else None,
        },
    )
