"""Formun doldurulan sayfası: /kayit/<adres>/ (sitenin alan adı altında, KAYIT_ADRESI)."""

from django.urls import path

from . import kayit

app_name = "kayit"

urlpatterns = [
    path("<slug:slug>/", kayit.form_sayfasi, name="form"),
    path("<slug:slug>/tamam/", kayit.tamam, name="tamam"),
    path("<slug:slug>/belge/<int:ek_pk>/", kayit.ek, name="ek"),
]
