#!/usr/bin/env python3
"""Panel Yardım sayfalarının ekran görüntülerini SAHTE veriyle üretir (A6).

Repo kökünde çalıştırılır; yalnızca Python'un kendi kütüphanelerini, Docker'ı ve Firefox'u kullanır:

    python3 araclar/yardim_goruntuleri.py            # tüm görüntüler
    python3 araclar/yardim_goruntuleri.py form-adim1 # yalnızca adı verilenler
    python3 araclar/yardim_goruntuleri.py --kesif    # her sayfanın tamamı (seçici bulmak için)

Ne yapar:
1. Aynı PostgreSQL'de ayrı bir veritabanı (diyak_yardim) açar; yerel geliştirme verisine dokunmaz.
2. Panelin bir kopyasını bu veritabanıyla 127.0.0.1:8001'de başlatır, sahte veriyi kurar
   (backend/apps/panel/management/commands/yardim_ornek_verisi.py).
3. Firefox'u başsız ve Marionette ile açar, her görüntü için ilgili sahte kişinin oturumuyla sayfayı
   açar ve yalnızca istenen ekran parçasının görüntüsünü alır.
4. Görüntüleri backend/apps/panel/static/panel/yardim/ altına yazar ve kopyayı durdurur.

Görüntülerde gerçek kişi veya gerçek yanıt bulunmaz (AGENTS.md).
"""

import base64
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "backend/apps/panel/static/panel/yardim"
PORT = 8001
ADRES = f"http://localhost:{PORT}"
KONTEYNER = "diyak-yardim"
VERITABANI = "diyak_yardim"

# ad: (kişi, yol, ekran parçasının CSS seçicisi, hazırlık betiği veya None)
# Kişiler: baskan, yk, editor, danisman, teknik (yardim_ornek_verisi.KISILER).
GORUNTULER = {}


def gorunt(ad, kisi, yol, secici, hazirla=None):
    GORUNTULER[ad] = (kisi, yol, secici, hazirla)


# --- Çekilecek görüntüler ---------------------------------------------------------------
# Yollar sahte verideki ilk kayıtların kimliklerini kullanır; veri her seferinde aynı sırayla kurulur.
# Sahte veri (yardim_ornek_verisi): duyuru 1 yayında etkinlik (kayıt formu 1, 12 yanıt), 2 onay bekleyen
# etkinlik, 3 düzeltme istenmiş çağrı, 4 silme isteği bekleyen; form 2 üyelik kaydı, 3 onay bekleyen anket.
ETKINLIK_SEC = (
    "const e=document.querySelector('[name=etiket]'); e.value='etkinlik';"
    "e.dispatchEvent(new Event('change',{bubbles:true}));"
)
ADIM2 = "[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Ayarlar')).click()"

ETKINLIK_DOLDUR = ETKINLIK_SEC + (
    "const d=(n,v)=>{const a=document.querySelector(`[name=${n}]`); a.value=v; a.dispatchEvent(new Event('input',{bubbles:true}));};"
    "d('baslik','Doğal dil işlemeye giriş atölyesi'); d('etkinlik_baslangic','2026-12-11T14:00');"
    "d('etkinlik_bitis','2026-12-11T16:00'); d('etkinlik_yer','Mühendislik Fakültesi, D-101');"
    "d('etkinlik_harita','https://maps.app.goo.gl/ornek');"
)
SEKME3 = "document.querySelector('#sekme-dugme-paylasim').click()"

