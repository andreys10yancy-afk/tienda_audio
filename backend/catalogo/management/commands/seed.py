"""Carga datos de demostración en PostgreSQL.

Uso:  python manage.py seed
Se puede ejecutar varias veces: no duplica registros y actualiza los datos base.
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from catalogo.imagenes import generar_placeholder, rutas_imagenes_producto
from catalogo.models import Categoria, Marca, Producto, ProductoImagen
from cuentas.models import PerfilUsuario
from paginas.models import MensajeContacto
from pedidos.facturas import generar_factura
from pedidos.models import DetallePedido, HistorialEstadoPedido, Pedido

CATEGORIAS = [
    ("Audífonos y diademas", "auriculares", "Escucha crítica, monitorización y uso diario.", 1),
    ("Parlantes y monitores", "parlante", "Monitores de estudio y parlantes portátiles.", 2),
    ("Amplificadores", "amplificador", "Amplificación y mezcla para estudio o escenario.", 3),
    ("Micrófonos", "microfono", "Captación para voz, instrumentos y podcast.", 4),
    ("Interfaces de audio", "interfaz", "Conversión y conexión de estudio a la computadora.", 5),
    ("Cables y accesorios", "cable", "Todo lo que hace falta para conectar tu equipo.", 6),
]

MARCAS = [
    ("Sennheiser", "Alemania"),
    ("Audio-Technica", "Japón"),
    ("JBL", "Estados Unidos"),
    ("Shure", "Estados Unidos"),
    ("Focusrite", "Reino Unido"),
    ("Yamaha", "Japón"),
    ("KRK", "Estados Unidos"),
    ("Behringer", "Alemania"),
    ("Sony", "Japón"),
    ("Rode", "Australia"),
    ("AKG", "Austria"),
    ("Mackie", "Estados Unidos"),
]

# (marca, nombre, categoría, precio, precio_oferta, stock, descripción,
#  potencia, impedancia, conectividad, destacado)
PRODUCTOS = [
    ("Sennheiser", "HD 600", "audifonos-y-diademas", 1299000, 1099000, 8,
     "Audífono abierto de referencia con sonido natural y una escena sonora amplia. Ideal para mezcla y escucha crítica.",
     "—", "300 Ω", "Jack 6.35 mm", True),
    ("Sennheiser", "HD 560S", "audifonos-y-diademas", 899000, None, 12,
     "Diadema abierta con respuesta neutra y gran detalle, pensada para productores y audiófilos.",
     "—", "120 Ω", "Jack 3.5 / 6.35 mm", True),
    ("Audio-Technica", "ATH-M50x", "audifonos-y-diademas", 749000, 629000, 20,
     "Audífono monitor cerrado muy popular por sus graves definidos y su construcción plegable.",
     "—", "38 Ω", "Jack 3.5 mm / XLR", True),
    ("Sony", "WH-1000XM5", "audifonos-y-diademas", 1499000, 1299000, 6,
     "Diadema inalámbrica con cancelación activa de ruido líder en el mercado y hasta 30 h de batería.",
     "—", "—", "Bluetooth 5.2 / Jack 3.5 mm", True),
    ("AKG", "K702", "audifonos-y-diademas", 699000, None, 10,
     "Audífono abierto de monitorización con drivers planares y escena sonora tridimensional.",
     "—", "62 Ω", "XLR / Jack 6.35 mm", False),
    ("JBL", "Tune 770NC", "audifonos-y-diademas", 449000, 379000, 25,
     "Diadema inalámbrica accesible con cancelación de ruido adaptativa y 70 h de autonomía.",
     "—", "—", "Bluetooth 5.3", False),
    ("JBL", "Flip 6", "parlantes-y-monitores", 549000, None, 18,
     "Parlante portátil resistente al agua con sonido JBL Original Pro y 12 h de batería.",
     "30 W", "—", "Bluetooth 5.1", True),
    ("KRK", "Rokit 5 G4", "parlantes-y-monitores", 1199000, None, 7,
     "Monitor de estudio de 5 pulgadas con DSP de 25 ajustes y woofer de vidrio compuesto.",
     "65 W", "—", "XLR / TRS", True),
    ("Yamaha", "HS5", "parlantes-y-monitores", 999000, None, 9,
     "Monitor de estudio de referencia en home studios: respuesta plana y cono de baja distorsión.",
     "45 W", "—", "XLR / TRS", False),
    ("JBL", "Charge 5", "parlantes-y-monitores", 699000, 599000, 15,
     "Parlante portátil con powerbank integrado, resistencia IP67 y 20 h de reproducción.",
     "40 W", "—", "Bluetooth 5.1", False),
    ("Mackie", "CR3-X", "parlantes-y-monitores", 429000, None, 14,
     "Parlantes de escritorio compactos con ecualización de sala y entrada para audífonos.",
     "50 W", "—", "TRS / RCA", False),
    ("Yamaha", "A-S301", "amplificadores", 1899000, None, 4,
     "Amplificador integrado estéreo con DAC integrado, entrada óptica y circuito de baja distorsión.",
     "60 W x 2", "8 Ω", "RCA / Óptica", False),
    ("Behringer", "A800", "amplificadores", 899000, None, 6,
     "Amplificador de potencia clase D de diseño estudiantil con ventilación frontal.",
     "800 W", "4-8 Ω", "XLR / TRS", False),
    ("Yamaha", "MG10XU", "amplificadores", 1099000, None, 5,
     "Mezclador de 10 canales con efectos SPX, interfaz USB y entradas de micrófono.",
     "—", "—", "XLR / TRS / USB", False),
    ("Behringer", "Xenyx 802", "amplificadores", 349000, 299000, 11,
     "Mezclador analógico compacto de 8 canales ideal para prácticas y podcasts.",
     "—", "—", "XLR / TRS", False),
    ("Shure", "SM58", "microfonos", 549000, None, 22,
     "El micrófono vocal dinámico más usado del mundo: robusto y con respuesta cálida.",
     "—", "—", "XLR", True),
    ("Shure", "SM7B", "microfonos", 1799000, None, 3,
     "Micrófono dinámico de gran diafragma, referencia para podcast y voz en estudio.",
     "—", "—", "XLR", False),
    ("Audio-Technica", "AT2020", "microfonos", 449000, 399000, 16,
     "Micrófono condensador de diafragma grande con versión USB para grabación en casa.",
     "—", "—", "XLR / USB", False),
    ("Rode", "NT1-A", "microfonos", 799000, None, 8,
     "Condensador de estudio con ruido propio muy bajo y respuesta extendida.",
     "—", "—", "XLR", False),
    ("Rode", "Wireless GO II", "microfonos", 1099000, None, 5,
     "Sistema inalámbrico de dos canales compacto con grabación de respaldo integrada.",
     "—", "—", "Inalámbrico 2.4 GHz", False),
    ("Focusrite", "Scarlett 2i2 4th Gen", "interfaces-de-audio", 999000, 899000, 10,
     "Interfaz USB de 2 entradas y 2 salidas con preamplificadores de última generación.",
     "—", "—", "USB-C", True),
    ("Focusrite", "Scarlett Solo 4th Gen", "interfaces-de-audio", 699000, None, 14,
     "Interfaz de entrada para cantautores y podcasters: un micrófono y un instrumento.",
     "—", "—", "USB-C", False),
    ("Yamaha", "AG03 MK2", "interfaces-de-audio", 749000, None, 9,
     "Consola de mezcla de 3 canales con interfaz USB para streaming y grabación.",
     "—", "—", "USB-C", False),
    ("Behringer", "U-Phoria UM2", "interfaces-de-audio", 249000, 219000, 20,
     "Interfaz USB de 2 entradas económica con preamplificador XENYX y monitorización.",
     "—", "—", "USB", False),
    ("Focusrite", "Clarett+ 2Pre", "interfaces-de-audio", 2199000, None, 2,
     "Interfaz profesional con preamplificadores de bajo ruido y conversión de 32 bits.",
     "—", "—", "USB-C", False),
    ("Sennheiser", "Cable XLR 3 m", "cables-y-accesorios", 49000, None, 50,
     "Cable balanceado XLR macho a hembra de 3 metros para micrófonos y monitores.",
     "—", "—", "XLR", False),
    ("Behringer", "Cable Jack 6.35 mm 5 m", "cables-y-accesorios", 39000, None, 40,
     "Cable mono de 5 metros con conectores Jack 6.35 mm para instrumentos.",
     "—", "—", "Jack 6.35 mm", False),
    ("Mackie", "Soporte de micrófono", "cables-y-accesorios", 89000, None, 18,
     "Soporte de pie plegable con brazo giratorio para micrófono.",
     "—", "—", "—", False),
    ("Rode", "Filtro antipop", "cables-y-accesorios", 45000, 39000, 30,
     "Filtro de malla doble que reduce los sonidos explosivos al grabar voz.",
     "—", "—", "—", False),
    ("Audio-Technica", "Pedal de pie para micrófono", "cables-y-accesorios", 69000, None, 12,
     "Pedal de conmutación momento-on/off con conector XLR para micrófono.",
     "—", "—", "XLR", False),
]

USUARIOS_DEMO = [
    {
        "username": "admin",
        "password": "Admin123!",
        "email": "admin@sonora.com.co",
        "first_name": "Ana",
        "last_name": "Administradora",
        "rol": PerfilUsuario.ADMIN,
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "vendedor",
        "password": "Vendedor123!",
        "email": "vendedor@sonora.com.co",
        "first_name": "Valentina",
        "last_name": "Vendedora",
        "rol": PerfilUsuario.VENDEDOR,
        "is_staff": True,
        "is_superuser": False,
    },
    {
        "username": "cliente",
        "password": "Cliente123!",
        "email": "cliente@sonora.com.co",
        "first_name": "Carlos",
        "last_name": "Cliente",
        "rol": PerfilUsuario.CLIENTE,
        "is_staff": False,
        "is_superuser": False,
        "telefono": "300 123 4567",
        "direccion": "Calle 45 # 12-34, Chapinero",
        "ciudad": "Bogotá",
        "departamento": "Cundinamarca",
    },
    {
        "username": "maria",
        "password": "Maria123!",
        "email": "maria@sonora.com.co",
        "first_name": "María",
        "last_name": "Gómez",
        "rol": PerfilUsuario.CLIENTE,
        "is_staff": False,
        "is_superuser": False,
        "telefono": "310 555 7788",
        "direccion": "Carrera 70 # 10-20",
        "ciudad": "Medellín",
        "departamento": "Antioquia",
    },
    {
        "username": "lucia",
        "password": "Lucia123!",
        "email": "lucia@sonora.com.co",
        "first_name": "Lucía",
        "last_name": "Martínez",
        "rol": PerfilUsuario.CLIENTE,
        "is_staff": False,
        "is_superuser": False,
        "telefono": "315 222 3344",
        "direccion": "Avenida 5N # 23-45",
        "ciudad": "Cali",
        "departamento": "Valle del Cauca",
    },
]


class Command(BaseCommand):
    help = "Carga categorías, marcas, productos, usuarios y pedidos de demostración."

    def handle(self, *args, **options):
        generar_placeholder()

        categorias = {}
        for nombre, icono, descripcion, orden in CATEGORIAS:
            categoria, _ = Categoria.objects.update_or_create(
                slug=slugify(nombre),
                defaults={
                    "nombre": nombre,
                    "icono": icono,
                    "descripcion": descripcion,
                    "orden": orden,
                },
            )
            categorias[categoria.slug] = categoria

        for nombre, pais in MARCAS:
            Marca.objects.update_or_create(
                slug=slugify(nombre), defaults={"nombre": nombre, "pais": pais}
            )

        productos = []
        for indice, (
            marca_nombre,
            nombre,
            categoria_slug,
            precio,
            oferta,
            stock,
            descripcion,
            potencia,
            impedancia,
            conectividad,
            destacado,
        ) in enumerate(PRODUCTOS, start=1):
            marca = Marca.objects.get(slug=slugify(marca_nombre))
            producto, _ = Producto.objects.update_or_create(
                slug=slugify(f"{marca_nombre} {nombre}"),
                defaults={
                    "nombre": nombre,
                    "sku": f"SON-{indice:03d}",
                    "marca": marca,
                    "categoria": categorias[categoria_slug],
                    "precio": Decimal(precio),
                    "precio_oferta": Decimal(oferta) if oferta else None,
                    "stock": stock,
                    "descripcion": descripcion,
                    "potencia_w": potencia,
                    "impedancia_ohm": impedancia,
                    "conectividad": conectividad,
                    "destacado": destacado,
                    "activo": True,
                },
            )
            rutas = rutas_imagenes_producto(producto)
            producto.imagen = rutas[0]
            producto.save(update_fields=["imagen"])
            for orden, ruta in enumerate(rutas, start=1):
                ProductoImagen.objects.update_or_create(
                    producto=producto,
                    orden=orden,
                    defaults={
                        "imagen": ruta,
                        "alt": f"{producto.nombre} · vista {orden}",
                    },
                )
            productos.append(producto)

        usuarios = self._crear_usuarios()
        self._crear_pedidos(usuarios, productos)
        self._crear_mensajes()

        self.stdout.write(
            self.style.SUCCESS(
                "Listo: "
                f"{Categoria.objects.count()} categorías, "
                f"{Marca.objects.count()} marcas, "
                f"{Producto.objects.count()} productos, "
                f"{User.objects.count()} usuarios y "
                f"{Pedido.objects.count()} pedidos."
            )
        )
        self.stdout.write("")
        self.stdout.write(self.style.WARNING("Credenciales de demostración:"))
        self.stdout.write("  admin    / Admin123!     (administrador)")
        self.stdout.write("  vendedor / Vendedor123!  (vendedor)")
        self.stdout.write("  cliente  / Cliente123!   (cliente)")

    # ------------------------------------------------------------------

    def _crear_usuarios(self):
        usuarios = {}
        for datos in USUARIOS_DEMO:
            usuario, creado = User.objects.get_or_create(
                username=datos["username"],
                defaults={
                    "email": datos["email"],
                    "first_name": datos["first_name"],
                    "last_name": datos["last_name"],
                    "is_staff": datos["is_staff"],
                    "is_superuser": datos["is_superuser"],
                },
            )
            if creado:
                usuario.set_password(datos["password"])
            usuario.email = datos["email"]
            usuario.first_name = datos["first_name"]
            usuario.last_name = datos["last_name"]
            usuario.is_staff = datos["is_staff"]
            usuario.is_superuser = datos["is_superuser"]
            usuario.is_active = True
            usuario.save()

            perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
            perfil.rol = datos["rol"]
            perfil.telefono = datos.get("telefono", "")
            perfil.direccion = datos.get("direccion", "")
            perfil.ciudad = datos.get("ciudad", "")
            perfil.departamento = datos.get("departamento", "")
            perfil.save()
            usuarios[datos["username"]] = usuario
        return usuarios

    def _crear_pedidos(self, usuarios, productos):
        rng = random.Random(2026)
        clientes = [usuarios["cliente"], usuarios["maria"], usuarios["lucia"]]
        estados = (
            [Pedido.ENTREGADO] * 13
            + [Pedido.ENVIADO] * 3
            + [Pedido.PREPARANDO] * 2
            + [Pedido.PAGADO] * 2
            + [Pedido.CANCELADO] * 2
            + [Pedido.PENDIENTE] * 2
        )
        ahora = timezone.now()

        for indice, estado in enumerate(estados, start=1):
            cliente = clientes[indice % len(clientes)]
            fecha = ahora - timedelta(days=10 + indice * 10)
            seleccion = rng.sample(productos, k=1 + (indice % 3))
            lineas = []
            subtotal = Decimal("0")
            for producto in seleccion:
                cantidad = 1 + (indice % 2)
                precio = producto.precio_actual
                subtotal += precio * cantidad
                lineas.append((producto, precio, cantidad))
            envio = (
                Decimal("0")
                if subtotal >= 500000
                else Decimal(25000)
            )
            metodo = ["tarjeta", "pse", "contraentrega"][indice % 3]
            numero = f"PED-DEMO-{indice:03d}"

            pedido, _ = Pedido.objects.update_or_create(
                numero=numero,
                defaults={
                    "cliente": cliente,
                    "estado": estado,
                    "nombre_envio": cliente.get_full_name() or cliente.username,
                    "email_envio": cliente.email,
                    "telefono": getattr(cliente.perfil, "telefono", "") or "300 000 0000",
                    "direccion": getattr(cliente.perfil, "direccion", "") or "Calle 1 # 2-3",
                    "ciudad": getattr(cliente.perfil, "ciudad", "") or "Bogotá",
                    "departamento": getattr(cliente.perfil, "departamento", "") or "Cundinamarca",
                    "metodo_pago": metodo,
                    "tarjeta_ultimos4": "4242" if metodo == "tarjeta" else "",
                    "subtotal": subtotal,
                    "envio": envio,
                    "total": subtotal + envio,
                },
            )
            pedido.detalles.all().delete()
            pedido.historial.all().delete()
            for producto, precio, cantidad in lineas:
                DetallePedido.objects.create(
                    pedido=pedido,
                    producto=producto,
                    nombre_producto=f"{producto.marca.nombre} {producto.nombre}",
                    precio_unitario=precio,
                    cantidad=cantidad,
                )

            pasos = [Pedido.PAGADO]
            if estado in (Pedido.PREPARANDO, Pedido.ENVIADO, Pedido.ENTREGADO):
                pasos.append(Pedido.PREPARANDO)
            if estado in (Pedido.ENVIADO, Pedido.ENTREGADO):
                pasos.append(Pedido.ENVIADO)
            if estado == Pedido.ENTREGADO:
                pasos.append(Pedido.ENTREGADO)
            if estado == Pedido.PENDIENTE:
                pasos = [Pedido.PENDIENTE]
            if estado == Pedido.CANCELADO:
                pasos = [Pedido.PAGADO, Pedido.CANCELADO]

            for posicion, paso in enumerate(pasos):
                historial = HistorialEstadoPedido.objects.create(
                    pedido=pedido,
                    estado=paso,
                    nota="Pedido de demostración generado por el seed.",
                    creado_por=cliente,
                )
                HistorialEstadoPedido.objects.filter(pk=historial.pk).update(
                    creado_en=fecha + timedelta(days=posicion)
                )

            Pedido.objects.filter(pk=pedido.pk).update(
                creado_en=fecha, actualizado_en=fecha + timedelta(days=len(pasos))
            )
            pedido.refresh_from_db()
            try:
                generar_factura(pedido)
            except Exception:
                self.stderr.write(
                    self.style.WARNING(
                        f"No se pudo generar la factura del pedido {pedido.numero}."
                    )
                )

    def _crear_mensajes(self):
        mensajes = [
            {
                "nombre": "Andrés Ramírez",
                "email": "andres@ejemplo.com",
                "telefono": "301 555 1234",
                "asunto": "producto",
                "mensaje": "¿El Focusrite Scarlett 2i2 funciona con Mac sin drivers adicionales?",
            },
            {
                "nombre": "Paula Torres",
                "email": "paula@ejemplo.com",
                "telefono": "",
                "asunto": "pedido",
                "mensaje": "Quisiera saber cuánto tarda el envío de un pedido a Bucaramanga.",
            },
            {
                "nombre": "Estudio Norte",
                "email": "compras@estudionorte.com",
                "telefono": "320 444 8899",
                "asunto": "mayorista",
                "mensaje": "Necesitamos cotización por 6 monitores KRK Rokit 5 G4.",
            },
        ]
        for datos in mensajes:
            MensajeContacto.objects.get_or_create(
                email=datos["email"],
                asunto=datos["asunto"],
                defaults=datos,
            )
