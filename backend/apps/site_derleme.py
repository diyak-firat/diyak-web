"""Sitenin yeniden derlenmesini isteme (deploy hook; PANEL.md §8, K-39).

Site panel içeriğini derleme sırasında okur (K-38); panelde yayına etki eden bir işlem olunca sitenin
yeniden derlenmesi gerekir. Bu işlemler zaten işlem kaydına yazıldığı için tetikleme tek yerden,
``denetim.kayit.kaydet`` içinden yapılır.

- Adres ``SITE_DERLEME_ADRESI`` ortam değişkenindedir (Cloudflare Pages deploy hook'u gizlidir; repoya
  girmez). Boşsa hiçbir şey yapılmaz.
- İstek, işlem veritabanına yazıldıktan sonra (``on_commit``) ve arka planda gönderilir; panelin yanıtını
  bekletmez, hata verirse yalnızca günlüğe yazılır.
- Art arda gelen işlemler birleşir: ilk işlem hemen derleme ister, ``SITE_DERLEME_PENCERESI`` saniye
  içindeki diğerleri için pencere bitince bir kez daha istenir. Sayaç önbellekte (Valkey) tutulur.
"""

import logging
import threading
import urllib.request
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache
from django.db import transaction

kayitci = logging.getLogger(__name__)
KILIT = "site_derleme:pencere"
BEKLEYEN = "site_derleme:bekleyen"


def iste() -> None:
    if settings.SITE_DERLEME_ADRESI:
        transaction.on_commit(_planla)


def _planla() -> None:
    pencere = settings.SITE_DERLEME_PENCERESI
    try:
        if cache.add(KILIT, 1, timeout=pencere):
            _arka_planda(_gonder)
        elif cache.add(BEKLEYEN, 1, timeout=pencere * 2):
            zamanlayici = threading.Timer(pencere, _bekleyeni_gonder)
            zamanlayici.daemon = True
            zamanlayici.start()
    except Exception:  # noqa: BLE001 — önbelleğe ulaşılamazsa birleştirmeden gönder
        kayitci.warning("Site derleme sayacına ulaşılamadı; birleştirme yapılmadan istendi.")
        _arka_planda(_gonder)


def _bekleyeni_gonder() -> None:
    try:
        cache.delete(BEKLEYEN)
        cache.set(KILIT, 1, timeout=settings.SITE_DERLEME_PENCERESI)
    except Exception:  # noqa: BLE001 — sayaç güncellenemese de derleme istenir
        kayitci.warning("Site derleme sayacı güncellenemedi.")
    _gonder()


def _arka_planda(is_) -> None:
    threading.Thread(target=is_, daemon=True).start()


def _gonder() -> None:
    adres = settings.SITE_DERLEME_ADRESI
    if urlparse(adres).scheme not in ("https", "http"):
        kayitci.error("SITE_DERLEME_ADRESI geçersiz; yalnızca http(s) adres kabul edilir.")
        return
    istek = urllib.request.Request(adres, data=b"{}", method="POST", headers={"Content-Type": "application/json"})
    try:
        # Adres yöneticinin verdiği ortam değişkenidir ve şeması yukarıda denetlenir.
        with urllib.request.urlopen(istek, timeout=10) as yanit:  # nosec B310
            kayitci.info("Site derlemesi istendi (HTTP %s).", yanit.status)
    except Exception as hata:  # noqa: BLE001 — derleme istenemese de panel çalışmaya devam eder
        # Adres gizli olduğu için günlüğe yazılmaz.
        kayitci.warning("Site derlemesi istenemedi: %s", type(hata).__name__)
