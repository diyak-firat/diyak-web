"""Statik dosya adreslerine sürüm eki: ``/static/panel/editor.js?v=<değişiklik zamanı>``.

Django statik dosyaları önbellek başlığı olmadan sunar; tarayıcı bunları kendi kararıyla saklar ve
panel güncellendiğinde eski betiği (ör. Görsel düğmesi olmayan editörü) çalıştırmaya devam edebilir.
Dosya değişince adres de değiştiği için tarayıcı yenisini indirir. Ek, dosyanın değişiklik
zamanından üretilir; ``collectstatic`` gerektirmez, yerelde ve canlıda aynı çalışır.
"""

from django.contrib.staticfiles.storage import StaticFilesStorage


class SurumluStatikDepo(StaticFilesStorage):
    def url(self, name):
        adres = super().url(name)
        try:
            from django.contrib.staticfiles import finders

            yol = finders.find(name) if not self.exists(name) else self.path(name)
            if yol:
                import os

                return f"{adres}?v={int(os.path.getmtime(yol))}"
        except (OSError, ValueError, NotImplementedError):
            pass
        return adres
