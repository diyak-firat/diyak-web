from django import forms
from django.utils import timezone
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm


class GirisFormu(AuthenticationForm):
    username = forms.EmailField(label="E-posta", widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "username"}))
    password = forms.CharField(
        label="Şifre", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"})
    )

    error_messages = {
        "invalid_login": "E-posta veya şifre hatalı. Büyük/küçük harfe dikkat ederek yeniden deneyin.",
        "inactive": "Bu hesap kapatılmış.",
    }


class KodFormu(forms.Form):
    kod = forms.RegexField(
        label="Doğrulama kodu",
        regex=r"^\s*\d{6}\s*$",
        error_messages={"invalid": "Kod, telefon uygulamasındaki 6 haneli sayıdır."},
        widget=forms.TextInput(
            attrs={"inputmode": "numeric", "autocomplete": "one-time-code", "autofocus": True, "maxlength": 8}
        ),
    )

    def clean_kod(self) -> str:
        return self.cleaned_data["kod"].strip()


class SifreBelirlemeFormu(forms.Form):
    sifre1 = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="En az 12 karakter. Yaygın şifreler ve yalnızca rakamdan oluşan şifreler kabul edilmez.",
    )
    sifre2 = forms.CharField(
        label="Şifre (tekrar)", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )

    def clean(self):
        temiz = super().clean()
        if temiz.get("sifre1") and temiz.get("sifre1") != temiz.get("sifre2"):
            self.add_error("sifre2", "İki şifre aynı değil.")
        return temiz


class DavetKabulFormu(SifreBelirlemeFormu):
    field_order = ["ad", "soyad", "sifre1", "sifre2"]

    ad = forms.CharField(label="Ad", max_length=150)
    soyad = forms.CharField(label="Soyad", max_length=150)


