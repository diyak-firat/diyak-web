"""Hiçbir kayıtta geçmeyen yüklenmiş dosyaları listeler; ``--sil`` ile silinenler klasörüne taşır
(30 gün sonra kalıcı silinir; apps/medya_temizligi.py).

    python manage.py kullanilmayan_dosyalar          # yalnızca listeler
    python manage.py kullanilmayan_dosyalar --sil    # taşır (gece görevi de her gece yapar)

Dosyaların yarısından fazlası kullanılmıyor görünürse silmez; neden olduğuna bakıldıktan sonra
``--sil --zorla`` ile silinebilir.
"""

from django.core.management.base import BaseCommand, CommandError

from apps.medya_temizligi import EN_AZ_YAS, FazlaSilme, kullanilmayan_dosyalar, kullanilmayan_dosyalari_sil


class Command(BaseCommand):
    help = "Hiçbir kayıtta geçmeyen, en az 7 günlük yüklenmiş dosyaları listeler veya silinenlere taşır."

    def add_arguments(self, parser):
        parser.add_argument("--sil", action="store_true", help="Listelenen dosyaları sil.")
        parser.add_argument("--zorla", action="store_true", help="Dosyaların yarısından fazlası silinecek olsa da sil.")

    def handle(self, *args, **opts):
        if opts["sil"]:
            try:
                adlar = kullanilmayan_dosyalari_sil(zorla=opts["zorla"])
            except FazlaSilme as hata:
                raise CommandError(f"{hata} Emin olduktan sonra --sil --zorla ile çalıştırın.") from hata
            for ad in adlar:
                self.stdout.write(ad)
            self.stdout.write(self.style.SUCCESS(f"{len(adlar)} dosya silinenlere taşındı (media/_silinenler/; 30 gün sonra kalıcı silinir)."))
            return
        adlar, toplam = kullanilmayan_dosyalar()
        for ad in adlar:
            self.stdout.write(ad)
        self.stdout.write(
            f"{toplam} dosyadan {len(adlar)} tanesi kullanılmıyor ve {EN_AZ_YAS.days} günden eski. Silmek için --sil."
        )
