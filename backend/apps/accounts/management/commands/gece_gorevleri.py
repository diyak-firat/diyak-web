"""Her gece bir kez çalışır. Canlıda Compose'taki ``gece`` servisi başlatır (``gece_zamanlayici``).

    python manage.py gece_gorevleri

Rol bitiş hatırlatması, saklama süresi dolan kayıtların silinmesi, kapanışı geçen formların kapatılması,
silinme tarihi gelen form yanıtlarının silinmesi (PANEL.md §8) ve hiçbir kayıtta geçmeyen yüklenmiş
dosyaların silinmesi (apps/medya_temizligi.py); e-posta kredisi hatırlatması (apps/panel/kota.py).
"""

import logging

from django.core.management.base import BaseCommand

from apps.accounts.bakim import eski_kayitlari_sil, rol_hatirlatmasi_gonder
from apps.formlar.yanitlar import suresi_dolan_formlari_kapat, suresi_dolan_yanitlari_sil
from apps.medya_temizligi import FazlaSilme, kullanilmayan_dosyalari_sil
from apps.panel.kota import kredi_hatirlatmasi

kayitci = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Gece görevleri: rol hatırlatması, eski kayıtlar, form kapatma, saklama süresi dolan yanıtlar, kullanılmayan dosyalar."

    def handle(self, **_):
        eposta = rol_hatirlatmasi_gonder()
        kredi = kredi_hatirlatmasi()
        silinen = eski_kayitlari_sil()
        kapanan = suresi_dolan_formlari_kapat()
        silinen["form_yaniti"] = suresi_dolan_yanitlari_sil()
        try:
            silinen["kullanilmayan_dosya"] = len(kullanilmayan_dosyalari_sil())
        except FazlaSilme as hata:
            # Diğer görevler yapıldı; dosyalara dokunulmadı. Teknik sorumlu `kullanilmayan_dosyalar` ile bakar.
            kayitci.error("Dosya temizliği atlandı: %s", hata)
            self.stderr.write(f"Dosya temizliği atlandı: {hata}")
        ozet = ", ".join(f"{ad}={sayi}" for ad, sayi in silinen.items())
        self.stdout.write(f"rol hatırlatması: {eposta} e-posta · kredi hatırlatması: {int(kredi)} · kapanan form: {kapanan} · silinen: {ozet}")