gorunt("ana-onay-bekleyenler", "baskan", "/", "section[aria-labelledby=onay-bekleyenler]")
gorunt("ana-acik-formlar", "baskan", "/", "section[aria-labelledby=acik-formlar]")
gorunt("duyuru-etkinlik-bilgisi", "editor", "/duyurular/yeni/", ".etkinlik-alanlari", ETKINLIK_DOLDUR)
gorunt("duyuru-editor-cubugu", "editor", "/duyurular/yeni/", ".editor-cubuk")
gorunt("duyuru-kayit-formu", "baskan", "/duyurular/1/", "section[aria-labelledby=kayit-formu]")
gorunt("duyuru-geri-cek", "editor", "/duyurular/2/", ".geri-cek-kutusu")
gorunt("duyuru-duzeltme-notu", "editor", "/duyurular/3/", "main .bilgi")
gorunt("duyuru-onay", "baskan", "/duyurular/2/", "section[aria-labelledby=onay]")
gorunt("silme-istegi-karar", "baskan", "/duyurular/4/", ".onay-kutusu")
# Görüntü kısa kalsın diye yalnızca ilk iki soru kartı bırakılır (sayfadaki görünüm, kayıt yapılmaz).
IKI_SORU = "document.querySelectorAll('.soru-kart').forEach((k, i) => { if (i > 1) k.remove(); })"
gorunt("form-adim1", "editor", "/formlar/yeni/", "#sekme-sorular", IKI_SORU)
gorunt("form-adim2", "editor", "/formlar/yeni/", "#sekme-ayarlar", ADIM2)
gorunt("form-paylas", "baskan", "/formlar/1/", "section[aria-labelledby=paylas]", SEKME3)
gorunt("form-kontrol-listesi", "baskan", "/formlar/3/", "section[aria-labelledby=onay]")
gorunt("yanit-tablosu", "baskan", "/formlar/1/yanitlar/", ".icerik")
gorunt("ekip", "editor", "/ekip/", ".icerik")
gorunt("kaynak-liste", "editor", "/kaynaklar/", "section[aria-labelledby=tur-yayin]")
gorunt("kaynak-sira", "editor", "/kaynaklar/sira/yayin/", ".sira-listesi")
# Blog: imleci kod bloğuna koyar, dil listesi görünsün.
KOD_BLOGUNA = (
    "const c=document.querySelector('.editor-yuzey pre code'); document.querySelector('.tiptap').focus();"
    "const r=document.createRange(); r.setStart(c.firstChild, 3); r.collapse(true);"
    "const s=getSelection(); s.removeAllRanges(); s.addRange(r);"
)
gorunt("blog-kod-blogu", "editor", "/blog/1/", "[data-editor]", KOD_BLOGUNA)
gorunt("kullanicilar", "baskan", "/kullanicilar/", ".icerik")
gorunt("davet", "baskan", "/kullanicilar/davet/", "main form.ust-bosluk")

def calistir(komut, **kw):
    return subprocess.run(komut, check=True, text=True, capture_output=True, cwd=KOK, **kw)


def kopyayi_baslat():
    subprocess.run(["docker", "rm", "-f", KONTEYNER], capture_output=True)
    subprocess.run(["docker", "compose", "exec", "-T", "db", "createdb", "-U", "diyak", VERITABANI], capture_output=True, cwd=KOK)
    calistir([
        "docker", "compose", "run", "-d", "--name", KONTEYNER, "-p", f"127.0.0.1:{PORT}:8000",
        "-e", f"DB_NAME={VERITABANI}", "-e", "MEDIA_ROOT=/tmp/medya",
        "web", "sh", "-c",
        "python manage.py migrate -v0 && python manage.py yardim_ornek_verisi && python manage.py runserver 0.0.0.0:8000",
    ])
    for _ in range(120):
        try:
            with urllib.request.urlopen(f"{ADRES}/api/saglik/", timeout=2) as y:  # noqa: S310 — yerel adres
                if y.status == 200:
                    break
        except OSError:
            time.sleep(1)
    else:
        raise SystemExit("Panelin kopyası başlamadı: docker logs " + KONTEYNER)
    cikti = calistir(["docker", "exec", KONTEYNER, "python", "manage.py", "yardim_ornek_verisi", "--oturumlar"]).stdout
    return json.loads(cikti.strip().splitlines()[-1])