class _RolAlanlari(forms.Form):
    rol = forms.ChoiceField(label="Rol")
    gorev_adi = forms.CharField(
        label="Görev adı",
        max_length=100,
        required=False,
        help_text="İsteğe bağlı, ör. İletişim Birimi. Davet ve rol atama yetkisini yalnızca Yönetim Kurulu "
        "rolündeki “Başkan” ve “Başkan Yardımcısı” görevleri verir.",
        widget=forms.TextInput(attrs={"list": "gorev-onerileri"}),
    )
    bitis = forms.DateField(
        label="Rolün bitişi",
        help_text="Bu gün dahil geçerlidir. Genellikle dönem sonu (bir sonraki Olağan Genel Kurul).",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def __init__(self, *args, roller=(), **kwargs):
        super().__init__(*args, **kwargs)
        from apps.accounts.models import Rol

        secenekler = [(r.value, r.label) for r in Rol if r.value in roller]
        # Birden çok seçenek varsa hiçbiri önceden seçili gelmez (yanlışlıkla Yönetim Kurulu atanmasın).
        self.fields["rol"].choices = secenekler if len(secenekler) == 1 else [("", "Seçin"), *secenekler]


class DavetFormu(_RolAlanlari):
    eposta = forms.EmailField(label="E-posta", help_text="Mümkünse üniversite e-postası.")

    field_order = ["eposta", "rol", "gorev_adi", "bitis"]


class RolAtamaFormu(_RolAlanlari):
    pass


class SifreDegistirmeFormu(PasswordChangeForm):
    error_messages = {
        **PasswordChangeForm.error_messages,
        # Bandit B105 yanlış alarm: bunlar şifre değil, hata mesajı.
        "password_incorrect": "Mevcut şifreniz hatalı. Yeniden girin.",  # nosec B105
        "password_mismatch": "İki yeni şifre aynı değil.",  # nosec B105
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Mevcut şifre"
        self.fields["new_password1"].label = "Yeni şifre"
        self.fields["new_password1"].help_text = (
            "En az 12 karakter. Yaygın şifreler ve yalnızca rakamdan oluşan şifreler kabul edilmez."
        )
        self.fields["new_password2"].label = "Yeni şifre (tekrar)"
        self.fields["new_password2"].help_text = "Yeni şifreyi bir kez daha yazın."


ETKINLIK_BICIMLERI = [("yuz_yuze", "Yüz yüze"), ("cevrim_ici", "Çevrim içi")]


class DuyuruFormu(forms.Form):
    """Duyuru düzenleme formu. Gövde editörden HTML gelir; sunucu kaydederken temizler."""

    baslik = forms.CharField(label="Başlık", max_length=140)
    etiket = forms.ChoiceField(label="Etiket")
    # Özet taslakta boş olabilir (kapak görseli gibi seçilen dosyalar kaybolmasın diye taslak kaydedilir);
    # onaya göndermek için zorunludur (Duyuru.eksikler).
    ozet = forms.CharField(
        label="Özet",
        required=False,
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Gündem listesinde başlığın altında görünür. En fazla 300 karakter. Onaya göndermek için gerekli.",
    )
    govde = forms.CharField(label="Metin", required=False, widget=forms.Textarea(attrs={"rows": 14}))
    kapak = forms.FileField(
        label="Kapak görseli", required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="İsteğe bağlı. JPEG, PNG veya WebP, en fazla 10 MB. Sunucuda küçültülür ve konum gibi gizli bilgileri (EXIF) silinir.",
    )
    kapak_alt = forms.CharField(
        label="Kapak görselinin alt yazısı", max_length=200, required=False,
        help_text="İsteğe bağlı. Görselin altında görünür, ör. “Atölyede bilgisayar başında çalışan öğrenciler”.",
    )
    kapak_kaldir = forms.BooleanField(label="Kapak görselini kaldır", required=False)
    etkinlik_bicimi = forms.ChoiceField(
        label="Biçim", required=False, initial=ETKINLIK_BICIMLERI[0][0], choices=ETKINLIK_BICIMLERI,
    )
    etkinlik_baslangic = forms.DateTimeField(
        label="Başlangıç",
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"],
    )
    etkinlik_bitis = forms.DateTimeField(
        label="Bitiş",
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"],
        help_text="İsteğe bağlı.",
    )
    etkinlik_yer = forms.CharField(
        label="Yer", max_length=200, required=False,
        help_text="Yüz yüzeyse salon veya adres; çevrim içiyse platform adı (ör. Google Meet).",
    )
    etkinlik_harita = forms.URLField(
        label="Harita bağlantısı", required=False, max_length=500, assume_scheme="https",
        help_text="İsteğe bağlı. Google Haritalar'da yeri bulun, “Paylaş”a basın, bağlantıyı kopyalayıp buraya "
        "yapıştırın. Sitede yer adına tıklayan ziyaretçi haritada açar.",
        widget=forms.URLInput(attrs={"placeholder": "https://maps.app.goo.gl/…"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.duyurular.models import Etiket

        self.fields["etiket"].choices = Etiket.choices

    def full_clean(self):
        """Form hatalıysa seçilen kapak görseli kaydedilmez; tarayıcı da dosyayı forma geri koymaz.
        Kişi görselin kaybolduğunu fark etsin diye bunu açıkça söyleriz."""
        super().full_clean()
        if self.is_bound and self._errors and self.files.get("kapak") and "kapak" not in self._errors:
            self.add_error("kapak", "Formda hata olduğu için seçtiğiniz görsel kaydedilmedi. Hataları düzeltip görseli yeniden seçin.")

    def clean(self):
        temiz = super().clean()
        from apps.duyurular.models import Etiket

        if temiz.get("etkinlik_bicimi") == "cevrim_ici":
            temiz["etkinlik_harita"] = ""  # çevrim içi etkinliğin haritası olmaz
        if temiz.get("etkinlik_harita"):
            from apps.etkinlikler.models import harita_baglantisi_dogrula

            try:
                harita_baglantisi_dogrula(temiz["etkinlik_harita"])
            except forms.ValidationError as hata:
                self.add_error("etkinlik_harita", hata)
        if temiz.get("etiket") == Etiket.ETKINLIK:
            zaman, yer = temiz.get("etkinlik_baslangic"), (temiz.get("etkinlik_yer") or "").strip()
            bitis = temiz.get("etkinlik_bitis")
            if (zaman or bitis) and not yer:
                self.add_error("etkinlik_yer", "Etkinliğin yerini yazın (salon adı veya çevrim içi platform).")
            if (yer or bitis) and not zaman:
                self.add_error("etkinlik_baslangic", "Etkinliğin başlangıç tarihini ve saatini girin.")
            if zaman and bitis and bitis < zaman:
                self.add_error("etkinlik_bitis", "Bitiş başlangıçtan önce olamaz.")
        return temiz

    def duyuru_verisi(self) -> dict:
        return {k: self.cleaned_data[k] for k in ("baslik", "etiket", "ozet", "govde", "kapak_alt")}

    def etkinlik_bilgisi(self) -> dict | None:
        zaman, yer = self.cleaned_data.get("etkinlik_baslangic"), (self.cleaned_data.get("etkinlik_yer") or "").strip()
        if not (zaman and yer):
            return None
        return {
            "baslangic": zaman,
            "bitis": self.cleaned_data.get("etkinlik_bitis"),
            "yer": yer,
            "cevrim_ici": self.cleaned_data.get("etkinlik_bicimi") == "cevrim_ici",
            "harita_baglantisi": self.cleaned_data.get("etkinlik_harita") or "",
        }


class SilmeIstegiFormu(forms.Form):
    gerekce = forms.CharField(
        label="Neden silinmeli?",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Başkan ve Başkan Yardımcısı isteği bu açıklamayla birlikte görür.",
    )


class DuzeltmeFormu(forms.Form):
    not_ = forms.CharField(
        label="Neyin düzeltilmesi gerekiyor?",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Not hazırlayan kişiye panelde gösterilir.",
    )


class DonemFormu(forms.Form):
    ad = forms.CharField(label="Dönem adı", max_length=40, help_text="ör. 2026–2027")
    baslangic = forms.DateField(label="Başlangıç", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    bitis = forms.DateField(
        label="Bitiş", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        help_text="Genellikle bir sonraki Olağan Genel Kurul.",
    )
    baslangic_icerigi = forms.ChoiceField(
        label="Nasıl başlasın?",
        widget=forms.RadioSelect,
        choices=[
            ("kopyala", "Önceki dönemin gruplarını ve kişilerini kopyala (sonra düzenlersiniz)"),
            ("varsayilan", "Sitedeki bölümlerle boş başlat (Akademik Danışman, Yönetim, dört birim)"),
            ("bos", "Tamamen boş başlat"),
        ],
        initial="kopyala",
    )


class GrupFormu(forms.Form):
    ad = forms.CharField(label="Grup adı", max_length=120, help_text="ör. İletişim Birimi")
    tur = forms.ChoiceField(label="Tür")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.ekip.models import GrupTuru

        self.fields["tur"].choices = GrupTuru.choices


class KisiFormu(forms.Form):
    ad = forms.CharField(label="Ad soyad", max_length=150)
    gorev = forms.CharField(label="Görev", max_length=100, help_text="ör. Başkan, Birim Sorumlusu, Üye")
    birim = forms.CharField(
        label="Fakülte / bölüm", max_length=200, required=False, help_text="Akademik danışman için."
    )
    eposta = forms.EmailField(label="E-posta", required=False)
    foto = forms.FileField(
        label="Fotoğraf",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="JPEG, PNG veya WebP, en fazla 10 MB. Kare kırpılır; konum gibi gizli bilgiler silinir.",
    )
    foto_kaldir = forms.BooleanField(label="Fotoğrafı kaldır", required=False)
    yayin_onayi = forms.BooleanField(
        label="Kişinin yayın için yazılı onayı alındı",
        required=False,
        help_text="İşaretli değilse kişi sitede görünmez (KVKK). Onay belgesini topluluk dosyasında saklayın.",
    )

    def __init__(self, *args, danisman: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.ekip.models import BAGLANTI_TURLERI, YALNIZCA_DANISMAN

        for tur, ad in BAGLANTI_TURLERI.items():
            if tur in YALNIZCA_DANISMAN and not danisman:
                continue
            self.fields[f"baglanti_{tur}"] = forms.URLField(
                label=ad, required=False, max_length=300, assume_scheme="https",
                widget=forms.URLInput(attrs={"placeholder": "https://…"}),
            )

    def baglanti_alanlari(self):
        return [self[a] for a in self.fields if a.startswith("baglanti_")]

    def clean(self):
        temiz = super().clean()
        for ad, deger in list(temiz.items()):
            if ad.startswith("baglanti_") and deger and not deger.startswith("https://"):
                self.add_error(ad, "Adres https:// ile başlamalı.")
        return temiz

    def kisi_verisi(self, onceki_onay_tarihi=None) -> dict:
        from django.utils import timezone

        v = self.cleaned_data
        return {
            "ad": v["ad"],
            "gorev": v["gorev"],
            "birim": v["birim"],
            "eposta": v["eposta"],
            "baglantilar": {
                a.removeprefix("baglanti_"): d for a, d in v.items() if a.startswith("baglanti_") and d
            },
            "yayin_onayi_tarihi": (onceki_onay_tarihi or timezone.localdate()) if v["yayin_onayi"] else None,
        }


class EkipOnayFormu(forms.Form):
    ozet = forms.CharField(
        label="Değişikliği bir cümleyle özetleyin",
        max_length=300,
        help_text="Yönetim Kurulu onay ekranında görür. ör. “İletişim Birimi'ne iki yeni üye eklendi.”",
    )


_TARIH_SAAT = {
    "widget": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
    "input_formats": ["%Y-%m-%dT%H:%M"],
}


class FormAyarFormu(forms.Form):
    """Form oluşturucu: ayarlar ve soruların JSON tanımı (PANEL.md §7). Kurallar modelde denetlenir."""

    baslik = forms.CharField(label="Başlık", max_length=200)
    aciklama = forms.CharField(
        label="Açıklama", max_length=2000, required=False, widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Formun başında görünür. Düz metin.",
    )
    etkinlik = forms.ModelChoiceField(
        label="Bağlı etkinlik", queryset=None, required=False, empty_label="Etkinliğe bağlı değil",
        help_text="Bağlıysa sitede etkinlik duyurusunun altında “Kayıt ol” / “Başvur” düğmesi çıkar.",
    )
    acilis = forms.DateTimeField(label="Açılış", required=False, help_text="Boşsa onaylanınca açılır.", **_TARIH_SAAT)
    kapanis = forms.DateTimeField(
        label="Kapanış", required=False, help_text="Boşsa form elle kapatılana kadar açık kalır (ör. üyelik kaydı).",
        **_TARIH_SAAT,
    )
    kontenjan = forms.IntegerField(label="Kontenjan", required=False, min_value=1, help_text="Boşsa sınırsız.")
    kayit_usulu = forms.ChoiceField(
        label="Form türü",
        help_text="Son düğme türe göre “Kayıt ol”, “Başvur” veya “Gönder” olur. Anket sitede “Kayıt ol” düğmesi "
        "çıkarmaz ve kontenjan almaz; etkinlik sonrası memnuniyet formu için Anket seçin.",
    )
    coklu_yanit = forms.BooleanField(
        label="Aynı kişiden birden çok yanıt kabul et", required=False,
        help_text="Yanlış dolduran kişi yeniden gönderebilir; kontenjanda en son yanıtı sayılır.",
    )
    tekil_alan = forms.CharField(
        label="Aynı kişiyi tanıyan alan", required=False, max_length=20, widget=forms.Select,
        help_text="Zorunlu bir e-posta veya kısa metin sorusu. Katılım notu da buna göre eşleşir.",
    )
    aydinlatma_metni = forms.ModelChoiceField(label="Aydınlatma metni", queryset=None, empty_label=None)
    saklama_gun = forms.IntegerField(
        label="Saklama süresi (gün)", min_value=1, required=False,
        help_text="Boşsa aydınlatma metnindeki süre (3650 gün = 10 yıl). Daha uzun olamaz.",
    )
    acik_riza_gerekli = forms.BooleanField(
        label="Açık rıza sor", required=False,
        help_text="Aydınlatma metninin kapsamadığı bir izin için (ör. fotoğraf paylaşımı). Kutu isteğe bağlıdır; "
        "işaretlemeyen de formu gönderebilir, yanıtlarda kimin izin verdiği görünür.",
    )
    acik_riza_metni = forms.CharField(
        label="Açık rıza cümlesi", required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 2}),
        help_text="ör. “Etkinlikte çekilen ve beni gösteren fotoğrafların topluluğun sosyal medya hesaplarında paylaşılmasına izin veriyorum.”",
    )
    tesekkur_mesaji = forms.CharField(
        label="Kayıt sonrası mesaj", max_length=300, required=False,
        help_text="ör. “Üyelik kaydınızı yaptınız!”. Boşsa türe göre “Kaydınız alındı.”, “Başvurunuz alındı.” "
        "veya “Yanıtınız için teşekkürler.” görünür.",
    )
    tesekkur_baglantisi = forms.URLField(
        label="Kayıt sonrası bağlantı", max_length=500, required=False, assume_scheme="https",
        help_text="İsteğe bağlı, ör. WhatsApp grubu. Yalnızca formu gönderen kişi görür; yanında kopyalama düğmesi olur.",
        widget=forms.URLInput(attrs={"placeholder": "https://chat.whatsapp.com/…"}),
    )
    sahipler = forms.ModelMultipleChoiceField(
        label="Form sahipleri", queryset=None, widget=forms.CheckboxSelectMultiple, required=False,
        help_text="Yanıtları görür, formu erken kapatabilir. Kimse seçilmezse formu hazırlayan sahip olur.",
    )
    kapak = forms.FileField(label="Kapak görseli", required=False, help_text="JPEG, PNG veya WebP; en fazla 10 MB.")
    kapak_kaldir = forms.BooleanField(label="Kapak görselini kaldır", required=False)
    alanlar = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, etkinlikler=None, sahip_adaylari=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.formlar.models import AydinlatmaMetni, KayitUsulu

        self.fields["etkinlik"].queryset = etkinlikler
        self.fields["etkinlik"].label_from_instance = lambda e: f"{e.ad} · {timezone.localtime(e.baslangic):%d.%m.%Y %H:%M}"
        self.fields["aydinlatma_metni"].queryset = AydinlatmaMetni.objects.all()
        self.fields["kayit_usulu"].choices = KayitUsulu.choices
        self.fields["sahipler"].queryset = sahip_adaylari
        self.fields["sahipler"].label_from_instance = lambda k: k.get_full_name() or k.email

    def clean_alanlar(self):
        import json

        metin = self.cleaned_data.get("alanlar") or ""
        try:
            return json.loads(metin)
        except ValueError:
            raise forms.ValidationError("Sorular okunamadı; sayfayı yenileyip tekrar deneyin.") from None

    def clean(self):
        temiz = super().clean()
        if temiz.get("acik_riza_gerekli") and not (temiz.get("acik_riza_metni") or "").strip():
            self.add_error("acik_riza_metni", "Açık rıza sorulacaksa kutunun yanındaki cümleyi yazın.")
        return temiz

    def ayarlar(self) -> dict:
        v = dict(self.cleaned_data)
        for anahtar in ("kapak", "kapak_kaldir", "sahipler"):
            v.pop(anahtar, None)
        return v


class FormOnayFormu(forms.Form):
    """Onay kontrol listesi (PANEL.md §8): hepsi işaretlenmeden form onaylanmaz."""

    gerekli = forms.BooleanField(label="İstenen bilgiler etkinlik için gerçekten gerekli; gereksiz kişisel veri istenmiyor.")
    ozel_nitelikli = forms.BooleanField(label="Özel nitelikli veri (sağlık, din, TC kimlik no vb.) sorulmuyor.")
    aydinlatma = forms.BooleanField(label="Aydınlatma metni doğru ve güncel.")
    saklama = forms.BooleanField(label="Saklama süresi makul.")
    sahipler = forms.BooleanField(label="Form sahipleri doğru kişiler; kayıt sonrası bağlantı (varsa) doğru adres.")


class FormEkiFormu(forms.Form):
    ad = forms.CharField(label="Görünen ad", max_length=150, help_text="ör. “Katılım koşulları”")
    dosya = forms.FileField(
        label="PDF",
        help_text="Yalnızca PDF, en fazla 10 MB.",
        widget=forms.FileInput(attrs={"accept": "application/pdf,.pdf", "data-dosya-secici": "", "data-dugme": "PDF seç", "data-yuklu": "PDF seçilmedi"}),
    )


BAGLANTI_ADI_ONERILERI = ["PDF", "Kod", "GitHub", "Hugging Face", "Kaggle", "Belgeler", "Proje sayfası", "arXiv"]


class KaynakFormu(forms.Form):
    """Kaynak düzenleme (K-36). Bağlantılar sabit 6 satırdır; JavaScript gerekmez, boş satırlar atlanır."""

    tur = forms.ChoiceField(label="Tür")
    baslik = forms.CharField(label="Başlık", max_length=200)
    bilgi = forms.CharField(
        label="Bilgi satırı",
        max_length=300,
        help_text="Sitede başlığın altındaki gri satır. Bölümleri “ · ” ile ayırın.",
    )
    aciklama = forms.CharField(
        label="Açıklama",
        required=False,
        max_length=1500,
        widget=forms.Textarea(attrs={"rows": 5}),
        help_text="İsteğe bağlı. Birkaç cümlelik özet: ne yapıldı, ne işe yarar. Yalnızca sitedeki Kaynaklar sayfasında "
        "görünür, ana sayfada görünmez. Paragrafları boş satırla ayırın.",
    )
    bibtex = forms.CharField(
        label="BibTeX",
        required=False,
        max_length=5000,
        widget=forms.Textarea(attrs={"rows": 7, "spellcheck": "false", "class": "kod-alani"}),
        help_text="İsteğe bağlı. Kaydı olduğu gibi yapıştırın; sitede açılır kutuda ve kopyalama düğmesiyle görünür.",
    )
    pdf = forms.FileField(label="PDF", required=False, help_text="İsteğe bağlı. Yalnızca PDF, en fazla 10 MB. Sitede indirme bağlantısı olur.")
    pdf_adi = forms.CharField(label="PDF bağlantısının adı", max_length=40, required=False, initial="PDF")
    pdf_kaldir = forms.BooleanField(label="Yüklü PDF'i kaldır", required=False)

    ORNEKLER = {
        "yayin": "Yazarlar · Konferans veya dergi, yıl",
        "veri_kumesi": "Kısa açıklama · Boyut · Lisans",
        "arac": "Kısa açıklama · Lisans",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.kaynaklar.dogrula import EN_FAZLA_BAGLANTI
        from apps.kaynaklar.models import Tur

        self.fields["tur"].choices = Tur.choices
        self.fields["bilgi"].widget.attrs["placeholder"] = self.ORNEKLER["yayin"]
        self.satir_sayisi = EN_FAZLA_BAGLANTI
        for i in range(EN_FAZLA_BAGLANTI):
            self.fields[f"bag_ad_{i}"] = forms.CharField(
                label=f"{i + 1}. bağlantının adı", max_length=40, required=False,
                widget=forms.TextInput(attrs={"list": "baglanti-adlari", "placeholder": "ör. GitHub"}),
            )
            self.fields[f"bag_url_{i}"] = forms.CharField(
                label=f"{i + 1}. bağlantının adresi", max_length=500, required=False,
                widget=forms.URLInput(attrs={"placeholder": "https://…", "inputmode": "url"}),
            )

    @property
    def dolu_satir_sayisi(self) -> int:
        """Dolu son satırın sırası; ondan sonraki ilk boş satır da açık gösterilir."""
        dolu = [i for i in range(self.satir_sayisi) if self[f"bag_ad_{i}"].value() or self[f"bag_url_{i}"].value()]
        return dolu[-1] + 1 if dolu else 0

    def baglanti_satirlari(self):
        return [(self[f"bag_ad_{i}"], self[f"bag_url_{i}"]) for i in range(self.satir_sayisi)]

    def clean(self):
        from apps.kaynaklar.dogrula import aciklama_dogrula, baglantilari_dogrula, bibtex_dogrula

        temiz = super().clean()
        baglantilar = []
        for i in range(self.satir_sayisi):
            ad, url = (temiz.get(f"bag_ad_{i}") or "").strip(), (temiz.get(f"bag_url_{i}") or "").strip()
            if not ad and not url:
                continue
            if not ad or not url:
                self.add_error(f"bag_ad_{i}" if not ad else f"bag_url_{i}", "Bağlantının hem adını hem adresini yazın.")
                continue
            try:
                baglantilar += baglantilari_dogrula([{"ad": ad, "url": url}])
            except forms.ValidationError as hata:
                self.add_error(f"bag_url_{i}", hata)
        temiz["baglantilar"] = baglantilar
        try:
            temiz["bibtex"] = bibtex_dogrula(temiz.get("bibtex", ""))
            temiz["aciklama"] = aciklama_dogrula(temiz.get("aciklama", ""))
        except forms.ValidationError as hata:
            self.add_error("bibtex", hata)
        return temiz

    def kaynak_verisi(self) -> dict:
        t = self.cleaned_data
        return {
            "tur": t["tur"], "baslik": t["baslik"], "bilgi": t["bilgi"], "aciklama": t.get("aciklama", ""), "baglantilar": t["baglantilar"],
            "bibtex": t["bibtex"], "pdf_adi": t.get("pdf_adi") or "PDF",
        }


class SiraIstegiReddiFormu(forms.Form):
    not_ = forms.CharField(
        label="Neden reddediyorsunuz?",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Not isteği gönderen kişiye panelde gösterilir.",
    )



class AydinlatmaFormu(forms.Form):
    baslik = forms.CharField(label="Başlık", max_length=200)
    metin = forms.CharField(
        label="Metin",
        widget=forms.Textarea(attrs={"rows": 16}),
        help_text="Düz metin; boş satırlar paragraf olur. Formun sonunda ziyaretçiye olduğu gibi gösterilir.",
    )
    yururluk_tarihi = forms.DateField(
        label="Yürürlük tarihi",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        input_formats=["%Y-%m-%d"],
        help_text="Yeni formlarda varsayılan olarak bugün yürürlükte olan en yeni sürüm seçilir.",
    )
    kaynak_adresi = forms.URLField(
        label="Resmî metnin adresi", required=False, max_length=500, assume_scheme="https",
        help_text="İsteğe bağlı. Ör. üniversitenin açık rıza sistemindeki metin. Formda “Metnin resmî kaynağı” bağlantısı olur.",
    )
    saklama_gun = forms.IntegerField(
        label="Saklama süresi (gün)", min_value=1, max_value=36500,
        help_text="Bu metinle toplanan yanıtlar en fazla bu kadar saklanır; formun saklama süresi bunu aşamaz. 3650 gün = 10 yıl.",
    )


class YaziFormu(forms.Form):
    """Blog yazısı düzenleme formu (K-40). Gövde editörden HTML gelir; sunucu kaydederken temizler."""

    baslik = forms.CharField(label="Başlık", max_length=160)
    ozet = forms.CharField(
        label="Özet",
        required=False,
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Blog listesinde başlığın altında görünür. En fazla 300 karakter. Onaya göndermek için gerekli.",
    )
    yazar = forms.CharField(
        label="Yazar", max_length=120, required=False,
        help_text="İsteğe bağlı. Sitede yazının başında görünür; yalnızca kişinin onayıyla yazın (KVKK).",
    )
    konular = forms.CharField(
        label="Konular", max_length=200, required=False,
        help_text="İsteğe bağlı. Virgülle ayırın, en fazla 5; ör. “NLP, Türkçe, Transformer”. Blog sayfasında konuya göre süzme yapılır.",
        widget=forms.TextInput(attrs={"list": "konu-onerileri", "autocomplete": "off"}),
    )
    makale_baslik = forms.CharField(label="Makalenin adı", max_length=300, required=False)
    makale_yazarlar = forms.CharField(
        label="Yazarları", max_length=300, required=False,
        widget=forms.TextInput(attrs={"placeholder": "ör. A. Vaswani, N. Shazeer, …"}),
    )
    makale_yer = forms.CharField(
        label="Yayımlandığı yer", max_length=150, required=False,
        widget=forms.TextInput(attrs={"placeholder": "ör. NeurIPS, ACL, arXiv"}),
    )
    makale_yil = forms.IntegerField(label="Yıl", required=False, min_value=1900, max_value=2100)
    makale_baglanti = forms.URLField(
        label="Bağlantı", required=False, max_length=500, assume_scheme="https",
        widget=forms.URLInput(attrs={"placeholder": "https://arxiv.org/abs/… veya https://doi.org/…"}),
    )
    govde = forms.CharField(label="Metin", required=False, widget=forms.Textarea(attrs={"rows": 18}))
    kapak = forms.FileField(
        label="Kapak görseli", required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="İsteğe bağlı. JPEG, PNG veya WebP, en fazla 10 MB. Sunucuda küçültülür ve konum gibi gizli bilgileri (EXIF) silinir.",
    )
    kapak_alt = forms.CharField(
        label="Kapak görselinin alt yazısı", max_length=200, required=False,
        help_text="İsteğe bağlı. Görselin altında görünür, ör. “Modelin mimari şeması (makaleden)”.",
    )
    kapak_kaldir = forms.BooleanField(label="Kapak görselini kaldır", required=False)

    def full_clean(self):
        """Form hatalıysa seçilen kapak görseli kaydedilmez; kişi fark etsin diye açıkça söylenir."""
        super().full_clean()
        if self.is_bound and self._errors and self.files.get("kapak") and "kapak" not in self._errors:
            self.add_error("kapak", "Formda hata olduğu için seçtiğiniz görsel kaydedilmedi. Hataları düzeltip görseli yeniden seçin.")

    def clean_konular(self):
        from apps.blog.models import konulari_duzenle

        try:
            return konulari_duzenle(self.cleaned_data.get("konular") or "")
        except forms.ValidationError as hata:
            raise forms.ValidationError(hata.message_dict["konular"]) from hata

    def clean_makale_baglanti(self):
        adres = (self.cleaned_data.get("makale_baglanti") or "").strip()
        if adres and not adres.lower().startswith("https://"):
            raise forms.ValidationError("Bağlantı https:// ile başlamalı.")
        return adres

    def yazi_verisi(self) -> dict:
        alanlar = (
            "baslik", "ozet", "govde", "kapak_alt", "yazar", "konular",
            "makale_baslik", "makale_yazarlar", "makale_yer", "makale_yil", "makale_baglanti",
        )
        return {k: self.cleaned_data[k] for k in alanlar}
