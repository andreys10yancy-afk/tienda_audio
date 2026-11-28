"""Utilidades compartidas del catálogo."""

from decimal import Decimal, InvalidOperation


def formato_cop(valor, con_simbolo=True):
    """Devuelve un precio en formato colombiano: $ 450.000."""
    try:
        numero = Decimal(valor)
    except (InvalidOperation, TypeError, ValueError):
        numero = Decimal("0")
    texto = f"{numero:,.0f}".replace(",", ".")
    return f"$ {texto}" if con_simbolo else texto
