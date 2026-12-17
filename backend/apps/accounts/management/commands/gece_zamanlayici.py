"""Gece görevlerini her gün ``GECE_SAATI``'nde, akşam özetini ``OZET_SAATI``'nde (Türkiye saati) çalıştıran
süreç. Canlıda Compose'taki ``gece`` servisi bunu başlatır; sunucuda cron gerekmez.

    python manage.py gece_zamanlayici

Bir gece hata olursa günlüğe yazılır ve ertesi gece yeniden denenir. ``GECE_IZLEME_ADRESI`` verilmişse
(healthchecks.io benzeri; OPERASYON.md §5'teki yedek izlemesi gibi) her başarılı çalışmada o adrese,
hatada sonuna ``/fail`` eklenmiş adrese istek atılır. Beklenen saatte sinyal gelmezse servis haber verir;
böylece görevler sessizce durmaz.
"""

import logging
import time
import urllib.request
from datetime import datetime, timedelta
from datetime import time as dt_time
from urllib.parse import urlparse

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

kayitci = logging.getLogger(__name__)


def saati_coz(metin: str, ad: str = "GECE_SAATI") -> tuple[int, int]:
    try:
        saat, dakika = (int(p) for p in metin.strip().split(":"))
    except ValueError as hata:
        raise CommandError(f"{ad} SS:DD biçiminde olmalı (ör. 03:30), verilen: {metin!r}") from hata
    if not (0 <= saat < 24 and 0 <= dakika < 60):
        raise CommandError(f"{ad} geçersiz: {metin!r}")
    return saat, dakika


def sonraki_calisma(simdi: datetime, saat: int, dakika: int) -> datetime:
    """``simdi``den sonraki ilk ``saat:dakika`` (yerel saat). Tam o dakikadaysak ertesi gün."""
    yerel = timezone.localtime(simdi)
    gun = yerel.date()
    while True:
        hedef = timezone.make_aware(datetime.combine(gun, dt_time(saat, dakika)))
        if hedef > yerel:
            return hedef
        gun += timedelta(days=1)


def izlemeye_bildir(basarili: bool) -> None:
    adres = settings.GECE_IZLEME_ADRESI
    if not adres:
        return
    if urlparse(adres).scheme != "https":
        kayitci.error("GECE_IZLEME_ADRESI https ile başlamalı.")
        return
    if not basarili:
        adres = adres.rstrip("/") + "/fail"
    try:
        # Adres yöneticinin verdiği ortam değişkenidir ve şeması yukarıda denetlenir.
        with urllib.request.urlopen(adres, timeout=10):  # nosec B310
            pass
    except Exception as hata:  # noqa: BLE001 — izleme servisine ulaşılamaması görevleri etkilemez
        # Adres gizli bir anahtar içerir; günlüğe yazılmaz.
        kayitci.warning("İzleme servisine bildirilemedi: %s", type(hata).__name__)


def bir_kez_calistir() -> bool:
    try:
        call_command("gece_gorevleri")
    except Exception:  # noqa: BLE001 — süreç durmasın, ertesi gece yeniden denensin
        kayitci.exception("Gece görevleri başarısız oldu.")
        izlemeye_bildir(False)
        return False
    izlemeye_bildir(True)
    return True


def siradaki(simdi: datetime, gorevler: list) -> tuple:
    """``(ad, (saat, dakika), calistir)`` listesinden ilk çalışacak olan: ``(hedef, ad, calistir)``."""
    return min(
        ((sonraki_calisma(simdi, saat, dakika), ad, calistir) for ad, (saat, dakika), calistir in gorevler),
        key=lambda g: g[0],
    )


def ozet_calistir() -> bool:
    """Akşam özeti; hata olursa günlüğe yazılır, ertesi gün yeniden denenir (gece izlemesini etkilemez)."""
    try:
        call_command("aksam_ozeti")
    except Exception:  # noqa: BLE001 — süreç durmasın
        kayitci.exception("Akşam özeti gönderilemedi.")
        return False
    return True


class Command(BaseCommand):
    help = "Gece görevlerini GECE_SAATI'nde, akşam özetini OZET_SAATI'nde çalıştırır (Compose'taki gece servisi)."

    def handle(self, *args, **opts):
        gorevler = [
            ("gece görevleri", saati_coz(settings.GECE_SAATI), bir_kez_calistir),
            ("akşam özeti", saati_coz(settings.OZET_SAATI, "OZET_SAATI"), ozet_calistir),
        ]
        for ad, (saat, dakika), _ in gorevler:
            self.stdout.write(f"Zamanlayıcı: {ad} her gün {saat:02d}:{dakika:02d}.")
        while True:
            hedef, ad, calistir = siradaki(timezone.now(), gorevler)
            # Uzun tek bir uykuya bırakmak yerine en çok bir saatlik parçalarla bekler (saat değişikliği,
            # konteynerin askıya alınması gibi durumlarda kaçırmamak için).
            while (kalan := (hedef - timezone.now()).total_seconds()) > 0:
                time.sleep(min(kalan, 3600))
            self.stdout.write(f"{timezone.localtime():%d.%m.%Y %H:%M} {ad} başlıyor.")
            calistir()
