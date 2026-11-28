"""Lógica de negocio de pedidos: creación, stock y cambios de estado."""

import logging
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F

from catalogo.models import Producto

from .correos import enviar_cambio_estado, enviar_confirmacion
from .facturas import generar_factura
from .models import DetallePedido, HistorialEstadoPedido, Pedido

logger = logging.getLogger(__name__)


class CarritoVacio(Exception):
    pass


class StockInsuficiente(Exception):
    def __init__(self, producto, disponible):
        self.producto = producto
        self.disponible = disponible
        super().__init__(f"Stock insuficiente de {producto.nombre}")


TRANSICIONES = {
    Pedido.PENDIENTE: [Pedido.PAGADO, Pedido.CANCELADO],
    Pedido.PAGADO: [Pedido.PREPARANDO, Pedido.CANCELADO],
    Pedido.PREPARANDO: [Pedido.ENVIADO, Pedido.CANCELADO],
    Pedido.ENVIADO: [Pedido.ENTREGADO],
    Pedido.ENTREGADO: [],
    Pedido.CANCELADO: [],
}


def estados_siguientes(pedido):
    return TRANSICIONES.get(pedido.estado, [])


@transaction.atomic
def crear_pedido(*, cliente, carrito, datos):
    """Crea el pedido, descuenta stock, genera factura y envía el correo."""
    items = carrito.items
    if not items:
        raise CarritoVacio("El carrito está vacío.")

    ids = [item["producto"].pk for item in items]
    productos = {
        p.pk: p for p in Producto.objects.select_for_update().filter(pk__in=ids)
    }

    for item in items:
        producto = productos.get(item["producto"].pk)
        if not producto or not producto.activo:
            raise StockInsuficiente(item["producto"], 0)
        if item["cantidad"] > producto.stock:
            raise StockInsuficiente(producto, producto.stock)

    subtotal = sum(
        (productos[item["producto"].pk].precio_actual * item["cantidad"] for item in items),
        Decimal("0"),
    )
    envio = (
        Decimal("0")
        if subtotal >= settings.ENVIO_GRATIS_DESDE
        else Decimal(settings.COSTO_ENVIO)
    )
    metodo = datos["metodo_pago"]
    estado = Pedido.PENDIENTE if metodo == "contraentrega" else Pedido.PAGADO
    ultimos4 = datos.get("numero_tarjeta", "")[-4:] if metodo == "tarjeta" else ""

    pedido = Pedido.objects.create(
        cliente=cliente,
        estado=estado,
        nombre_envio=datos["nombre_completo"],
        email_envio=datos["email"],
        telefono=datos["telefono"],
        direccion=datos["direccion"],
        ciudad=datos["ciudad"],
        departamento=datos["departamento"],
        codigo_postal=datos.get("codigo_postal", ""),
        notas=datos.get("notas", ""),
        metodo_pago=metodo,
        tarjeta_ultimos4=ultimos4,
        subtotal=subtotal,
        envio=envio,
        total=subtotal + envio,
    )

    for item in items:
        producto = productos[item["producto"].pk]
        DetallePedido.objects.create(
            pedido=pedido,
            producto=producto,
            nombre_producto=f"{producto.marca.nombre} {producto.nombre}",
            precio_unitario=producto.precio_actual,
            cantidad=item["cantidad"],
        )
        producto.stock = F("stock") - item["cantidad"]
        producto.save(update_fields=["stock"])

    nota = (
        "Pedido creado. Pago contra entrega."
        if estado == Pedido.PENDIENTE
        else "Pedido creado con pago simulado aprobado."
    )
    HistorialEstadoPedido.objects.create(
        pedido=pedido,
        estado=estado,
        nota=nota,
        creado_por=cliente,
    )

    carrito.limpiar()
    pedido.refresh_from_db()

    try:
        generar_factura(pedido)
    except Exception:
        logger.exception("No se pudo generar la factura del pedido %s", pedido.numero)

    try:
        enviar_confirmacion(pedido)
    except Exception:
        logger.exception("No se pudo enviar el correo del pedido %s", pedido.numero)

    return pedido


def _restaurar_stock(pedido):
    for detalle in pedido.detalles.select_related("producto"):
        Producto.objects.filter(pk=detalle.producto_id).update(
            stock=F("stock") + detalle.cantidad
        )


@transaction.atomic
def cambiar_estado(pedido, nuevo_estado, usuario, nota=""):
    anterior = pedido.estado
    if nuevo_estado not in TRANSICIONES.get(anterior, []):
        raise ValueError(
            f"No se puede pasar de {pedido.get_estado_display()} a "
            f"{dict(Pedido.ESTADOS).get(nuevo_estado, nuevo_estado)}."
        )

    if nuevo_estado == Pedido.CANCELADO:
        _restaurar_stock(pedido)

    pedido.estado = nuevo_estado
    pedido.save(update_fields=["estado", "actualizado_en"])
    HistorialEstadoPedido.objects.create(
        pedido=pedido,
        estado=nuevo_estado,
        nota=nota or "Cambio de estado desde el panel.",
        creado_por=usuario,
    )
    try:
        enviar_cambio_estado(pedido, anterior)
    except Exception:
        logger.exception("No se pudo notificar el cambio de estado %s", pedido.numero)
    return pedido


@transaction.atomic
def cancelar_pedido(pedido, usuario, motivo="Cancelado por el cliente."):
    if not pedido.puede_cancelar:
        raise ValueError("Este pedido ya no se puede cancelar.")
    _restaurar_stock(pedido)
    anterior = pedido.estado
    pedido.estado = Pedido.CANCELADO
    pedido.save(update_fields=["estado", "actualizado_en"])
    HistorialEstadoPedido.objects.create(
        pedido=pedido, estado=Pedido.CANCELADO, nota=motivo, creado_por=usuario
    )
    try:
        enviar_cambio_estado(pedido, anterior)
    except Exception:
        logger.exception("No se pudo notificar la cancelación %s", pedido.numero)
    return pedido
