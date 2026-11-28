"""Vistas web del catálogo: listado con filtros y ficha de producto."""

from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, render

from .models import Categoria, Marca, Producto
from .views import anotar_precio_efectivo

ORDENES = {
    "nombre": "nombre",
    "-nombre": "-nombre",
    "precio": "precio_efectivo",
    "-precio": "-precio_efectivo",
    "recientes": "-creado_en",
    "stock": "-stock",
}


def _decimal(valor):
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError, ValueError):
        return None


def _listar(request, solo_ofertas=False):
    queryset = (
        Producto.objects.filter(activo=True)
        .select_related("marca", "categoria")
        .prefetch_related("imagenes")
    )
    queryset = anotar_precio_efectivo(queryset)

    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    marca = request.GET.get("marca", "").strip()
    precio_min = _decimal(request.GET.get("precio_min"))
    precio_max = _decimal(request.GET.get("precio_max"))
    disponible = request.GET.get("disponible") == "1"
    oferta = request.GET.get("oferta") == "1" or solo_ofertas

    if busqueda:
        queryset = queryset.filter(
            Q(nombre__icontains=busqueda)
            | Q(descripcion__icontains=busqueda)
            | Q(sku__icontains=busqueda)
            | Q(marca__nombre__icontains=busqueda)
            | Q(categoria__nombre__icontains=busqueda)
        )
    if categoria:
        queryset = queryset.filter(categoria__slug=categoria)
    if marca:
        queryset = queryset.filter(marca__slug=marca)
    if precio_min is not None:
        queryset = queryset.filter(precio_efectivo__gte=precio_min)
    if precio_max is not None:
        queryset = queryset.filter(precio_efectivo__lte=precio_max)
    if disponible:
        queryset = queryset.filter(stock__gt=0)
    if oferta:
        queryset = queryset.filter(
            precio_oferta__isnull=False, precio_oferta__lt=F("precio")
        )

    orden = request.GET.get("orden", "precio" if solo_ofertas else "nombre")
    if orden not in ORDENES:
        orden = "nombre"
    queryset = queryset.order_by(ORDENES[orden], "nombre")

    paginador = Paginator(queryset, 9)
    page_obj = paginador.get_page(request.GET.get("page"))

    categorias = Categoria.objects.annotate(
        total=Count("productos", filter=Q(productos__activo=True))
    )
    marcas = (
        Marca.objects.annotate(
            total=Count("productos", filter=Q(productos__activo=True))
        )
        .filter(total__gt=0)
        .order_by("nombre")
    )

    contexto = {
        "page_obj": page_obj,
        "total": paginador.count,
        "categorias": categorias,
        "marcas": marcas,
        "titulo": "Ofertas" if solo_ofertas else "Catálogo",
        "subtitulo": (
            "Descuentos vigentes en equipos seleccionados."
            if solo_ofertas
            else "Encuentra el equipo exacto para tu estudio, tu escenario o tu escritorio."
        ),
        "solo_ofertas": solo_ofertas,
        "orden_actual": orden,
        "filtros": {
            "q": busqueda,
            "categoria": categoria,
            "marca": marca,
            "precio_min": request.GET.get("precio_min", ""),
            "precio_max": request.GET.get("precio_max", ""),
            "disponible": disponible,
            "oferta": oferta,
        },
    }
    return render(request, "catalogo/lista.html", contexto)


def lista(request):
    return _listar(request)


def ofertas(request):
    return _listar(request, solo_ofertas=True)


def detalle(request, slug):
    producto = get_object_or_404(
        Producto.objects.select_related("marca", "categoria").prefetch_related(
            "imagenes"
        ),
        slug=slug,
        activo=True,
    )
    relacionados = (
        Producto.objects.filter(activo=True, categoria=producto.categoria)
        .exclude(pk=producto.pk)
        .select_related("marca", "categoria")
        .prefetch_related("imagenes")[:4]
    )

    mensaje_whatsapp = (
        f"Hola SONORA, me interesa {producto.marca.nombre} {producto.nombre}. "
        f"{settings.SITE_URL}{producto.get_absolute_url()}"
    )

    return render(
        request,
        "catalogo/detalle.html",
        {
            "producto": producto,
            "relacionados": relacionados,
            "imagenes": producto.imagenes.all(),
            "whatsapp_texto": quote(mensaje_whatsapp),
        },
    )
