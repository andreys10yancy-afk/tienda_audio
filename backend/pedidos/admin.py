"""Administración de pedidos."""

from django.contrib import admin

from .models import DetallePedido, HistorialEstadoPedido, Pedido


class DetalleInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ("nombre_producto", "precio_unitario", "cantidad")
    can_delete = False


class HistorialInline(admin.TabularInline):
    model = HistorialEstadoPedido
    extra = 0
    readonly_fields = ("estado", "nota", "creado_por", "creado_en")
    can_delete = False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "cliente",
        "estado",
        "total",
        "metodo_pago",
        "creado_en",
    )
    list_filter = ("estado", "metodo_pago", "creado_en")
    search_fields = ("numero", "cliente__username", "cliente__email", "email_envio")
    readonly_fields = (
        "numero",
        "cliente",
        "subtotal",
        "envio",
        "total",
        "factura",
        "creado_en",
        "actualizado_en",
    )
    inlines = [DetalleInline, HistorialInline]
    date_hierarchy = "creado_en"
