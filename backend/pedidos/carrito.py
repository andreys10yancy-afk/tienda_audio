"""Carrito de compras basado en la sesión de Django."""

from decimal import Decimal

from catalogo.models import Producto

CLAVE_SESION = "carrito"


class Carrito:
    def __init__(self, request):
        self.session = request.session
        self._carrito = self.session.get(CLAVE_SESION, {})
        if not isinstance(self._carrito, dict):
            self._carrito = {}

    def guardar(self):
        self.session[CLAVE_SESION] = self._carrito
        self.session.modified = True

    def _limpiar_invalidos(self):
        if not self._carrito:
            return
        ids = [int(k) for k in self._carrito if str(k).isdigit()]
        existentes = set(
            str(pk) for pk in Producto.objects.filter(pk__in=ids).values_list("pk", flat=True)
        )
        cambio = False
        for clave in list(self._carrito):
            if clave not in existentes:
                self._carrito.pop(clave)
                cambio = True
        if cambio:
            self.guardar()

    def agregar(self, producto, cantidad=1):
        cantidad = max(1, int(cantidad))
        if producto.stock <= 0:
            raise ValueError("El producto está agotado.")
        clave = str(producto.pk)
        actual = int(self._carrito.get(clave, 0))
        self._carrito[clave] = min(actual + cantidad, producto.stock)
        self.guardar()
        return self._carrito[clave]

    def actualizar(self, producto, cantidad):
        cantidad = int(cantidad)
        clave = str(producto.pk)
        if cantidad <= 0:
            self._carrito.pop(clave, None)
        else:
            self._carrito[clave] = min(cantidad, max(producto.stock, 0))
        self.guardar()

    def eliminar(self, producto):
        self._carrito.pop(str(producto.pk), None)
        self.guardar()

    def limpiar(self):
        self.session.pop(CLAVE_SESION, None)
        self.session.modified = True
        self._carrito = {}

    @property
    def vacio(self):
        return self.cantidad_total == 0

    @property
    def cantidad_total(self):
        return sum(int(c) for c in self._carrito.values())

    @property
    def items(self):
        self._limpiar_invalidos()
        ids = [int(k) for k in self._carrito if str(k).isdigit()]
        productos = (
            Producto.objects.filter(pk__in=ids)
            .select_related("marca", "categoria")
            .prefetch_related("imagenes")
        )
        mapa = {str(p.pk): p for p in productos}
        items = []
        for clave, cantidad in self._carrito.items():
            producto = mapa.get(clave)
            if not producto:
                continue
            cantidad = int(cantidad)
            items.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "subtotal": producto.precio_actual * cantidad,
                    "excede_stock": cantidad > producto.stock,
                }
            )
        return items

    @property
    def subtotal(self):
        return sum((item["subtotal"] for item in self.items), Decimal("0"))

    @property
    def total(self):
        from django.conf import settings

        envio = (
            Decimal("0")
            if self.subtotal >= settings.ENVIO_GRATIS_DESDE
            else Decimal(settings.COSTO_ENVIO)
        )
        return self.subtotal + envio

    def __len__(self):
        return self.cantidad_total
