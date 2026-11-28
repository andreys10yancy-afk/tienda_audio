"""Pruebas del catálogo: modelos, API REST y vistas web."""

from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Categoria, Marca, Producto, ProductoImagen


def crear_catalogo():
    marca = Marca.objects.create(nombre="Shure", pais="Estados Unidos")
    categoria = Categoria.objects.create(
        nombre="Micrófonos", descripcion="Micrófonos de estudio", orden=1
    )
    producto = Producto.objects.create(
        nombre="SM58",
        marca=marca,
        categoria=categoria,
        precio=Decimal("549000"),
        precio_oferta=Decimal("499000"),
        stock=10,
        descripcion="Micrófono vocal dinámico.",
        sku="SON-001",
        destacado=True,
    )
    return marca, categoria, producto


class ModeloTests(TestCase):
    def setUp(self):
        self.marca, self.categoria, self.producto = crear_catalogo()

    def test_slug_incluye_marca_y_nombre(self):
        self.assertEqual(self.producto.slug, "shure-sm58")

    def test_precio_actual_usa_oferta(self):
        self.assertTrue(self.producto.tiene_oferta)
        self.assertEqual(self.producto.precio_actual, Decimal("499000"))
        self.assertEqual(self.producto.ahorro, Decimal("50000"))
        self.assertEqual(self.producto.descuento_porcentaje, 9)

    def test_oferta_invalida_se_ignora(self):
        self.producto.precio_oferta = Decimal("600000")
        self.producto.save()
        self.assertFalse(self.producto.tiene_oferta)
        self.assertEqual(self.producto.precio_actual, Decimal("549000"))

    def test_estado_de_stock(self):
        self.assertEqual(self.producto.stock_estado, "ok")
        self.producto.stock = 3
        self.assertEqual(self.producto.stock_estado, "bajo")
        self.producto.stock = 0
        self.assertEqual(self.producto.stock_estado, "agotado")
        self.assertFalse(self.producto.disponible)

    def test_imagen_placeholder_y_galeria(self):
        self.assertTrue(self.producto.imagen_url.endswith("img/productos/placeholder.svg"))
        imagen = ProductoImagen.objects.create(
            producto=self.producto,
            imagen="img/productos/shure-sm58-2.svg",
            alt="Vista lateral",
            orden=1,
        )
        self.assertIn("shure-sm58-2.svg", imagen.url)
        self.assertEqual(self.producto.imagen_principal, imagen)
        self.assertIn("shure-sm58-2.svg", self.producto.imagen_url)

    def test_url_absoluta_del_producto(self):
        self.assertEqual(
            self.producto.get_absolute_url(),
            reverse("catalogo:detalle", kwargs={"slug": self.producto.slug}),
        )


