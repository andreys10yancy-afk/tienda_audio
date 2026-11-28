"""Filtros disponibles en /api/productos/."""

import django_filters
from django.db.models import F, Q

from .models import Producto


class ProductoFilter(django_filters.FilterSet):
    categoria = django_filters.CharFilter(field_name="categoria__slug")
    marca = django_filters.CharFilter(field_name="marca__slug")
    precio_min = django_filters.NumberFilter(
        field_name="precio_efectivo", lookup_expr="gte"
    )
    precio_max = django_filters.NumberFilter(
        field_name="precio_efectivo", lookup_expr="lte"
    )
    destacado = django_filters.BooleanFilter()
    activo = django_filters.BooleanFilter()
    oferta = django_filters.BooleanFilter(method="filtrar_oferta")

    class Meta:
        model = Producto
        fields = [
            "categoria",
            "marca",
            "precio_min",
            "precio_max",
            "destacado",
            "activo",
            "oferta",
        ]

    def filtrar_oferta(self, queryset, nombre, valor):
        if valor is True:
            return queryset.filter(
                precio_oferta__isnull=False, precio_oferta__lt=F("precio")
            )
        if valor is False:
            return queryset.filter(
                Q(precio_oferta__isnull=True) | Q(precio_oferta__gte=F("precio"))
            )
        return queryset
