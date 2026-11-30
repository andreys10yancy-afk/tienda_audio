# SONORA · Tienda de equipos de audio

Proyecto final de Desarrollo Web: una tienda de equipos de audio construida con **Django + PostgreSQL + Foundation 6**. Incluye catálogo, carrito, checkout con pago simulado, pedidos, facturas PDF, correos transaccionales, roles de usuario, panel de gestión, estadísticas y una API REST de consulta.

> **Pago 100 % simulado.** Este es un proyecto académico: no se cobra dinero real ni se almacenan datos completos de tarjetas.

---

## Contenido

- [Características](#características)
- [Tecnologías](#tecnologías)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
  - [Linux / macOS](#linux--macos)
  - [Windows](#windows)
  - [Base de datos PostgreSQL](#base-de-datos-postgresql)
  - [Variables de entorno](#variables-de-entorno)
  - [Migraciones y datos de demostración](#migraciones-y-datos-de-demostración)
  - [Ejecutar el servidor](#ejecutar-el-servidor)
- [Usuarios de demostración](#usuarios-de-demostración)
- [Rutas principales](#rutas-principales)
- [API REST](#api-rest)
- [Facturas y correos](#facturas-y-correos)
- [Pruebas](#pruebas)
- [Despliegue en Render](#despliegue-en-render)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Solución de problemas](#solución-de-problemas)

---

## Características

### Tienda

- Inicio con banner, categorías, productos destacados, ofertas y marcas.
- Catálogo con búsqueda y filtros por categoría, marca, rango de precio, disponibilidad y oferta.
- Ordenamiento por nombre, precio (ascendente/descendente) y novedades.
- Paginación y estado vacío cuando no hay resultados.
- Ficha de producto con galería de imágenes, especificaciones, disponibilidad, garantía y productos relacionados.
- Carrito basado en sesión: agregar, actualizar cantidades, eliminar y vaciar.
- Control de stock en el carrito y en el checkout.
- Checkout con datos de envío, validación de formularios y pago simulado (tarjeta, PSE o contraentrega).
- Validación de tarjeta con algoritmo de Luhn, vencimiento y CVV.
- Confirmación de pedido, historial de estados y descarga de factura PDF.
- Cancelación de pedidos pendientes o pagados, con restauración de stock.
- Precios en pesos colombianos con formato `$ 450.000`.
- Diseño responsive, modo oscuro persistente, botón flotante de WhatsApp, FAQ, garantía, devoluciones y página 404 personalizada.

### Roles

| Rol | Permisos |
| --- | --- |
| **Cliente** | Compra, consulta sus propios pedidos y descarga sus facturas. |
| **Vendedor** | Gestiona productos, stock y el estado de todos los pedidos. |
| **Administrador** | Acceso completo: productos, pedidos, usuarios, roles y estadísticas. |

### Panel de gestión

- Resumen con pedidos pendientes, pedidos del día, stock bajo y ventas del mes.
- CRUD de productos con galería de imágenes y validación de precios/ofertas.
- Filtros de inventario por categoría, stock bajo, agotados y estado activo/inactivo.
- Gestión de pedidos y cambios de estado con historial y correo al cliente.
- Administración de usuarios: cambio de rol y activación/desactivación de cuentas.
- Estadísticas: ventas de los últimos 12 meses, productos más vendidos, ventas por categoría, pedidos por estado y alertas de stock. Los gráficos se dibujan con CSS, sin dependencias externas.

### API REST

Consulta pública del catálogo y escritura restringida a vendedores/administradores. Ver [API REST](#api-rest).

---

## Tecnologías

- **Python** 3.14
- **Django** 6.1
- **PostgreSQL** 18 (compatible con versiones recientes)
- **Django REST Framework** + `django-filter`
- **Foundation for Sites 6.9** (CSS/JS local, sin Bootstrap)
- **jQuery 3.7** (requerido por Foundation)
- **ReportLab** para facturas PDF
- **python-dotenv** para variables de entorno
- HTML5, CSS3 y JavaScript sin frameworks de frontend

Todos los recursos de Foundation y jQuery están incluidos en `backend/static/vendor/`, por lo que la tienda funciona sin conexión a internet.

---

## Estructura del proyecto

```text
tienda_audio/
├── backend/
│   ├── catalogo/          # Productos, categorías, marcas, API y vistas web
│   ├── config/            # Settings, URLs y context processor
│   ├── cuentas/           # Registro, login, perfiles y roles
│   ├── paginas/           # Inicio, contacto, FAQ, legales y 404
│   ├── panel/             # Panel de vendedor/administrador y estadísticas
│   ├── pedidos/           # Carrito, checkout, pedidos, facturas y correos
│   ├── static/            # CSS, JS, Foundation, jQuery e imágenes del catálogo
│   ├── templates/         # Plantillas Django
│   ├── media/             # Facturas PDF generadas (no se versiona)
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/              # Maqueta estática de la entrega anterior (legado)
├── README.md
└── .gitignore
```

> `frontend/` corresponde a la primera versión estática del proyecto. La aplicación final es la de `backend/`, que renderiza el sitio con plantillas Django.

---

## Requisitos

- Python 3.12 o superior (probado con 3.14).
- PostgreSQL 14 o superior (probado con 18).
- `pip` y `venv`.
- Git (opcional, para clonar el repositorio).

---

## Instalación

### Linux / macOS

```bash
# 1. Clonar el repositorio
git clone https://github.com/andreys10yancy-afk/tienda_audio.git
cd tienda_audio/backend

# 2. Crear y activar el entorno virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Crear el archivo de configuración
cp .env.example .env
# Edita .env con tus credenciales de PostgreSQL

# 5. Crear la base de datos (ver sección siguiente)

# 6. Aplicar migraciones y cargar datos de demostración
python manage.py migrate
python manage.py seed

# 7. Ejecutar el servidor
python manage.py runserver
```

Abre <http://127.0.0.1:8000>.

### Windows

```powershell
git clone https://github.com/andreys10yancy-afk/tienda_audio.git
cd tienda_audio\backend

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
# Edita .env con tus credenciales

python manage.py migrate
python manage.py seed
python manage.py runserver
```

### Base de datos PostgreSQL

Crea el usuario y la base de datos. Puedes hacerlo desde `psql` como superusuario:

```sql
CREATE USER tienda_user WITH PASSWORD 'tienda_pass_2026';
CREATE DATABASE tienda_audio_final OWNER tienda_user;
GRANT ALL PRIVILEGES ON DATABASE tienda_audio_final TO tienda_user;
```

Si usas otro usuario, contraseña, host o puerto, actualiza `backend/.env`.

### Variables de entorno

Copia `backend/.env.example` a `backend/.env` y ajusta los valores:

```env
DJANGO_SECRET_KEY=cambia-esta-clave-en-produccion
DJANGO_DEBUG=True

DB_NAME=tienda_audio_final
DB_USER=tienda_user
DB_PASSWORD=tienda_pass_2026
DB_HOST=127.0.0.1
DB_PORT=5432

WHATSAPP_NUMERO=573001234567
WHATSAPP_MENSAJE="Hola SONORA, quiero asesoría sobre un equipo de audio."
UMBRAL_STOCK_BAJO=5
SITE_URL=http://127.0.0.1:8000

EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_TIENDA=ventas@sonora.com.co
DEFAULT_FROM_EMAIL="SONORA <no-responder@sonora.com.co>"
```

`backend/.env` está excluido de Git. En producción cambia `DJANGO_DEBUG=False`, usa una `SECRET_KEY` segura y configura un backend SMTP real.

### Migraciones y datos de demostración

```bash
python manage.py migrate
python manage.py seed
```

El comando `seed` es idempotente: se puede ejecutar varias veces sin duplicar registros. Carga:

- 6 categorías y 12 marcas.
- 30 productos con tres imágenes WebP cada uno.
- 5 usuarios de demostración.
- 24 pedidos repartidos en varios meses y estados.
- Facturas PDF de los pedidos de demostración.
- Mensajes de contacto de ejemplo.

### Imágenes del catálogo

Las fotos están en `backend/static/img/productos/` con el patrón:

```text
{slug}-1.webp   ← imagen principal
{slug}-2.webp   ← segunda vista
{slug}-3.webp   ← tercera vista
```

Todas se normalizan a **1000 × 1000 px en WebP**, sobre fondo blanco y sin recortes, para que las tarjetas y la galería mantengan la misma proporción. El comando acepta JPG, PNG, WebP y AVIF de entrada:

```bash
python manage.py normalizar_imagenes --dry-run   # previsualizar
python manage.py normalizar_imagenes             # convertir y actualizar la BD
```

El comando:

- Guarda una copia de los originales en `backend/media/originales_productos/`.
- Convierte cada variante a WebP cuadrado.
- Actualiza `Producto.imagen` y las tres filas de `ProductoImagen`.
- Elimina los archivos de entrada con otras extensiones una vez convertidos.

Opciones: `--tamano 1200`, `--calidad 88`, `--sin-copia`.

`python manage.py seed` ya **no sobrescribe** las fotos existentes: si encuentra las tres variantes, respeta los archivos y solo actualiza las rutas. Si falta alguna, genera un SVG de respaldo únicamente para esa variante.

> Las imágenes de categorías, el hero y el favicon siguen siendo SVG en `backend/static/img/categorias/` y `backend/static/img/favicon.svg`.

### Ejecutar el servidor

```bash
python manage.py runserver
```

- Tienda: <http://127.0.0.1:8000>
- Panel: <http://127.0.0.1:8000/panel/>
- Admin de Django: <http://127.0.0.1:8000/admin/>
- API: <http://127.0.0.1:8000/api/productos/>

Para servir archivos estáticos en producción:

```bash
python manage.py collectstatic
```

---

## Usuarios de demostración

| Usuario | Contraseña | Rol |
| --- | --- | --- |
| `admin` | `Admin123!` | Administrador |
| `vendedor` | `Vendedor123!` | Vendedor |
| `cliente` | `Cliente123!` | Cliente |
| `maria` | `Maria123!` | Cliente |
| `lucia` | `Lucia123!` | Cliente |

También puedes crear una cuenta nueva desde `/cuenta/registro/`.

---

## Rutas principales

| Ruta | Descripción |
| --- | --- |
| `/` | Inicio |
| `/catalogo/` | Catálogo con filtros |
| `/catalogo/ofertas/` | Productos en oferta |
| `/catalogo/<slug>/` | Ficha de producto |
| `/carrito/` | Carrito |
| `/checkout/` | Finalizar compra (requiere login) |
| `/mis-pedidos/` | Historial del cliente |
| `/mis-pedidos/<numero>/` | Detalle del pedido |
| `/mis-pedidos/<numero>/factura/` | Factura PDF |
| `/cuenta/login/` | Iniciar sesión |
| `/cuenta/registro/` | Crear cuenta |
| `/cuenta/perfil/` | Perfil y datos de envío |
| `/cuenta/password/` | Cambiar contraseña |
| `/panel/` | Panel de gestión |
| `/panel/productos/` | Productos y stock |
| `/panel/pedidos/` | Pedidos |
| `/panel/usuarios/` | Usuarios y roles (solo admin) |
| `/panel/estadisticas/` | Estadísticas (solo admin) |
| `/nosotros/`, `/faq/`, `/garantia/`, `/devoluciones/`, `/contacto/` | Páginas informativas |

---

## API REST

La API es de solo lectura para visitantes. Los métodos `POST`, `PUT`, `PATCH` y `DELETE` requieren un usuario staff o con rol vendedor/administrador.

| Método | Endpoint | Descripción |
| --- | --- | --- |
| `GET` | `/api/productos/` | Lista paginada de productos activos |
| `GET` | `/api/productos/<id>/` | Detalle de un producto |
| `GET` | `/api/productos/destacados/` | Productos destacados |
| `GET` | `/api/categorias/` | Categorías con total de productos |
| `GET` | `/api/marcas/` | Marcas |
| `POST` | `/api/productos/` | Crear producto (staff) |
| `PATCH` | `/api/productos/<id>/` | Actualizar producto (staff) |
| `DELETE` | `/api/productos/<id>/` | Eliminar producto (staff) |

Parámetros útiles en `/api/productos/`:

```text
?search=shure
?categoria=microfonos
?marca=shure
?precio_min=100000&precio_max=900000
?oferta=true
?destacado=true
?ordering=-precio
?page=2
```

Ejemplo:

```bash
curl "http://127.0.0.1:8000/api/productos/?categoria=microfonos&ordering=precio"
```

La API usa autenticación de sesión de Django. Para probar la escritura desde el navegador puedes iniciar sesión en `/api-auth/login/` o usar el admin.

---

## Facturas y correos

- Cada pedido genera una factura PDF con ReportLab en `backend/media/facturas/`.
- La factura se puede descargar desde la confirmación, el detalle del pedido o el panel.
- Los pedidos de demostración del `seed` también incluyen su factura.
- En desarrollo, los correos usan `console.EmailBackend` y se imprimen en la terminal donde corre `runserver`.
- Se envían correos de confirmación al cliente y a la tienda, además de notificaciones cuando cambia el estado de un pedido.
- Para usar SMTP real, cambia en `.env`:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.tu-proveedor.com
EMAIL_PORT=587
EMAIL_HOST_USER=tu-usuario
EMAIL_HOST_PASSWORD=tu-clave
EMAIL_USE_TLS=True
```

---

## Pruebas

El proyecto incluye **93 pruebas automatizadas** que cubren modelos, API, carrito, checkout, stock, facturas, correos, roles, panel, estadísticas, formularios, páginas y 404.

```bash
cd backend
source venv/bin/activate
python manage.py test
```

Resultado esperado:

```text
Ran 93 tests in ...
OK
```

También puedes ejecutar una app específica:

```bash
python manage.py test catalogo
python manage.py test pedidos
python manage.py test cuentas
python manage.py test panel
python manage.py test paginas
```

---

## Despliegue en Render

El repositorio incluye `render.yaml`, un Blueprint que crea el servicio web y una base PostgreSQL.

### Pasos en el dashboard

1. Entra en <https://dashboard.render.com/blueprints> y pulsa **New Blueprint Instance**.
2. Conecta el repositorio de GitHub y selecciona la rama `main`.
3. Ponle un nombre al proyecto y pulsa **Apply**. Render creará una base `sonora-db` (plan free) y el servicio web `sonora` con `rootDir: backend`.
4. Espera a que termine el build. La URL será `https://sonora.onrender.com` o la que Render asigne.

### Qué ocurre durante el despliegue

- `backend/build.sh` instala las dependencias, ejecuta `collectstatic`, aplica las migraciones y llama a `seed_if_empty`.
- `seed_if_empty` carga los datos de demostración **solo si el catálogo está vacío**. Así el primer deploy queda poblado y los despliegues siguientes no sobrescriben pedidos ni usuarios.
- `gunicorn` sirve la aplicación y WhiteNoise sirve los archivos estáticos.
- El hostname de Render se detecta con `RENDER_EXTERNAL_HOSTNAME` para `ALLOWED_HOSTS`, CSRF y `SITE_URL`.

### Variables de entorno

El Blueprint configura automáticamente `DATABASE_URL`, `DJANGO_SECRET_KEY` y `DJANGO_DEBUG=False`. En local se siguen usando `backend/.env` (opcional) o los valores por defecto de `settings.py`.

### Usuarios disponibles tras el despliegue

Los mismos del `seed`: `admin / Admin123!`, `vendedor / Vendedor123!` y `cliente / Cliente123!`.

### Notas

- El plan free se duerme por inactividad: la primera petición puede tardar entre 30 y 50 segundos.
- Los correos se imprimen en los logs porque se usa el backend de consola. Para SMTP real, configura las variables `EMAIL_*` en el servicio.
- Las facturas se regeneran solas si no existen, aunque `media/` no sea persistente en Render.
- `SITE_URL` se detecta solo desde el hostname de Render. Si usas un dominio propio, configúralo manualmente en las variables de entorno.

---

## Decisiones de diseño

- **Plantillas Django en lugar de un frontend separado:** el proyecto final integra el HTML con el backend para simplificar el flujo de compra y la autenticación. La API REST se conserva para consulta y para demostrar el uso de DRF.
- **Foundation 6 local:** no se depende de CDN, lo que facilita la demostración sin internet. No se usa Bootstrap.
- **Iconos SVG locales:** la interfaz usa un sprite propio de iconos de línea en `templates/partials/iconos.html`, sin emojis ni librerías externas.
- **Imágenes WebP normalizadas:** cada producto tiene tres variantes cuadradas de 1000 × 1000 px. El comando `normalizar_imagenes` unifica formato, tamaño y proporción, y `seed` conserva las fotos existentes. Las categorías y el placeholder siguen usando SVG local.
- **Pago simulado:** el checkout valida los datos de tarjeta, pero no procesa pagos reales. Solo se guardan los últimos cuatro dígitos.
- **Facturas con ReportLab:** se generan en el servidor y se almacenan en `media/facturas/`.
- **Estadísticas sin Chart.js:** las barras se construyen con HTML/CSS para mantener el proyecto liviano y sin dependencias adicionales.
- **Roles con perfiles:** se usa el usuario de Django más un modelo `PerfilUsuario` con rol, datos de contacto y dirección.
- **Datos de demostración reproducibles:** `seed` crea un catálogo completo, usuarios y pedidos históricos para que el panel y las estadísticas se vean poblados desde el primer arranque.

---

## Solución de problemas

### `psycopg.OperationalError: connection refused`

Verifica que PostgreSQL esté corriendo y que `DB_HOST`/`DB_PORT` en `.env` sean correctos:

```bash
sudo systemctl status postgresql
psql -h 127.0.0.1 -U tienda_user -d tienda_audio_final
```

### `relation "..." does not exist`

Faltan las migraciones:

```bash
python manage.py migrate
```

### La tienda no tiene productos

Ejecuta el seed:

```bash
python manage.py seed
```

### No se ven los estilos

Confirma que `DEBUG=True` y que el servidor se inició con `runserver`. En producción ejecuta `collectstatic` y configura el servidor web para servir `staticfiles/`.

### Los correos no llegan

En desarrollo es normal: se imprimen en la consola. Configura SMTP real en `.env` si necesitas envíos reales.

### La factura no descarga

Verifica que `backend/media/` tenga permisos de escritura. La factura se genera automáticamente al abrirla si aún no existe.

---

## Contexto académico

Proyecto final de la asignatura de Desarrollo Web. El objetivo es demostrar un flujo completo de comercio electrónico con Django, PostgreSQL y Foundation, incluyendo autenticación, roles, carrito, checkout, facturación, correos, panel administrativo, estadísticas y API REST.

**SONORA** es una marca ficticia creada para el proyecto. Las marcas y productos mencionados se usan con fines educativos.
