"""Kayıtlarda (günlük) gizli adres parçalarının gizlenmesi.

Davet (`/davet/<anahtar>/`) ve şifre belirleme (`/sifre/<anahtar>/`) bağlantıları 48 saat geçerlidir;
anahtar sunucunun istek kayıtlarına ve Django'nun "Not Found" uyarısına yazılmamalı (PANEL.md §9). Gizlenen parça ``***`` olur.

- ``GizliYolSuzgeci``: Django günlüğü (``LOGGING``) için süzgeç.
- ``GunicornKayitci``: gunicorn istek kaydı için (``--logger-class config.kayit.GunicornKayitci``).
"""

import logging
import re

_DAVET = re.compile(r"(/(?:davet|sifre)/)[^/?#\s\"]+")


def gizle(metin: str) -> str:
    return _DAVET.sub(r"\1***", metin) if metin else metin


class GizliYolSuzgeci(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        ileti = record.getMessage()
        gizli = gizle(ileti)
        if gizli != ileti:
            record.msg, record.args = gizli, ()
        return True


try:
    from gunicorn.glogging import Logger
except ImportError:  # yerel geliştirme ve testlerde gunicorn yüklenmemiş olabilir
    Logger = object


class GunicornKayitci(Logger):
    def atoms(self, resp, req, environ, request_time):
        atomlar = super().atoms(resp, req, environ, request_time)
        for anahtar in ("r", "U", "f"):  # istek satırı, yol, Referer
            if isinstance(atomlar.get(anahtar), str):
                atomlar[anahtar] = gizle(atomlar[anahtar])
        return atomlar
