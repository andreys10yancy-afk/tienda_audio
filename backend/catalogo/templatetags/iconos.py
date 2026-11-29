"""Iconos SVG locales para las plantillas.

El sprite está en ``templates/partials/iconos.html`` y se incluye una sola vez
en ``base.html``. Estos tags solo generan la referencia ``<use>``.
"""

from django import template
from django.utils.html import format_html

register = template.Library()

ICONOS_CATEGORIA = {
    "audifonos-y-diademas": "auriculares",
    "parlantes-y-monitores": "parlante",
    "amplificadores": "amplificador",
    "microfonos": "microfono",
    "interfaces-de-audio": "interfaz",
    "cables-y-accesorios": "cable",
}

CLAVES_CATEGORIA = set(ICONOS_CATEGORIA.values())


@register.simple_tag
def icono(nombre, clase=""):
    """Devuelve un icono del sprite local."""
    return format_html(
        '<svg class="icono {}" aria-hidden="true" focusable="false">'
        '<use href="#i-{}"></use></svg>',
        clase,
        nombre,
    )


@register.simple_tag
def icono_categoria(categoria, clase=""):
    """Elige el icono de una categoría por su slug o por su clave guardada."""
    if isinstance(categoria, str):
        slug = categoria
        clave = ""
    else:
        slug = getattr(categoria, "slug", "")
        clave = getattr(categoria, "icono", "")

    if slug in ICONOS_CATEGORIA:
        nombre = ICONOS_CATEGORIA[slug]
    elif clave in CLAVES_CATEGORIA:
        nombre = clave
    else:
        nombre = "auriculares"

    return icono(nombre, clase)
