"""Pruebas del carrito, checkout, pedidos, facturas y correos."""

import shutil
import tempfile
from types import SimpleNamespace
from decimal import Decimal

from django.contrib.auth.models import User
from django.core import mail
from django.db.models import F
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalogo.models import Categoria, Marca, Producto

from .carrito import Carrito
from .facturas import generar_factura
from .forms import CheckoutForm
from .models import DetallePedido, Pedido
from .servicios import (
    CarritoVacio,
    StockInsuficiente,
    cambiar_estado,
    cancelar_pedido,
    crear_pedido,
)


def crear_producto(nombre="SM58", precio="600000", stock=10):
    marca, _ = Marca.objects.get_or_create(nombre="Shure")
    categoria, _ = Categoria.objects.get_or_create(nombre="Micrófonos")
    return Producto.objects.create(
        nombre=nombre,
        marca=marca,
        categoria=categoria,
        precio=Decimal(precio),
        stock=stock,
        descripcion="Producto de prueba.",
    )


def crear_pedido_manual(cliente, producto, cantidad=1, estado=Pedido.PAGADO):
    precio = producto.precio_actual
    pedido = Pedido.objects.create(
        cliente=cliente,
        estado=estado,
        nombre_envio="Cliente de Prueba",
        email_envio="cliente@ejemplo.com",
        telefono="3001234567",
        direccion="Calle 1 # 2-3",
        ciudad="Bogotá",
        departamento="Cundinamarca",
        metodo_pago="tarjeta",
        tarjeta_ultimos4="4242",
        subtotal=precio * cantidad,
        envio=Decimal("0"),
        total=precio * cantidad,
    )
    DetallePedido.objects.create(
        pedido=pedido,
        producto=producto,
        nombre_producto=f"{producto.marca.nombre} {producto.nombre}",
        precio_unitario=precio,
        cantidad=cantidad,
    )
    Producto.objects.filter(pk=producto.pk).update(stock=F("stock") - cantidad)
    producto.refresh_from_db()
    return pedido


class CarritoTests(TestCase):
    def setUp(self):
        self.producto = crear_producto(stock=3)

    def test_agregar_y_limitar_al_stock(self):
        carrito = Carrito(SimpleNamespace(session=self.client.session))
        self.assertEqual(carrito.agregar(self.producto, 2), 2)
        self.assertEqual(carrito.agregar(self.producto, 5), 3)
        self.assertEqual(carrito.cantidad_total, 3)
        self.assertFalse(carrito.vacio)

    def test_actualizar_y_eliminar(self):
        carrito = Carrito(SimpleNamespace(session=self.client.session))
        carrito.agregar(self.producto, 2)
        carrito.actualizar(self.producto, 1)
        self.assertEqual(carrito.cantidad_total, 1)
        carrito.actualizar(self.producto, 0)
        self.assertTrue(carrito.vacio)

    def test_producto_agotado_no_se_agrega(self):
        self.producto.stock = 0
        self.producto.save()
        carrito = Carrito(SimpleNamespace(session=self.client.session))
        with self.assertRaises(ValueError):
            carrito.agregar(self.producto, 1)

    def test_agregar_por_post_redirige_y_muestra_mensaje(self):
        respuesta = self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 2}
        )
        self.assertRedirects(respuesta, reverse("pedidos:carrito"))
        self.assertEqual(self.client.session["carrito"][str(self.producto.pk)], 2)

    def test_actualizar_cantidad_por_post(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 2}
        )
        self.client.post(
            reverse("pedidos:actualizar", args=[self.producto.pk]), {"cantidad": 1}
        )
        self.assertEqual(self.client.session["carrito"][str(self.producto.pk)], 1)

    def test_vaciar_carrito(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 2}
        )
        self.client.post(reverse("pedidos:vaciar"))
        self.assertNotIn("carrito", self.client.session)


