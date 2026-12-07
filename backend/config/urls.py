from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django_otp.admin import OTPAdminSite

from apps.blog import api as blog_api
from apps.duyurular import api as duyuru_api
from apps.ekip import api as ekip_api
from apps.kaynaklar import api as kaynak_api

from . import api

# Django Admin'e de yalnızca 2FA doğrulanmış oturumla girilir (PANEL.md §9).
admin.site.__class__ = OTPAdminSite

urlpatterns = [
    # Django Admin yalnızca teknik sorumlular içindir; canlıda VPN arkasında tutulur (PANEL.md §3).
    path("admin/", admin.site.urls),
    path("api/saglik/", api.saglik, name="saglik"),
    path("api/duyurular/", duyuru_api.DuyuruListesi.as_view(), name="api_duyurular"),
    path("api/duyurular/<slug:slug>/", duyuru_api.DuyuruAyrintisi.as_view(), name="api_duyuru"),
    path("api/ekip/", ekip_api.ekip, name="api_ekip"),
    path("api/kaynaklar/", kaynak_api.kaynaklar, name="api_kaynaklar"),
    path("api/blog/", blog_api.yazilar, name="api_blog"),
    path("api/kaynaklar/<slug:slug>/pdf/", kaynak_api.pdf, name="api_kaynak_pdf"),
    # Formun doldurulan sayfası herkese açıktır; panelden ayrı tutulur (canlıda sitenin alan adı altında).
    path("kayit/", include("apps.formlar.urls")),
    path("", include("apps.panel.urls")),
]

# Yerel geliştirmede yüklenen görseller Django'dan sunulur; canlıda Caddy sunar.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
