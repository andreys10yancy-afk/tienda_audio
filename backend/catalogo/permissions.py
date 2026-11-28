"""Permisos de la API: lectura pública, escritura para staff."""

from rest_framework.permissions import SAFE_METHODS, BasePermission


class EsStaffOReadOnly(BasePermission):
    """Cualquiera puede consultar; solo vendedores/admin pueden modificar."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_staff:
            return True
        perfil = getattr(request.user, "perfil", None)
        return bool(perfil and perfil.rol in ("vendedor", "admin"))
