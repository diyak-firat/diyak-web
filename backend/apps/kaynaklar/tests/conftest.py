import pytest

from apps.accounts.models import GOREV_BASKAN, Rol


@pytest.fixture(autouse=True)
def gecici_medya(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def editor(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor@ornek.org")


@pytest.fixture
def editor2(kullanici_yap):
    return kullanici_yap(Rol.EDITOR, email="editor2@ornek.org")


@pytest.fixture
def yk(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, "Sayman", email="yk@ornek.org")


@pytest.fixture
def baskan(kullanici_yap):
    return kullanici_yap(Rol.YONETIM_KURULU, GOREV_BASKAN, email="baskan@ornek.org")
