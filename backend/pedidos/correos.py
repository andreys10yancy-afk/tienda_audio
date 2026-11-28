"""Correos transaccionales de la tienda (consola en desarrollo)."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

logger = logging.getLogger(__name__)


def _enlaces(pedido):
    return {
        "enlace_pedido": f"{settings.SITE_URL}{reverse('pedidos:detalle', args=[pedido.numero])}",
        "enlace_factura": f"{settings.SITE_URL}{reverse('pedidos:factura', args=[pedido.numero])}",
    }


def enviar_confirmacion(pedido):
    contexto = {"pedido": pedido, **_enlaces(pedido)}
    asunto = f"SONORA · Confirmación del pedido {pedido.numero}"
    cuerpo = render_to_string("pedidos/email_confirmacion.txt", contexto)
    try:
        send_mail(
            asunto,
            cuerpo,
            settings.DEFAULT_FROM_EMAIL,
            [pedido.email_envio],
            fail_silently=True,
        )
        send_mail(
            f"[Nueva venta] {asunto}",
            cuerpo,
            settings.DEFAULT_FROM_EMAIL,
            [settings.EMAIL_TIENDA],
            fail_silently=True,
        )
    except Exception:
        logger.exception("No se pudo enviar el correo de confirmación %s", pedido.numero)


def enviar_cambio_estado(pedido, estado_anterior):
    contexto = {
        "pedido": pedido,
        "estado_anterior": dict(pedido.ESTADOS).get(estado_anterior, estado_anterior),
        **_enlaces(pedido),
    }
    asunto = f"SONORA · Tu pedido {pedido.numero} está {pedido.get_estado_display().lower()}"
    cuerpo = render_to_string("pedidos/email_estado.txt", contexto)
    try:
        send_mail(
            asunto,
            cuerpo,
            settings.DEFAULT_FROM_EMAIL,
            [pedido.email_envio],
            fail_silently=True,
        )
    except Exception:
        logger.exception("No se pudo enviar el correo de estado %s", pedido.numero)


def enviar_mensaje_contacto(mensaje):
    asunto = f"SONORA · Contacto: {mensaje.asunto}"
    cuerpo = (
        f"Nombre: {mensaje.nombre}\n"
        f"Correo: {mensaje.email}\n"
        f"Teléfono: {mensaje.telefono or 'No indicado'}\n\n"
        f"{mensaje.mensaje}\n"
    )
    try:
        send_mail(
            asunto,
            cuerpo,
            settings.DEFAULT_FROM_EMAIL,
            [settings.EMAIL_TIENDA],
            fail_silently=True,
        )
    except Exception:
        logger.exception("No se pudo enviar el mensaje de contacto")
