"""Variables disponibles en todas las plantillas."""

from django.conf import settings

from catalogo.models import Categoria
from pedidos.carrito import Carrito


def tienda(request):
    carrito = Carrito(request)
    return {
        "categorias_menu": Categoria.objects.all(),
        "carrito_cantidad": carrito.cantidad_total,
        "whatsapp_numero": settings.WHATSAPP_NUMERO,
        "whatsapp_mensaje": settings.WHATSAPP_MENSAJE,
        "envio_gratis_desde": settings.ENVIO_GRATIS_DESDE,
        "costo_envio": settings.COSTO_ENVIO,
        "umbral_stock": settings.UMBRAL_STOCK_BAJO,
    }
