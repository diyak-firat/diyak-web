#!/usr/bin/env python3
"""Yerel tanıtım sitesi: panelde yayımlanan içerik birkaç saniye içinde sitede görünür.

Repo kökünde, yerel panel açıkken (docker compose up -d) çalıştırılır:

    python3 araclar/yerel_site.py              # http://localhost:4400
    python3 araclar/yerel_site.py --port 4500

Ne yapar:
1. Siteyi panelin API'sinden derler (DIYAK_API=http://localhost:8000 npm run build).
2. frontend/dist/ klasörünü http://localhost:<port> adresinde sunar.
3. Birkaç saniyede bir /api/duyurular/, /api/kaynaklar/, /api/ekip/ yanıtlarına bakar; değiştiyse siteyi
   yeniden derler. Canlıda bunun yerine panel Cloudflare Pages'in deploy hook'unu çağırır (K-39);
   yerelde konteynerden bilgisayara gelen bağlantıyı güvenlik duvarı engelleyebildiği için yön terstir.

Yalnızca Python'un kendi kütüphanelerini ve npm'i kullanır. Ctrl+C ile durur.
"""

import argparse
import functools
import hashlib
import http.server
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ON_YUZ = KOK / "frontend"
API = os.environ.get("DIYAK_API", "http://localhost:8000")
UCLAR = ("/api/duyurular/", "/api/kaynaklar/", "/api/ekip/")


def parmak_izi() -> str | None:
    """API yanıtlarının özeti; panele ulaşılamazsa None."""
    ozet = hashlib.sha256()
    try:
        for uc in UCLAR:
            with urllib.request.urlopen(API + uc, timeout=5) as yanit:  # noqa: S310 — yerel adres
                ozet.update(yanit.read())
    except OSError:
        return None
    return ozet.hexdigest()


def derle() -> bool:
    print(time.strftime("%H:%M:%S"), "· site derleniyor…", flush=True)
    # Kayıt sayfaları yerelde panelin adresinde (canlıda sitenin alan adında, adres göreli kalır).
    ortam = {**os.environ, "DIYAK_API": API, "DIYAK_KAYIT_ADRESI": os.environ.get("DIYAK_KAYIT_ADRESI", API)}
    sonuc = subprocess.run(["npm", "run", "build"], cwd=ON_YUZ, env=ortam, capture_output=True, text=True)
    if sonuc.returncode != 0:
        print(sonuc.stdout[-2000:], sonuc.stderr[-2000:], sep="\n")
        print("  derleme başarısız; site önceki haliyle sunuluyor.", flush=True)
        return False
    print(time.strftime("%H:%M:%S"), "· site güncel.", flush=True)
    return True


def izle(aralik: float) -> None:
    son = parmak_izi()
    while True:
        time.sleep(aralik)
        simdiki = parmak_izi()
        if simdiki is not None and simdiki != son:
            print(time.strftime("%H:%M:%S"), "· panelde yayımlanan içerik değişti.", flush=True)
            if derle():
                son = simdiki


class Sunucu(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Tanıtımda tarayıcı eski sayfayı önbellekten göstermesin.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    ayrac = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ayrac.add_argument("--port", type=int, default=4400)
    ayrac.add_argument("--aralik", type=float, default=3.0, help="API'ye kaç saniyede bir bakılsın")
    secenek = ayrac.parse_args()
    if parmak_izi() is None:
        sys.exit(f"Panele ulaşılamadı ({API}). Önce: docker compose up -d")
    if not derle():
        sys.exit(1)
    threading.Thread(target=izle, args=(secenek.aralik,), daemon=True).start()
    isleyici = functools.partial(Sunucu, directory=str(ON_YUZ / "dist"))
    with http.server.ThreadingHTTPServer(("127.0.0.1", secenek.port), isleyici) as sunucu:
        print(f"Site: http://localhost:{secenek.port}  ·  panel: {API}  ·  durdurmak için Ctrl+C", flush=True)
        try:
            sunucu.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
