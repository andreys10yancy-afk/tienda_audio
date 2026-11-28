"""Rutas web del catálogo."""

from django.urls import path

from . import views_web

app_name = "catalogo"

urlpatterns = [
    path("", views_web.lista, name="lista"),
    path("ofertas/", views_web.ofertas, name="ofertas"),
    path("<slug:slug>/", views_web.detalle, name="detalle"),
]
