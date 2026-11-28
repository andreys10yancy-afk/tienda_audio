"""Modelos de carrito, pedidos, facturas e historial de estados."""

import uuid

from django.conf import settings
from django.db import models

from catalogo.models import Producto


class Pedido(models.Model):
    PENDIENTE = "pendiente"
    PAGADO = "pagado"
    PREPARANDO = "preparando"
    ENVIADO = "enviado"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"

    ESTADOS = [
        (PENDIENTE, "Pendiente de pago"),
        (PAGADO, "Pagado"),
        (PREPARANDO, "En preparación"),
        (ENVIADO, "Enviado"),
        (ENTREGADO, "Entregado"),
        (CANCELADO, "Cancelado"),
    ]
    ESTADOS_VENTA = [PAGADO, PREPARANDO, ENVIADO, ENTREGADO]

    METODOS_PAGO = [
        ("tarjeta", "Tarjeta de crédito/débito"),
        ("pse", "PSE"),
        ("contraentrega", "Pago contra entrega"),
    ]

    numero = models.CharField(max_length=24, unique=True, editable=False, blank=True)
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pedidos"
    )
    estado = models.CharField(
        max_length=20, choices=ESTADOS, default=PENDIENTE, db_index=True
    )

    # Datos de envío (se guardan como copia histórica).
    nombre_envio = models.CharField(max_length=160)
    email_envio = models.EmailField()
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=220)
    ciudad = models.CharField(max_length=80)
    departamento = models.CharField(max_length=80)
    codigo_postal = models.CharField(max_length=12, blank=True)
    notas = models.TextField(blank=True)

    metodo_pago = models.CharField(max_length=20, choices=METODOS_PAGO)
    tarjeta_ultimos4 = models.CharField(max_length=4, blank=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    envio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    factura = models.FileField(upload_to="facturas/", blank=True)

    creado_en = models.DateTimeField(auto_now_add=True, db_index=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"

    def save(self, *args, **kwargs):
        if not self.numero:
            # Se usa un valor temporal único y luego el consecutivo legible.
            self.numero = f"TMP-{uuid.uuid4().hex[:12]}"
            super().save(*args, **kwargs)
            self.numero = f"PED-{self.pk:06d}"
            super().save(update_fields=["numero"])
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.numero} · {self.cliente.get_username()}"

    @property
    def numero_factura(self):
        return f"FAC-{self.pk:06d}"

    @property
    def total_unidades(self):
        return sum(detalle.cantidad for detalle in self.detalles.all())

    @property
    def puede_cancelar(self):
        return self.estado in (self.PENDIENTE, self.PAGADO)

    @property
    def esta_pagado(self):
        return self.estado in (self.PAGADO, self.PREPARANDO, self.ENVIADO, self.ENTREGADO)


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="detalles"
    )
    producto = models.ForeignKey(
        Producto, on_delete=models.PROTECT, related_name="detalles_pedido"
    )
    nombre_producto = models.CharField(max_length=220)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    cantidad = models.PositiveIntegerField()

    class Meta:
        verbose_name = "detalle de pedido"
        verbose_name_plural = "detalles de pedido"

    def __str__(self):
        return f"{self.cantidad} × {self.nombre_producto}"

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad


class HistorialEstadoPedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="historial"
    )
    estado = models.CharField(max_length=20, choices=Pedido.ESTADOS)
    nota = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cambios_estado",
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado_en"]
        verbose_name = "historial de estado"
        verbose_name_plural = "historial de estados"

    def __str__(self):
        return f"{self.pedido.numero} → {self.get_estado_display()}"
