"""Perfiles de usuario y roles de la tienda."""

from django.conf import settings
from django.db import models


class PerfilUsuario(models.Model):
    """Datos adicionales y rol del usuario."""

    CLIENTE = "cliente"
    VENDEDOR = "vendedor"
    ADMIN = "admin"
    ROLES = [
        (CLIENTE, "Cliente"),
        (VENDEDOR, "Vendedor"),
        (ADMIN, "Administrador"),
    ]

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    rol = models.CharField(max_length=20, choices=ROLES, default=CLIENTE)
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    ciudad = models.CharField(max_length=80, blank=True)
    departamento = models.CharField(max_length=80, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "perfil de usuario"
        verbose_name_plural = "perfiles de usuario"

    def __str__(self):
        return f"{self.usuario.get_username()} · {self.get_rol_display()}"

    @property
    def es_admin(self):
        return self.usuario.is_superuser or self.rol == self.ADMIN

    @property
    def es_vendedor(self):
        return self.es_admin or self.rol == self.VENDEDOR

    @property
    def nombre_visible(self):
        nombre = self.usuario.get_full_name().strip()
        return nombre or self.usuario.get_username()
