"""Administración de mensajes de contacto."""

from django.contrib import admin

from .models import MensajeContacto


@admin.register(MensajeContacto)
class MensajeContactoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "asunto", "atendido", "creado_en")
    list_filter = ("asunto", "atendido", "creado_en")
    search_fields = ("nombre", "email", "mensaje")
    list_editable = ("atendido",)
