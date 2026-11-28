"""Rutas de las páginas informativas."""

from django.urls import path

from . import views

app_name = "paginas"

urlpatterns = [
    path("", views.home, name="home"),
    path("nosotros/", views.nosotros, name="nosotros"),
    path("faq/", views.faq, name="faq"),
    path("garantia/", views.garantia, name="garantia"),
    path("devoluciones/", views.devoluciones, name="devoluciones"),
    path("contacto/", views.contacto, name="contacto"),
    path("404/", views.error_404, name="404"),
]
