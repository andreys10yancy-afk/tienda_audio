"""Vistas de carrito, checkout, pedidos y facturas."""

from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalogo.models import Producto
from cuentas.decoradores import es_vendedor

from .carrito import Carrito
from .facturas import generar_factura
from .forms import CheckoutForm
from .models import Pedido
from .servicios import (
    CarritoVacio,
    StockInsuficiente,
    cancelar_pedido,
    crear_pedido,
)


def _puede_ver(usuario, pedido):
    return (
        pedido.cliente_id == usuario.pk
        or usuario.is_superuser
        or es_vendedor(usuario)
    )


def _resumen_carrito(carrito):
    subtotal = carrito.subtotal
    envio = (
        Decimal("0")
        if subtotal >= settings.ENVIO_GRATIS_DESDE
        else Decimal(settings.COSTO_ENVIO)
    )
    return {
        "items": carrito.items,
        "subtotal": subtotal,
        "envio": envio,
        "total": subtotal + envio,
        "faltante_envio_gratis": max(
            Decimal("0"), Decimal(settings.ENVIO_GRATIS_DESDE) - subtotal
        ),
    }


def ver_carrito(request):
    carrito = Carrito(request)
    contexto = {"carrito": carrito, **_resumen_carrito(carrito)}
    return render(request, "pedidos/carrito.html", contexto)


@require_POST
def agregar(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    try:
        cantidad = int(request.POST.get("cantidad", 1))
    except (TypeError, ValueError):
        cantidad = 1
    cantidad = max(1, cantidad)

    carrito = Carrito(request)
    try:
        total = carrito.agregar(producto, cantidad)
        if total < cantidad:
            messages.warning(
                request,
                f"Solo hay {producto.stock} unidades de {producto.nombre} disponibles.",
            )
        messages.success(
            request,
            f"Agregaste {producto.nombre} al carrito. Tienes {total} unidad(es).",
        )
    except ValueError as error:
        messages.error(request, str(error))

    destino = request.POST.get("next") or reverse("pedidos:carrito")
    if not url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        destino = reverse("pedidos:carrito")
    return redirect(destino)


@require_POST
def actualizar(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    try:
        cantidad = int(request.POST.get("cantidad", 1))
    except (TypeError, ValueError):
        cantidad = 1
    carrito = Carrito(request)
    carrito.actualizar(producto, cantidad)
    if cantidad <= 0:
        messages.info(request, f"Quitaste {producto.nombre} del carrito.")
    elif cantidad > producto.stock:
        messages.warning(
            request, f"Solo hay {producto.stock} unidades disponibles de {producto.nombre}."
        )
    else:
        messages.success(request, "Cantidad actualizada.")
    return redirect("pedidos:carrito")


@require_POST
def eliminar(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    Carrito(request).eliminar(producto)
    messages.info(request, f"Quitaste {producto.nombre} del carrito.")
    return redirect("pedidos:carrito")


@require_POST
def vaciar(request):
    Carrito(request).limpiar()
    messages.info(request, "Vaciaste el carrito.")
    return redirect("pedidos:carrito")


@login_required
def checkout(request):
    carrito = Carrito(request)
    if carrito.vacio:
        messages.warning(request, "Tu carrito está vacío. Agrega productos para continuar.")
        return redirect("catalogo:lista")

    perfil = getattr(request.user, "perfil", None)
    resumen = _resumen_carrito(carrito)

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                pedido = crear_pedido(
                    cliente=request.user,
                    carrito=carrito,
                    datos=form.cleaned_data,
                )
            except StockInsuficiente as error:
                if error.disponible > 0:
                    carrito.actualizar(error.producto, error.disponible)
                else:
                    carrito.eliminar(error.producto)
                messages.error(
                    request,
                    f"Lo sentimos: {error.producto.nombre} solo tiene "
                    f"{error.disponible} unidades disponibles. Ajustamos tu carrito.",
                )
                return redirect("pedidos:carrito")
            except CarritoVacio:
                messages.warning(request, "Tu carrito está vacío.")
                return redirect("catalogo:lista")

            messages.success(
                request,
                f"¡Pedido {pedido.numero} confirmado! Enviamos la confirmación a "
                f"{pedido.email_envio}.",
            )
            return redirect("pedidos:confirmacion", numero=pedido.numero)
        messages.error(request, "Revisa los datos marcados para completar la compra.")
    else:
        form = CheckoutForm(
            initial={
                "nombre_completo": request.user.get_full_name()
                or request.user.username,
                "email": request.user.email,
                "telefono": perfil.telefono if perfil else "",
                "direccion": perfil.direccion if perfil else "",
                "ciudad": perfil.ciudad if perfil else "",
                "departamento": perfil.departamento if perfil else "",
                "metodo_pago": "tarjeta",
            }
        )

    return render(
        request,
        "pedidos/checkout.html",
        {"form": form, "carrito": carrito, **resumen},
    )


@login_required
def confirmacion(request, numero):
    pedido = get_object_or_404(
        Pedido.objects.select_related("cliente").prefetch_related("detalles"),
        numero=numero,
    )
    if not _puede_ver(request.user, pedido):
        messages.error(request, "No tienes acceso a ese pedido.")
        return redirect("paginas:home")
    return render(request, "pedidos/confirmacion.html", {"pedido": pedido})


@login_required
def mis_pedidos(request):
    pedidos = (
        Pedido.objects.filter(cliente=request.user)
        .prefetch_related("detalles")
        .order_by("-creado_en")
    )
    return render(request, "pedidos/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def detalle_pedido(request, numero):
    pedido = get_object_or_404(
        Pedido.objects.select_related("cliente").prefetch_related(
            "detalles__producto__marca", "historial__creado_por"
        ),
        numero=numero,
    )
    if not _puede_ver(request.user, pedido):
        messages.error(request, "No tienes acceso a ese pedido.")
        return redirect("paginas:home")
    return render(request, "pedidos/detalle.html", {"pedido": pedido})


@login_required
def factura(request, numero):
    pedido = get_object_or_404(Pedido, numero=numero)
    if not _puede_ver(request.user, pedido):
        messages.error(request, "No tienes acceso a esa factura.")
        return redirect("paginas:home")

    if not pedido.factura:
        generar_factura(pedido)
        pedido.refresh_from_db()

    return FileResponse(
        pedido.factura.open("rb"),
        as_attachment=True,
        filename=f"{pedido.numero_factura}.pdf",
        content_type="application/pdf",
    )


@login_required
@require_POST
def cancelar(request, numero):
    pedido = get_object_or_404(Pedido, numero=numero)
    if pedido.cliente_id != request.user.pk and not request.user.is_superuser:
        messages.error(request, "No puedes cancelar un pedido que no es tuyo.")
        return redirect("pedidos:mis_pedidos")
    try:
        cancelar_pedido(pedido, request.user)
    except ValueError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "El pedido fue cancelado y el stock fue restaurado.")
    return redirect("pedidos:detalle", numero=pedido.numero)
