"""Decoradores de permisos por rol."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def perfil_de(usuario):
    return getattr(usuario, "perfil", None)


def es_admin(usuario):
    if not usuario.is_authenticated:
        return False
    perfil = perfil_de(usuario)
    return usuario.is_superuser or bool(perfil and perfil.rol == "admin")


def es_vendedor(usuario):
    if not usuario.is_authenticated:
        return False
    perfil = perfil_de(usuario)
    return usuario.is_superuser or bool(perfil and perfil.rol in ("vendedor", "admin"))


def rol_requerido(*roles):
    """Permite el acceso a los roles indicados (el superusuario siempre pasa)."""

    def decorador(vista):
        @wraps(vista)
        @login_required
        def envoltura(request, *args, **kwargs):
            if request.user.is_superuser:
                return vista(request, *args, **kwargs)
            perfil = perfil_de(request.user)
            if perfil and perfil.rol in roles:
                return vista(request, *args, **kwargs)
            messages.error(request, "No tienes permisos para acceder a esa sección.")
            return redirect("paginas:home")

        return envoltura

    return decorador


vendedor_o_admin = rol_requerido("vendedor", "admin")
solo_admin = rol_requerido("admin")
