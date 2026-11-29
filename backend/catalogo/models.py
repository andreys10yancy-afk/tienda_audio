"""Modelos del catálogo: marcas, categorías, productos e imágenes."""

from django.conf import settings
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils.text import slugify


class Marca(models.Model):
    """Fabricante de equipos de audio (Sennheiser, JBL, Shure, ...)."""

    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    pais = models.CharField(max_length=60, blank=True)
    sitio_web = models.URLField(blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "marca"
        verbose_name_plural = "marcas"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    """Grupo de productos: audífonos, micrófonos, interfaces, etc."""

    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(
        max_length=32,
        blank=True,
        help_text="Clave del icono: auriculares, parlante, amplificador, microfono, interfaz o cable.",
    )
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('catalogo:lista')}?categoria={self.slug}"

    @property
    def imagen_url(self):
        return static(f"img/categorias/{self.slug}.svg")

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    """Un equipo de audio a la venta."""

    nombre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sku = models.CharField(max_length=40, blank=True)
    marca = models.ForeignKey(
        Marca, on_delete=models.CASCADE, related_name="productos"
    )
    categoria = models.ForeignKey(
        Categoria, on_delete=models.CASCADE, related_name="productos"
    )
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    precio_oferta = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Déjalo vacío si el producto no está en oferta.",
    )
    stock = models.PositiveIntegerField(default=0)
    descripcion = models.TextField(blank=True)
    imagen = models.CharField(
        max_length=255,
        blank=True,
        help_text="Ruta de la imagen dentro de static/, por ejemplo img/productos/x.svg",
    )
    potencia_w = models.CharField(max_length=40, blank=True)
    impedancia_ohm = models.CharField(max_length=40, blank=True)
    conectividad = models.CharField(max_length=80, blank=True)
    garantia_meses = models.PositiveIntegerField(default=12)
    destacado = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "producto"
        verbose_name_plural = "productos"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.marca.nombre} {self.nombre}")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.marca} {self.nombre}"

    def get_absolute_url(self):
        return reverse("catalogo:detalle", kwargs={"slug": self.slug})

    # ------------------------------------------------------------------
    # Propiedades de presentación y negocio
    # ------------------------------------------------------------------

    @property
    def disponible(self):
        return self.activo and self.stock > 0

    @property
    def tiene_oferta(self):
        return (
            self.precio_oferta is not None
            and self.precio_oferta > 0
            and self.precio_oferta < self.precio
        )

    @property
    def precio_actual(self):
        return self.precio_oferta if self.tiene_oferta else self.precio

    @property
    def ahorro(self):
        return (self.precio - self.precio_actual) if self.tiene_oferta else 0

    @property
    def descuento_porcentaje(self):
        if not self.tiene_oferta or not self.precio:
            return 0
        return round((self.ahorro / self.precio) * 100)

    @property
    def stock_estado(self):
        if self.stock == 0:
            return "agotado"
        if self.stock <= settings.UMBRAL_STOCK_BAJO:
            return "bajo"
        return "ok"

    @property
    def imagen_url(self):
        """URL utilizable en plantillas, aunque la ruta sea externa."""
        if not self.imagen:
            primera = self.imagenes.first()
            if primera:
                return primera.url
            return static("img/productos/placeholder.svg")
        if self.imagen.startswith(("http://", "https://", "/")):
            return self.imagen
        return static(self.imagen)

    @property
    def imagen_principal(self):
        primera = self.imagenes.first()
        if primera:
            return primera
        return None


class ProductoImagen(models.Model):
    """Foto adicional de un producto (galería de la ficha)."""

    producto = models.ForeignKey(
        Producto, on_delete=models.CASCADE, related_name="imagenes"
    )
    imagen = models.CharField(max_length=255)
    alt = models.CharField(max_length=160, blank=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "imagen de producto"
        verbose_name_plural = "imágenes de producto"

    @property
    def url(self):
        if self.imagen.startswith(("http://", "https://", "/")):
            return self.imagen
        return static(self.imagen)

    def __str__(self):
        return self.alt or f"Imagen de {self.producto.nombre}"
