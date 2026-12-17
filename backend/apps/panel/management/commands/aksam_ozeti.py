"""Akşam özetini gönderir (apps/panel/ozet.py). Canlıda gece_zamanlayici her gün OZET_SAATI'nde çalıştırır.

    python manage.py aksam_ozeti
"""

from django.core.management.base import BaseCommand

from apps.panel.ozet import ozet_gonder


class Command(BaseCommand):
    help = "Onay bekleyen işler, silme ve düzeltme istekleri için kişi başına günlük özet e-postası."

    def handle(self, **_):
        self.stdout.write(f"akşam özeti: {ozet_gonder()} e-posta")
