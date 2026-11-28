"""Her gece bir kez çalışır (sunucuda cron veya systemd zamanlayıcısıyla; OPERASYON.md).

    python manage.py gece_gorevleri

Rol bitiş hatırlatması, saklama süresi dolan kayıtların silinmesi, kapanışı geçen formların kapatılması
ve silinme tarihi gelen form yanıtlarının silinmesi (PANEL.md §8).
"""

from django.core.management.base import BaseCommand

from apps.accounts.bakim import eski_kayitlari_sil, rol_hatirlatmasi_gonder
from apps.formlar.yanitlar import suresi_dolan_formlari_kapat, suresi_dolan_yanitlari_sil


class Command(BaseCommand):
    help = "Gece görevleri: rol hatırlatması, eski kayıtlar, form kapatma, saklama süresi dolan yanıtlar."

    def handle(self, **_):
        eposta = rol_hatirlatmasi_gonder()
        silinen = eski_kayitlari_sil()
        kapanan = suresi_dolan_formlari_kapat()
        silinen["form_yaniti"] = suresi_dolan_yanitlari_sil()
        ozet = ", ".join(f"{ad}={sayi}" for ad, sayi in silinen.items())
        self.stdout.write(f"rol hatırlatması: {eposta} e-posta · kapanan form: {kapanan} · silinen: {ozet}")