class CheckoutFormTests(TestCase):
    def datos(self, **extra):
        base = {
            "nombre_completo": "Juan Pérez",
            "email": "juan@ejemplo.com",
            "telefono": "300 123 4567",
            "direccion": "Calle 123 # 45-67, Bogotá",
            "ciudad": "Bogotá",
            "departamento": "Cundinamarca",
            "metodo_pago": "tarjeta",
            "numero_tarjeta": "4242 4242 4242 4242",
            "titular": "Juan Pérez",
            "vencimiento": "12/30",
            "cvv": "123",
            "acepta_terminos": True,
        }
        base.update(extra)
        return base

    def test_formulario_valido(self):
        form = CheckoutForm(self.datos())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["numero_tarjeta"], "4242424242424242")

    def test_tarjeta_con_luhn_invalido(self):
        form = CheckoutForm(self.datos(numero_tarjeta="4242 4242 4242 4241"))
        self.assertFalse(form.is_valid())
        self.assertIn("numero_tarjeta", form.errors)

    def test_tarjeta_vencida(self):
        form = CheckoutForm(self.datos(vencimiento="01/20"))
        self.assertFalse(form.is_valid())
        self.assertIn("vencimiento", form.errors)

    def test_datos_de_tarjeta_obligatorios_si_paga_con_tarjeta(self):
        form = CheckoutForm(self.datos(numero_tarjeta="", cvv=""))
        self.assertFalse(form.is_valid())
        self.assertIn("numero_tarjeta", form.errors)
        self.assertIn("cvv", form.errors)

    def test_pse_no_exige_tarjeta_y_limpia_datos(self):
        form = CheckoutForm(self.datos(metodo_pago="pse"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["numero_tarjeta"], "")

    def test_telefono_y_direccion_invalidos(self):
        form = CheckoutForm(self.datos(telefono="12", direccion="Corta"))
        self.assertFalse(form.is_valid())
        self.assertIn("telefono", form.errors)
        self.assertIn("direccion", form.errors)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class CheckoutTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media = tempfile.mkdtemp()
        cls._override = override_settings(MEDIA_ROOT=cls._media)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        mail.outbox = []
        self.usuario = User.objects.create_user(
            "cliente", email="cliente@ejemplo.com", password="Clave123!",
            first_name="Carlos", last_name="Cliente",
        )
        self.producto = crear_producto(precio="600000", stock=10)
        self.client.login(username="cliente", password="Clave123!")

    def datos(self, **extra):
        base = {
            "nombre_completo": "Carlos Cliente",
            "email": "cliente@ejemplo.com",
            "telefono": "3001234567",
            "direccion": "Calle 45 # 12-34",
            "ciudad": "Bogotá",
            "departamento": "Cundinamarca",
            "metodo_pago": "tarjeta",
            "numero_tarjeta": "4242 4242 4242 4242",
            "titular": "Carlos Cliente",
            "vencimiento": "12/30",
            "cvv": "123",
            "acepta_terminos": True,
        }
        base.update(extra)
        return base

    def test_checkout_requiere_login(self):
        self.client.logout()
        respuesta = self.client.get(reverse("pedidos:checkout"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_checkout_con_carrito_vacio_redirige(self):
        respuesta = self.client.get(reverse("pedidos:checkout"))
        self.assertRedirects(respuesta, reverse("catalogo:lista"))

    def test_checkout_get_prellena_datos_del_usuario(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 1}
        )
        respuesta = self.client.get(reverse("pedidos:checkout"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Carlos Cliente")

    def test_compra_completa_crea_pedido_factura_y_correos(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 2}
        )
        respuesta = self.client.post(reverse("pedidos:checkout"), self.datos())
        pedido = Pedido.objects.get(cliente=self.usuario)

        self.assertRedirects(
            respuesta, reverse("pedidos:confirmacion", args=[pedido.numero])
        )
        self.assertEqual(pedido.estado, Pedido.PAGADO)
        self.assertEqual(pedido.total, Decimal("1200000"))
        self.assertEqual(pedido.detalles.count(), 1)
        self.assertEqual(pedido.detalles.first().cantidad, 2)
        self.assertEqual(pedido.tarjeta_ultimos4, "4242")
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 8)
        self.assertNotIn("carrito", self.client.session)
        self.assertTrue(pedido.factura)
        self.assertGreaterEqual(len(mail.outbox), 2)
        self.assertIn(pedido.numero, mail.outbox[0].subject)

    def test_envio_gratis_desde_el_umbral(self):
        barato = crear_producto(nombre="Cable", precio="400000", stock=5)
        self.client.post(reverse("pedidos:agregar", args=[barato.pk]), {"cantidad": 1})
        self.client.post(reverse("pedidos:checkout"), self.datos())
        pedido = Pedido.objects.get(cliente=self.usuario)
        self.assertEqual(pedido.envio, Decimal("25000"))
        self.assertEqual(pedido.total, Decimal("425000"))

    def test_compra_contraentrega_queda_pendiente(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 1}
        )
        self.client.post(
            reverse("pedidos:checkout"),
            self.datos(metodo_pago="contraentrega", numero_tarjeta="", titular="", vencimiento="", cvv=""),
        )
        pedido = Pedido.objects.get(cliente=self.usuario)
        self.assertEqual(pedido.estado, Pedido.PENDIENTE)
        self.assertEqual(pedido.tarjeta_ultimos4, "")

    def test_formulario_invalido_no_crea_pedido(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.producto.pk]), {"cantidad": 1}
        )
        respuesta = self.client.post(
            reverse("pedidos:checkout"), self.datos(numero_tarjeta="1234")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Pedido.objects.filter(cliente=self.usuario).exists())
        self.assertIn("carrito", self.client.session)

    def test_stock_insuficiente_ajusta_el_carrito(self):
        self.producto.stock = 1
        self.producto.save()
        session = self.client.session
        session["carrito"] = {str(self.producto.pk): 5}
        session.save()

        respuesta = self.client.post(reverse("pedidos:checkout"), self.datos())
        self.assertRedirects(respuesta, reverse("pedidos:carrito"))
        self.assertEqual(self.client.session["carrito"][str(self.producto.pk)], 1)
        self.assertFalse(Pedido.objects.filter(cliente=self.usuario).exists())

    def test_servicio_rechaza_carrito_vacio(self):
        carrito = Carrito(SimpleNamespace(session=self.client.session))
        with self.assertRaises(CarritoVacio):
            crear_pedido(cliente=self.usuario, carrito=carrito, datos=self.datos())

    def test_servicio_rechaza_stock_insuficiente(self):
        carrito = Carrito(SimpleNamespace(session=self.client.session))
        carrito._carrito[str(self.producto.pk)] = 99
        carrito.guardar()
        with self.assertRaises(StockInsuficiente):
            crear_pedido(cliente=self.usuario, carrito=carrito, datos=self.datos())


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class PedidosTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media = tempfile.mkdtemp()
        cls._override = override_settings(MEDIA_ROOT=cls._media)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        mail.outbox = []
        self.cliente = User.objects.create_user(
            "cliente", password="Clave123!", email="cliente@ejemplo.com"
        )
        self.otro = User.objects.create_user(
            "otro", password="Clave123!", email="otro@ejemplo.com"
        )
        self.vendedor = User.objects.create_user(
            "vendedor", password="Clave123!", is_staff=True
        )
        self.vendedor.perfil.rol = "vendedor"
        self.vendedor.perfil.save()
        self.producto = crear_producto(stock=10)
        self.pedido = crear_pedido_manual(self.cliente, self.producto, 2)

    def test_mis_pedidos_solo_muestra_los_propios(self):
        crear_pedido_manual(self.otro, self.producto, 1)
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.get(reverse("pedidos:mis_pedidos"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.context["pedidos"]), 1)
        self.assertContains(respuesta, self.pedido.numero)

    def test_cliente_no_puede_ver_pedido_ajeno(self):
        self.client.login(username="otro", password="Clave123!")
        respuesta = self.client.get(
            reverse("pedidos:detalle", args=[self.pedido.numero])
        )
        self.assertRedirects(respuesta, reverse("paginas:home"))

    def test_vendedor_puede_ver_pedido_ajeno(self):
        self.client.login(username="vendedor", password="Clave123!")
        respuesta = self.client.get(
            reverse("pedidos:detalle", args=[self.pedido.numero])
        )
        self.assertEqual(respuesta.status_code, 200)

    def test_factura_pdf_descargable(self):
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.get(reverse("pedidos:factura", args=[self.pedido.numero]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertIn("attachment", respuesta["Content-Disposition"])

    def test_generar_factura_crea_pdf(self):
        pdf = generar_factura(self.pedido)
        self.pedido.refresh_from_db()
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertTrue(self.pedido.factura.name.endswith(".pdf"))

    def test_cancelar_pedido_restaura_stock(self):
        stock_inicial = self.producto.stock
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.post(
            reverse("pedidos:cancelar", args=[self.pedido.numero])
        )
        self.assertRedirects(
            respuesta, reverse("pedidos:detalle", args=[self.pedido.numero])
        )
        self.pedido.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(self.pedido.estado, Pedido.CANCELADO)
        self.assertEqual(self.producto.stock, stock_inicial + 2)

    def test_no_se_puede_cancelar_pedido_entregado(self):
        self.pedido.estado = Pedido.ENTREGADO
        self.pedido.save()
        with self.assertRaises(ValueError):
            cancelar_pedido(self.pedido, self.cliente)

    def test_cliente_no_puede_cancelar_pedido_ajeno(self):
        self.client.login(username="otro", password="Clave123!")
        respuesta = self.client.post(
            reverse("pedidos:cancelar", args=[self.pedido.numero])
        )
        self.assertRedirects(respuesta, reverse("pedidos:mis_pedidos"))
        self.pedido.refresh_from_db()
        self.assertNotEqual(self.pedido.estado, Pedido.CANCELADO)

    def test_transiciones_de_estado_validas(self):
        cambiar_estado(self.pedido, Pedido.PREPARANDO, self.vendedor)
        cambiar_estado(self.pedido, Pedido.ENVIADO, self.vendedor)
        cambiar_estado(self.pedido, Pedido.ENTREGADO, self.vendedor)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.estado, Pedido.ENTREGADO)
        self.assertEqual(self.pedido.historial.count(), 3)

    def test_transicion_invalida_lanza_error(self):
        with self.assertRaises(ValueError):
            cambiar_estado(self.pedido, Pedido.ENTREGADO, self.vendedor)

    def test_confirmacion_y_detalle_del_pedido(self):
        self.client.login(username="cliente", password="Clave123!")
        for nombre in ("confirmacion", "detalle"):
            respuesta = self.client.get(reverse(f"pedidos:{nombre}", args=[self.pedido.numero]))
            self.assertEqual(respuesta.status_code, 200)
            self.assertContains(respuesta, self.pedido.numero)
