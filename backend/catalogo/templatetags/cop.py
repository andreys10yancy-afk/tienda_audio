"""Filtros de plantilla para precios y pequeños helpers."""

from django import template

from catalogo.utils import formato_cop

register = template.Library()


@register.filter(name="cop")
def cop(valor):
    return formato_cop(valor)


@register.filter(name="cop_sin_simbolo")
def cop_sin_simbolo(valor):
    return formato_cop(valor, con_simbolo=False)


@register.filter(name="porcentaje")
def porcentaje(valor, total):
    try:
        return round((float(valor) / float(total)) * 100)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0
