"""Rutas de cuenta."""

from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "cuentas"

urlpatterns = [
    path("registro/", views.registro, name="registro"),
    path("login/", views.IniciarSesion.as_view(), name="login"),
    path(
        "logout/",
        LogoutView.as_view(next_page="paginas:home"),
        name="logout",
    ),
    path("perfil/", views.perfil, name="perfil"),
    path("password/", views.CambiarPassword.as_view(), name="password"),
]
