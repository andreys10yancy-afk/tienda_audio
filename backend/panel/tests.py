"""Pruebas del panel de vendedor y administrador."""

from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogo.models import Categoria, Marca, Producto
from cuentas.models import PerfilUsuario
from pedidos.models import DetallePedido, Pedido

from .forms import ProductoForm


def crear_producto(nombre="SM58", precio="549000", stock=10):
    marca, _ = Marca.objects.get_or_create(nombre="Shure")
    categoria, _ = Categoria.objects.get_or_create(nombre="Micrófonos", orden=1)
    return Producto.objects.create(
        nombre=nombre,
        marca=marca,
        categoria=categoria,
        precio=Decimal(precio),
        stock=stock,
        descripcion="Producto de prueba para el panel.",
    )


def crear_pedido(cliente, producto, cantidad=1, estado=Pedido.PAGADO):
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
        subtotal=producto.precio_actual * cantidad,
        envio=Decimal("0"),
        total=producto.precio_actual * cantidad,
    )
    DetallePedido.objects.create(
        pedido=pedido,
        producto=producto,
        nombre_producto=f"{producto.marca.nombre} {producto.nombre}",
        precio_unitario=producto.precio_actual,
        cantidad=cantidad,
    )
    return pedido


class PanelBaseTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            "admin", password="Clave123!", is_staff=True, is_superuser=True
        )
        self.admin.perfil.rol = PerfilUsuario.ADMIN
        self.admin.perfil.save()
        self.vendedor = User.objects.create_user(
            "vendedor", password="Clave123!", is_staff=True
        )
        self.vendedor.perfil.rol = PerfilUsuario.VENDEDOR
        self.vendedor.perfil.save()
        self.cliente = User.objects.create_user(
            "cliente", password="Clave123!", email="cliente@ejemplo.com"
        )
        self.producto = crear_producto()

    def login_admin(self):
        self.client.login(username="admin", password="Clave123!")

    def login_vendedor(self):
        self.client.login(username="vendedor", password="Clave123!")


