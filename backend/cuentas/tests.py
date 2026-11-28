"""Pruebas de cuentas: registro, acceso, perfil y roles."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import PerfilUsuario


class RegistroTests(TestCase):
    def datos(self, **extra):
        base = {
            "username": "nuevo",
            "first_name": "Nuevo",
            "last_name": "Usuario",
            "email": "nuevo@ejemplo.com",
            "telefono": "3001234567",
            "password1": "ClaveSegura123!",
            "password2": "ClaveSegura123!",
            "acepta_terminos": True,
        }
        base.update(extra)
        return base

    def test_registro_crea_usuario_y_perfil_cliente(self):
        respuesta = self.client.post(reverse("cuentas:registro"), self.datos())
        self.assertRedirects(respuesta, reverse("paginas:home"))
        usuario = User.objects.get(username="nuevo")
        self.assertEqual(usuario.email, "nuevo@ejemplo.com")
        self.assertEqual(usuario.perfil.rol, PerfilUsuario.CLIENTE)
        self.assertTrue(usuario.check_password("ClaveSegura123!"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)

    def test_registro_rechaza_correo_duplicado(self):
        User.objects.create_user("existente", email="nuevo@ejemplo.com", password="Clave123!")
        respuesta = self.client.post(reverse("cuentas:registro"), self.datos())
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(User.objects.filter(username="nuevo").exists())
        self.assertContains(respuesta, "Ya existe una cuenta")

    def test_registro_exige_terminos(self):
        datos = self.datos()
        datos.pop("acepta_terminos")
        respuesta = self.client.post(reverse("cuentas:registro"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(User.objects.filter(username="nuevo").exists())

    def test_usuario_autenticado_no_ve_el_formulario_de_registro(self):
        User.objects.create_user("cliente", password="Clave123!")
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.get(reverse("cuentas:registro"))
        self.assertRedirects(respuesta, reverse("paginas:home"))


class AccesoTests(TestCase):
    def setUp(self):
        self.cliente = User.objects.create_user(
            "cliente", password="Clave123!", email="cliente@ejemplo.com"
        )
        self.vendedor = User.objects.create_user(
            "vendedor", password="Clave123!", is_staff=True
        )
        self.vendedor.perfil.rol = PerfilUsuario.VENDEDOR
        self.vendedor.perfil.save()
        self.admin = User.objects.create_user(
            "admin", password="Clave123!", is_staff=True, is_superuser=True
        )
        self.admin.perfil.rol = PerfilUsuario.ADMIN
        self.admin.perfil.save()

    def test_login_y_logout(self):
        respuesta = self.client.post(
            reverse("cuentas:login"),
            {"username": "cliente", "password": "Clave123!"},
        )
        self.assertRedirects(respuesta, reverse("paginas:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.cliente.pk)
        respuesta = self.client.post(reverse("cuentas:logout"))
        self.assertRedirects(respuesta, reverse("paginas:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_incorrecto_muestra_error(self):
        respuesta = self.client.post(
            reverse("cuentas:login"),
            {"username": "cliente", "password": "incorrecta"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Usuario o contraseña incorrectos")

    def test_perfil_requiere_login(self):
        respuesta = self.client.get(reverse("cuentas:perfil"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_perfil_actualiza_datos(self):
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.post(
            reverse("cuentas:perfil"),
            {
                "first_name": "Carlos",
                "last_name": "Actualizado",
                "email": "nuevo-correo@ejemplo.com",
                "telefono": "3105557788",
                "direccion": "Carrera 10 # 20-30",
                "ciudad": "Medellín",
                "departamento": "Antioquia",
            },
        )
        self.assertRedirects(respuesta, reverse("cuentas:perfil"))
        self.cliente.refresh_from_db()
        self.cliente.perfil.refresh_from_db()
        self.assertEqual(self.cliente.first_name, "Carlos")
        self.assertEqual(self.cliente.email, "nuevo-correo@ejemplo.com")
        self.assertEqual(self.cliente.perfil.ciudad, "Medellín")

    def test_perfil_rechaza_correo_de_otro_usuario(self):
        self.vendedor.email = "vendedor@ejemplo.com"
        self.vendedor.save()
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.post(
            reverse("cuentas:perfil"),
            {
                "first_name": "Carlos",
                "last_name": "Cliente",
                "email": "vendedor@ejemplo.com",
                "telefono": "",
                "direccion": "",
                "ciudad": "",
                "departamento": "",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya está en uso")

    def test_cambio_de_contrasena(self):
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.post(
            reverse("cuentas:password"),
            {
                "old_password": "Clave123!",
                "new_password1": "NuevaClave456!",
                "new_password2": "NuevaClave456!",
            },
        )
        self.assertRedirects(respuesta, reverse("cuentas:perfil"))
        self.cliente.refresh_from_db()
        self.assertTrue(self.cliente.check_password("NuevaClave456!"))

    def test_cliente_no_entra_al_panel(self):
        self.client.login(username="cliente", password="Clave123!")
        respuesta = self.client.get(reverse("panel:dashboard"))
        self.assertRedirects(respuesta, reverse("paginas:home"))

    def test_vendedor_entra_a_productos_pero_no_a_usuarios(self):
        self.client.login(username="vendedor", password="Clave123!")
        self.assertEqual(self.client.get(reverse("panel:productos")).status_code, 200)
        self.assertRedirects(
            self.client.get(reverse("panel:usuarios")), reverse("paginas:home")
        )
        self.assertRedirects(
            self.client.get(reverse("panel:estadisticas")), reverse("paginas:home")
        )

    def test_admin_entra_a_todo_el_panel(self):
        self.client.login(username="admin", password="Clave123!")
        for nombre in ("dashboard", "productos", "pedidos", "usuarios", "estadisticas"):
            respuesta = self.client.get(reverse(f"panel:{nombre}"))
            self.assertEqual(respuesta.status_code, 200, nombre)
