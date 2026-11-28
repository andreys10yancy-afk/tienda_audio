"""Modelos de páginas informativas y contacto."""

from django.db import models


class MensajeContacto(models.Model):
    ASUNTOS = [
        ("producto", "Consulta sobre un producto"),
        ("pedido", "Estado de mi pedido"),
        ("garantia", "Garantía o devolución"),
        ("mayorista", "Compra mayorista"),
        ("otro", "Otro asunto"),
    ]

    nombre = models.CharField(max_length=120)
    email = models.EmailField()
    telefono = models.CharField(max_length=20, blank=True)
    asunto = models.CharField(max_length=20, choices=ASUNTOS, default="producto")
    mensaje = models.TextField()
    atendido = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "mensaje de contacto"
        verbose_name_plural = "mensajes de contacto"

    def __str__(self):
        return f"{self.nombre} · {self.get_asunto_display()}"