class DashboardTests(PanelBaseTests):
    def test_dashboard_muestra_indicadores(self):
        self.login_vendedor()
        crear_pedido(self.cliente, self.producto, 2)
        self.producto.stock = 2
        self.producto.save()
        respuesta = self.client.get(reverse("panel:dashboard"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["pedidos_hoy"], 1)
        self.assertEqual(respuesta.context["stock_bajo"], 1)
        self.assertContains(respuesta, "Resumen general")
        self.assertContains(respuesta, "Alertas de stock")


class ProductosPanelTests(PanelBaseTests):
    def datos_producto(self, **extra):
        datos = {
            "nombre": "Nuevo Micrófono",
            "sku": "SON-999",
            "marca": self.producto.marca.pk,
            "categoria": self.producto.categoria.pk,
            "precio": "250000",
            "precio_oferta": "",
            "stock": "6",
            "descripcion": "Micrófono creado desde el panel.",
            "imagen": "img/productos/placeholder.svg",
            "potencia_w": "",
            "impedancia_ohm": "",
            "conectividad": "XLR",
            "garantia_meses": "12",
            "imagenes-TOTAL_FORMS": "2",
            "imagenes-INITIAL_FORMS": "0",
            "imagenes-MIN_NUM_FORMS": "0",
            "imagenes-MAX_NUM_FORMS": "1000",
            "imagenes-0-imagen": "",
            "imagenes-0-alt": "",
            "imagenes-0-orden": "0",
            "imagenes-1-imagen": "",
            "imagenes-1-alt": "",
            "imagenes-1-orden": "0",
        }
        datos.update(extra)
        return datos

    def test_listado_y_filtro_de_stock_bajo(self):
        self.login_vendedor()
        crear_producto(nombre="Cable", stock=1)
        respuesta = self.client.get(reverse("panel:productos"), {"stock": "bajo"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["total"], 1)
        self.assertContains(respuesta, "Cable")

    def test_crear_producto_desde_el_panel(self):
        self.login_vendedor()
        respuesta = self.client.post(
            reverse("panel:producto_crear"), self.datos_producto()
        )
        self.assertRedirects(respuesta, reverse("panel:productos"))
        self.assertTrue(Producto.objects.filter(nombre="Nuevo Micrófono").exists())

    def test_editar_producto(self):
        self.login_vendedor()
        respuesta = self.client.post(
            reverse("panel:producto_editar", args=[self.producto.pk]),
            self.datos_producto(nombre="SM58 actualizado", stock="8"),
        )
        self.assertRedirects(respuesta, reverse("panel:productos"))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.nombre, "SM58 actualizado")
        self.assertEqual(self.producto.stock, 8)

    def test_eliminar_producto_sin_pedidos(self):
        self.login_vendedor()
        producto = crear_producto(nombre="Temporal")
        respuesta = self.client.post(
            reverse("panel:producto_eliminar", args=[producto.pk])
        )
        self.assertRedirects(respuesta, reverse("panel:productos"))
        self.assertFalse(Producto.objects.filter(pk=producto.pk).exists())

    def test_eliminar_producto_con_pedidos_lo_desactiva(self):
        self.login_vendedor()
        crear_pedido(self.cliente, self.producto)
        respuesta = self.client.post(
            reverse("panel:producto_eliminar", args=[self.producto.pk])
        )
        self.assertRedirects(respuesta, reverse("panel:productos"))
        self.producto.refresh_from_db()
        self.assertFalse(self.producto.activo)

    def test_formulario_rechaza_oferta_mayor_al_precio(self):
        form = ProductoForm(
            {
                "nombre": "Oferta inválida",
                "sku": "",
                "marca": self.producto.marca.pk,
                "categoria": self.producto.categoria.pk,
                "precio": "100000",
                "precio_oferta": "120000",
                "stock": "2",
                "descripcion": "",
                "imagen": "",
                "potencia_w": "",
                "impedancia_ohm": "",
                "conectividad": "",
                "garantia_meses": "12",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("precio_oferta", form.errors)


class PedidosPanelTests(PanelBaseTests):
    def test_listado_y_filtro_por_estado(self):
        self.login_vendedor()
        pedido = crear_pedido(self.cliente, self.producto, estado=Pedido.PAGADO)
        crear_pedido(self.cliente, self.producto, estado=Pedido.ENVIADO)
        respuesta = self.client.get(reverse("panel:pedidos"), {"estado": "pagado"})
        self.assertEqual(respuesta.context["total"], 1)
        self.assertContains(respuesta, pedido.numero)

    def test_cambiar_estado_del_pedido(self):
        self.login_vendedor()
        pedido = crear_pedido(self.cliente, self.producto, estado=Pedido.PAGADO)
        respuesta = self.client.post(
            reverse("panel:pedido_estado", args=[pedido.numero]),
            {"estado": Pedido.PREPARANDO, "nota": "Listo para empacar."},
        )
        self.assertRedirects(
            respuesta, reverse("panel:pedido_detalle", args=[pedido.numero])
        )
        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, Pedido.PREPARANDO)
        self.assertTrue(pedido.historial.filter(nota="Listo para empacar.").exists())

    def test_no_permite_saltar_estados(self):
        self.login_vendedor()
        pedido = crear_pedido(self.cliente, self.producto, estado=Pedido.PAGADO)
        respuesta = self.client.post(
            reverse("panel:pedido_estado", args=[pedido.numero]),
            {"estado": Pedido.ENTREGADO},
        )
        self.assertRedirects(
            respuesta, reverse("panel:pedido_detalle", args=[pedido.numero])
        )
        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, Pedido.PAGADO)


class UsuariosPanelTests(PanelBaseTests):
    def test_solo_admin_ve_usuarios(self):
        self.login_vendedor()
        self.assertRedirects(
            self.client.get(reverse("panel:usuarios")), reverse("paginas:home")
        )

    def test_admin_cambia_rol_y_estado(self):
        self.login_admin()
        respuesta = self.client.post(
            reverse("panel:usuario_editar", args=[self.cliente.pk]),
            {"rol": PerfilUsuario.VENDEDOR, "activo": "1"},
        )
        self.assertRedirects(respuesta, reverse("panel:usuarios"))
        self.cliente.perfil.refresh_from_db()
        self.cliente.refresh_from_db()
        self.assertEqual(self.cliente.perfil.rol, PerfilUsuario.VENDEDOR)
        self.assertTrue(self.cliente.is_active)

    def test_admin_puede_desactivar_a_otro_usuario(self):
        self.login_admin()
        self.client.post(
            reverse("panel:usuario_editar", args=[self.cliente.pk]),
            {"rol": PerfilUsuario.CLIENTE},
        )
        self.cliente.refresh_from_db()
        self.assertFalse(self.cliente.is_active)

    def test_admin_no_puede_quitarse_su_propio_rol(self):
        self.login_admin()
        self.client.post(
            reverse("panel:usuario_editar", args=[self.admin.pk]),
            {"rol": PerfilUsuario.CLIENTE, "activo": "1"},
        )
        self.admin.perfil.refresh_from_db()
        self.assertEqual(self.admin.perfil.rol, PerfilUsuario.ADMIN)


class EstadisticasTests(PanelBaseTests):
    def test_estadisticas_calculan_ventas_y_ranking(self):
        self.login_admin()
        pedido = crear_pedido(self.cliente, self.producto, cantidad=2)
        respuesta = self.client.get(reverse("panel:estadisticas"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["ventas_mes_actual"], pedido.total)
        self.assertEqual(respuesta.context["pedidos_mes_actual"], 1)
        self.assertTrue(
            any("SM58" in p["nombre_producto"] for p in respuesta.context["top_productos"])
        )
        self.assertContains(respuesta, "Ventas de los últimos 12 meses")

    def test_estadisticas_solo_admin(self):
        self.login_vendedor()
        self.assertRedirects(
            self.client.get(reverse("panel:estadisticas")), reverse("paginas:home")
        )

    def test_alerta_de_stock_bajo(self):
        self.login_admin()
        self.producto.stock = 1
        self.producto.save()
        respuesta = self.client.get(reverse("panel:estadisticas"))
        self.assertIn(self.producto, respuesta.context["stock_bajo"])
