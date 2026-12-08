"""Veritabanı eski bir yedekten geri yüklendikten sonra, geri gelen kayıtların gece göreviyle
silinenlere taşınmış dosyalarını yerine koyar (OPERASYON.md §9-E; apps/medya_temizligi.py).

    python manage.py silinen_dosyalari_geri_al            # yalnızca listeler
    python manage.py silinen_dosyalari_geri_al --uygula   # yerine taşır
"""

from django.core.management.base import BaseCommand

from apps.medya_temizligi import geri_al, geri_alinabilecekler


class Command(BaseCommand):
    help = "Bir kayıtta yeniden geçen dosyaları silinenler klasöründen asıl yerine taşır."

    def add_arguments(self, parser):
        parser.add_argument("--uygula", action="store_true", help="Listelenen dosyaları yerine taşı.")

    def handle(self, *args, **opts):
        if opts["uygula"]:
            geri = geri_al()
            for ad in geri:
                self.stdout.write(ad)
            self.stdout.write(self.style.SUCCESS(f"{len(geri)} dosya yerine taşındı."))
            return
        liste = geri_alinabilecekler()
        for ad, asil in liste:
            self.stdout.write(f"{ad} → {asil}")
        self.stdout.write(f"{len(liste)} dosya geri alınabilir. Taşımak için --uygula.")
