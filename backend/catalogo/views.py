"""ViewSets de la API REST (consulta pública, escritura para staff)."""

from django.db.models import Case, Count, DecimalField, F, Q, When
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import ProductoFilter
from .models import Categoria, Marca, Producto
from .serializers import CategoriaSerializer, MarcaSerializer, ProductoSerializer


def anotar_precio_efectivo(queryset):
    """Precio final: el de oferta si existe y es menor; si no, el normal."""
    return queryset.annotate(
        precio_efectivo=Case(
            When(
                precio_oferta__isnull=False,
                precio_oferta__lt=F("precio"),
                then=F("precio_oferta"),
            ),
            default=F("precio"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    )


class MarcaViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/marcas/ y GET /api/marcas/<id>/"""

    queryset = Marca.objects.all()
    serializer_class = MarcaSerializer


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/categorias/ y GET /api/categorias/<id>/"""

    queryset = Categoria.objects.annotate(
        total_productos=Count("productos", filter=Q(productos__activo=True))
    ).order_by("orden", "nombre")
    serializer_class = CategoriaSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    """CRUD de productos + filtros, búsqueda, orden y destacados."""

    serializer_class = ProductoSerializer
    filterset_class = ProductoFilter
    search_fields = [
        "nombre",
        "descripcion",
        "sku",
        "marca__nombre",
        "categoria__nombre",
    ]
    ordering_fields = ["nombre", "precio", "precio_efectivo", "stock", "creado_en"]
    ordering = ["nombre"]

    def get_queryset(self):
        queryset = anotar_precio_efectivo(
            Producto.objects.select_related("marca", "categoria").prefetch_related(
                "imagenes"
            )
        )
        usuario = self.request.user
        if not (usuario.is_authenticated and usuario.is_staff):
            queryset = queryset.filter(activo=True)
        return queryset

    @action(detail=False, methods=["get"], url_path="destacados")
    def destacados(self, request):
        """GET /api/productos/destacados/"""
        queryset = self.filter_queryset(self.get_queryset()).filter(destacado=True)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="ofertas")
    def ofertas(self, request):
        """GET /api/productos/ofertas/"""
        queryset = self.filter_queryset(self.get_queryset()).filter(
            precio_oferta__isnull=False, precio_oferta__lt=F("precio")
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
