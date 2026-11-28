"""Panel de administración para el catálogo."""

from django.contrib import admin

from .models import Categoria, Marca, Producto, ProductoImagen


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "pais", "sitio_web")
    search_fields = ("nombre", "pais")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "icono", "orden")
    search_fields = ("nombre",)
    prepopulated_fields = {"slug": ("nombre",)}


class ProductoImagenInline(admin.TabularInline):
    model = ProductoImagen
    extra = 2
    fields = ("imagen", "alt", "orden")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "marca",
        "categoria",
        "precio",
        "precio_oferta",
        "stock",
        "activo",
        "destacado",
    )
    list_filter = ("categoria", "marca", "destacado", "activo")
    list_editable = ("precio_oferta", "stock", "activo", "destacado")
    search_fields = ("nombre", "sku", "descripcion", "marca__nombre")
    prepopulated_fields = {"slug": ("nombre",)}
    inlines = [ProductoImagenInline]
    fieldsets = (
        (
            "Información básica",
            {
                "fields": (
                    "nombre",
                    "slug",
                    "sku",
                    "marca",
                    "categoria",
                    "descripcion",
                )
            },
        ),
        (
            "Precio e inventario",
            {"fields": ("precio", "precio_oferta", "stock", "activo", "destacado")},
        ),
        (
            "Especificaciones técnicas",
            {
                "fields": (
                    "potencia_w",
                    "impedancia_ohm",
                    "conectividad",
                    "garantia_meses",
                    "imagen",
                )
            },
        ),
    )