class Marionette:
    def __init__(self, port):
        for _ in range(60):
            try:
                self.s = socket.create_connection(("127.0.0.1", port))
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit("Firefox Marionette'e bağlanılamadı.")
        self.n = 0
        self._oku()

    def _oku(self):
        b = b""
        while b":" not in b:
            b += self.s.recv(1)
        uzunluk, kalan = b.split(b":", 1)
        while len(kalan) < int(uzunluk):
            kalan += self.s.recv(int(uzunluk) - len(kalan))
        return json.loads(kalan)

    def k(self, ad, prm=None):
        self.n += 1
        veri = json.dumps([0, self.n, ad, prm or {}]).encode()
        self.s.sendall(str(len(veri)).encode() + b":" + veri)
        cevap = self._oku()
        if cevap[2]:
            raise RuntimeError(cevap[2].get("message", cevap[2]))
        return cevap[3]

    def js(self, kod):
        return self.k("WebDriver:ExecuteScript", {"script": kod, "args": []})["value"]


def cek(adlar, oturumlar, kesif=False):
    profil = Path(tempfile.mkdtemp(prefix="yardim-ff-"))
    ff = subprocess.Popen(
        ["firefox", "--headless", "--no-remote", "--marionette", "--profile", str(profil), "--window-size=1280,3000"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        m = Marionette(2828)
        m.k("WebDriver:NewSession", {"capabilities": {}})
        m.k("WebDriver:SetWindowRect", {"width": 1280, "height": 3000})
        HEDEF.mkdir(parents=True, exist_ok=True)
        kesif_klasoru = Path(tempfile.gettempdir()) / "yardim-kesif"
        if kesif:
            kesif_klasoru.mkdir(exist_ok=True)
        for ad in adlar:
            kisi, yol, secici, hazirla = GORUNTULER[ad]
            m.k("WebDriver:Navigate", {"url": f"{ADRES}/api/saglik/"})
            m.k("WebDriver:DeleteAllCookies")
            m.k("WebDriver:AddCookie", {"cookie": {"name": "sessionid", "value": oturumlar[kisi], "path": "/"}})
            m.k("WebDriver:Navigate", {"url": ADRES + yol})
            if hazirla:
                m.js(hazirla)
                time.sleep(0.6)
            # Pencere görüntü için uzun tutulur; içerik alanı pencere boyuna esnemesin (alttaki boşluk).
            m.js(
                "document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0);"
                "document.querySelectorAll('.panel, .icerik').forEach(e => { e.style.minHeight = '0'; e.style.alignSelf = 'start'; });"
            )
            if kesif:
                veri = m.k("WebDriver:TakeScreenshot", {"full": True})["value"]
                dosya = kesif_klasoru / f"{ad}.png"
            else:
                oge = m.k("WebDriver:FindElement", {"using": "css selector", "value": secici})["value"]
                veri = m.k("WebDriver:TakeScreenshot", {"id": next(iter(oge.values()))})["value"]
                dosya = HEDEF / f"{ad}.png"
            dosya.write_bytes(base64.b64decode(veri))
            print("✓", dosya.relative_to(KOK) if not kesif else dosya)
        m.k("WebDriver:DeleteSession")
    finally:
        ff.terminate()
        ff.wait()
        shutil.rmtree(profil, ignore_errors=True)


def main():
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    kesif = "--kesif" in sys.argv
    bilinmeyen = [a for a in argumanlar if a not in GORUNTULER]
    if bilinmeyen:
        raise SystemExit("Bilinmeyen görüntü: " + ", ".join(bilinmeyen))
    if shutil.which("firefox") is None:
        raise SystemExit("Firefox bulunamadı.")
    oturumlar = kopyayi_baslat()
    try:
        cek(argumanlar or list(GORUNTULER), oturumlar, kesif)
    finally:
        subprocess.run(["docker", "rm", "-f", KONTEYNER], capture_output=True)


if __name__ == "__main__":
    main()
