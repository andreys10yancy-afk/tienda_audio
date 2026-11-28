"""Pruebas de la página de inicio, páginas informativas y contacto."""

from decimal import Decimal

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from catalogo.models import Categoria, Marca, Producto
from catalogo.utils import formato_cop

from .models import MensajeContacto


class HomeTests(TestCase):
    def setUp(self):
        self.marca = Marca.objects.create(nombre="Shure")
        self.categoria = Categoria.objects.create(nombre="Micrófonos", orden=1)
        self.destacado = Producto.objects.create(
            nombre="SM58",
            marca=self.marca,
            categoria=self.categoria,
            precio=Decimal("549000"),
            stock=5,
            destacado=True,
        )
        self.oferta = Producto.objects.create(
            nombre="SM7B",
            marca=self.marca,
            categoria=self.categoria,
            precio=Decimal("1799000"),
            precio_oferta=Decimal("1499000"),
            stock=3,
        )

    def test_home_muestra_categorias_destacados_y_ofertas(self):
        respuesta = self.client.get(reverse("paginas:home"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "SONORA")
        self.assertContains(respuesta, "SM58")
        self.assertContains(respuesta, "SM7B")
        self.assertContains(respuesta, "Micrófonos")
        self.assertEqual(len(respuesta.context["categorias"]), 1)

    def test_home_cuenta_productos_del_carrito(self):
        self.client.post(
            reverse("pedidos:agregar", args=[self.destacado.pk]), {"cantidad": 2}
        )
        respuesta = self.client.get(reverse("paginas:home"))
        self.assertEqual(respuesta.context["carrito_cantidad"], 2)

    def test_paginas_informativas_responden(self):
        for nombre in ("nosotros", "faq", "garantia", "devoluciones", "contacto"):
            respuesta = self.client.get(reverse(f"paginas:{nombre}"))
            self.assertEqual(respuesta.status_code, 200, nombre)


class FormatoCopTests(TestCase):
    def test_formato_de_pesos_colombianos(self):
        self.assertEqual(formato_cop(450000), "$ 450.000")
        self.assertEqual(formato_cop(Decimal("1299000")), "$ 1.299.000")
        self.assertEqual(formato_cop(0), "$ 0")

    def test_formato_tolerante_a_valores_invalidos(self):
        self.assertEqual(formato_cop(None), "$ 0")
        self.assertEqual(formato_cop("no-es-numero"), "$ 0")


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ContactoTests(TestCase):
    def setUp(self):
        mail.outbox = []

    def datos(self, **extra):
        base = {
            "nombre": "Ana Gómez",
            "email": "ana@ejemplo.com",
            "telefono": "3001234567",
            "asunto": "producto",
            "mensaje": "Quisiera saber si el micrófono incluye estuche.",
            "acepta_politica": True,
        }
        base.update(extra)
        return base

    def test_contacto_valido_guarda_y_envia_correo(self):
        respuesta = self.client.post(reverse("paginas:contacto"), self.datos())
        self.assertRedirects(respuesta, reverse("paginas:contacto"))
        self.assertEqual(MensajeContacto.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Ana Gómez", mail.outbox[0].body)

    def test_contacto_exige_mensaje_minimo(self):
        respuesta = self.client.post(
            reverse("paginas:contacto"), self.datos(mensaje="Corto")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(MensajeContacto.objects.count(), 0)
        self.assertContains(respuesta, "al menos 15 caracteres")

    def test_contacto_exige_autorizacion_de_datos(self):
        datos = self.datos()
        datos.pop("acepta_politica")
        respuesta = self.client.post(reverse("paginas:contacto"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(MensajeContacto.objects.count(), 0)

    def test_telefono_invalido(self):
        respuesta = self.client.post(
            reverse("paginas:contacto"), self.datos(telefono="12")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(MensajeContacto.objects.count(), 0)


class Error404Tests(TestCase):
    def test_pagina_inexistente_usa_plantilla_personalizada(self):
        respuesta = self.client.get("/esta-pagina-no-existe/")
        self.assertEqual(respuesta.status_code, 404)
        self.assertContains(respuesta, "Esta página se quedó sin señal", status_code=404)
        self.assertContains(respuesta, "404", status_code=404)