class ApiTests(APITestCase):
    def setUp(self):
        self.marca, self.categoria, self.producto = crear_catalogo()
        self.otra_categoria = Categoria.objects.create(nombre="Interfaces", orden=2)
        Producto.objects.create(
            nombre="Scarlett 2i2",
            marca=Marca.objects.create(nombre="Focusrite"),
            categoria=self.otra_categoria,
            precio=Decimal("999000"),
            stock=0,
        )
        self.staff = User.objects.create_user(
            "vendedor", password="Clave123!", is_staff=True
        )
        self.cliente = User.objects.create_user("cliente", password="Clave123!")

    def test_lista_publica_de_productos(self):
        respuesta = self.client.get("/api/productos/")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data["count"], 2)
        self.assertEqual(len(respuesta.data["results"]), 2)

    def test_detalle_de_producto(self):
        respuesta = self.client.get(f"/api/productos/{self.producto.pk}/")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data["nombre"], "SM58")
        self.assertEqual(respuesta.data["marca"]["nombre"], "Shure")
        self.assertTrue(respuesta.data["tiene_oferta"])

    def test_lista_de_categorias_y_marcas(self):
        categorias = self.client.get("/api/categorias/")
        marcas = self.client.get("/api/marcas/")
        self.assertEqual(categorias.status_code, status.HTTP_200_OK)
        self.assertEqual(categorias.data["count"], 2)
        self.assertEqual(marcas.status_code, status.HTTP_200_OK)
        self.assertEqual(marcas.data["count"], 2)

    def test_filtros_por_categoria_marca_y_precio(self):
        respuesta = self.client.get(
            "/api/productos/", {"categoria": "microfonos", "precio_max": 600000}
        )
        self.assertEqual(respuesta.data["count"], 1)
        respuesta = self.client.get("/api/productos/", {"marca": "focusrite"})
        self.assertEqual(respuesta.data["count"], 1)

    def test_filtro_de_ofertas_y_destacados(self):
        ofertas = self.client.get("/api/productos/", {"oferta": "true"})
        destacados = self.client.get("/api/productos/", {"destacado": "true"})
        self.assertEqual(ofertas.data["count"], 1)
        self.assertEqual(destacados.data["count"], 1)

    def test_busqueda_y_orden(self):
        respuesta = self.client.get("/api/productos/", {"search": "scarlett"})
        self.assertEqual(respuesta.data["count"], 1)
        respuesta = self.client.get("/api/productos/", {"ordering": "-precio"})
        nombres = [p["nombre"] for p in respuesta.data["results"]]
        self.assertEqual(nombres[0], "Scarlett 2i2")

    def test_crear_producto_requiere_staff(self):
        datos = {
            "nombre": "NT1",
            "marca_id": self.marca.pk,
            "categoria_id": self.categoria.pk,
            "precio": "799000",
            "stock": 5,
        }
        anonimo = self.client.post("/api/productos/", datos)
        self.assertEqual(anonimo.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.cliente)
        sin_permiso = self.client.post("/api/productos/", datos)
        self.assertEqual(sin_permiso.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.staff)
        creado = self.client.post("/api/productos/", datos)
        self.assertEqual(creado.status_code, status.HTTP_201_CREATED)
        self.assertEqual(creado.data["nombre"], "NT1")

    def test_actualizar_y_eliminar_como_staff(self):
        self.client.force_authenticate(self.staff)
        respuesta = self.client.patch(
            f"/api/productos/{self.producto.pk}/", {"stock": 25}
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data["stock"], 25)
        borrado = self.client.delete(f"/api/productos/{self.producto.pk}/")
        self.assertEqual(borrado.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Producto.objects.filter(pk=self.producto.pk).exists())


class VistasWebTests(TestCase):
    def setUp(self):
        self.marca, self.categoria, self.producto = crear_catalogo()
        self.otra = Producto.objects.create(
            nombre="HD 600",
            marca=Marca.objects.create(nombre="Sennheiser"),
            categoria=Categoria.objects.create(nombre="Audífonos", orden=2),
            precio=Decimal("1299000"),
            stock=0,
        )

    def test_catalogo_lista_solo_activos(self):
        self.otra.activo = False
        self.otra.save()
        respuesta = self.client.get(reverse("catalogo:lista"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "SM58")
        self.assertNotContains(respuesta, "HD 600")

    def test_filtro_por_categoria_y_busqueda(self):
        respuesta = self.client.get(reverse("catalogo:lista"), {"categoria": "microfonos"})
        self.assertEqual(respuesta.context["total"], 1)
        respuesta = self.client.get(reverse("catalogo:lista"), {"q": "sennheiser"})
        self.assertEqual(respuesta.context["total"], 1)
        self.assertContains(respuesta, "HD 600")

    def test_filtro_por_precio_y_disponibilidad(self):
        respuesta = self.client.get(
            reverse("catalogo:lista"), {"precio_min": 1000000, "disponible": "1"}
        )
        self.assertEqual(respuesta.context["total"], 0)
        respuesta = self.client.get(reverse("catalogo:lista"), {"precio_max": 600000})
        self.assertEqual(respuesta.context["total"], 1)

    def test_ofertas_solo_muestra_descuentos(self):
        respuesta = self.client.get(reverse("catalogo:ofertas"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["total"], 1)
        self.assertContains(respuesta, "SM58")
        self.assertNotContains(respuesta, "HD 600")

    def test_detalle_muestra_galeria_y_relacionados(self):
        ProductoImagen.objects.create(
            producto=self.producto,
            imagen="img/productos/shure-sm58-1.svg",
            orden=1,
        )
        respuesta = self.client.get(self.producto.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "shure-sm58-1.svg")
        self.assertContains(respuesta, "SM58")
        self.assertEqual(respuesta.context["producto"], self.producto)

    def test_detalle_de_producto_inactivo_devuelve_404(self):
        self.producto.activo = False
        self.producto.save()
        respuesta = self.client.get(self.producto.get_absolute_url())
        self.assertEqual(respuesta.status_code, 404)
