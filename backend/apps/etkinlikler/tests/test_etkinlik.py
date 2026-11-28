from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.etkinlikler.models import Etkinlik, harita_baglantisi_dogrula

pytestmark = pytest.mark.django_db
ZAMAN = timezone.now() + timedelta(days=10)


@pytest.mark.parametrize(
    "adres",
    [
        "https://maps.app.goo.gl/AbC123",
        "https://www.google.com/maps/place/F%C4%B1rat+%C3%9Cniversitesi/@38.67,39.19,17z",
        "https://google.com/maps?q=38.67,39.19",
        "https://goo.gl/maps/xyz",
        "https://maps.google.com/?q=Elazig",
        "https://www.google.com.tr/maps/place/x",
    ],
)
def test_google_haritalar_kabul(adres):
    harita_baglantisi_dogrula(adres)


@pytest.mark.parametrize(
    "adres",
    [
        "http://maps.app.goo.gl/AbC123",
        "https://kotu.example/maps",
        "https://maps.app.goo.gl.kotu.example/x",
        "https://www.google.com/search?q=x",
        "https://goo.gl/AbC",
        "javascript:alert(1)",
        "https://evil.com/?https://maps.app.goo.gl/",
        "https://www.openstreetmap.org/#map=17/38.6/39.1",
    ],
)
def test_baska_adresler_reddedilir(adres):
    with pytest.raises(ValidationError):
        harita_baglantisi_dogrula(adres)


def test_bitis_baslangictan_once_olamaz():
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        Etkinlik.objects.create(ad="A", baslangic=ZAMAN, bitis=ZAMAN - timedelta(hours=1), yer="[Salon]")
