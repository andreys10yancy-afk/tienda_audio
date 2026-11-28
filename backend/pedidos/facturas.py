"""Generación de facturas PDF con ReportLab."""

from io import BytesIO

from django.core.files.base import ContentFile
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from catalogo.utils import formato_cop

VERDE = colors.HexColor("#0f9d7a")
AZUL = colors.HexColor("#1f3a5f")
GRIS = colors.HexColor("#5b6478")
LINEA = colors.HexColor("#dde3ef")
FONDO = colors.HexColor("#f4f7fb")


def _estilos():
    estilos = getSampleStyleSheet()
    estilos.add(
        ParagraphStyle(
            name="MarcaSONORA",
            parent=estilos["Title"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=28,
            textColor=VERDE,
            alignment=0,
            spaceAfter=2,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="SubtituloSONORA",
            parent=estilos["Normal"],
            fontSize=9,
            leading=12,
            textColor=GRIS,
            alignment=0,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="TituloFactura",
            parent=estilos["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=16,
            textColor=AZUL,
            alignment=2,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="DatoFactura",
            parent=estilos["Normal"],
            fontSize=9,
            leading=13,
            textColor=GRIS,
            alignment=2,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="Etiqueta",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=GRIS,
            spaceAfter=2,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="Valor",
            parent=estilos["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#111827"),
        )
    )
    estilos.add(
        ParagraphStyle(
            name="Celda",
            parent=estilos["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#111827"),
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CeldaMini",
            parent=estilos["Normal"],
            fontSize=7.5,
            leading=10,
            textColor=GRIS,
        )
    )
    return estilos


def _pie(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINEA)
    canvas.setLineWidth(0.6)
    canvas.line(18 * mm, 16 * mm, letter[0] - 18 * mm, 16 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(
        18 * mm,
        11 * mm,
        "SONORA · Equipos de audio · ventas@sonora.com.co · WhatsApp 300 123 4567",
    )
    canvas.drawRightString(
        letter[0] - 18 * mm,
        11 * mm,
        f"Página {doc.page} · Documento generado electrónicamente",
    )
    canvas.restoreState()


def generar_factura(pedido, guardar=True):
    """Construye el PDF de la factura y, opcionalmente, lo guarda en el pedido."""
    estilos = _estilos()
    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=f"Factura {pedido.numero_factura} · SONORA",
        author="SONORA",
        subject="Factura de venta",
    )

    historia = []

    encabezado = Table(
        [
            [
                [
                    Paragraph("SONORA.", estilos["MarcaSONORA"]),
                    Paragraph(
                        "Equipos de audio para estudio, escenario y creación.",
                        estilos["SubtituloSONORA"],
                    ),
                    Paragraph(
                        "NIT 901.234.567-8 · Bogotá, Colombia<br/>"
                        "ventas@sonora.com.co · WhatsApp 300 123 4567",
                        estilos["SubtituloSONORA"],
                    ),
                ],
                [
                    Paragraph("FACTURA DE VENTA", estilos["TituloFactura"]),
                    Paragraph(
                        f"<b>{pedido.numero_factura}</b><br/>"
                        f"Pedido: {pedido.numero}<br/>"
                        f"Fecha: {pedido.creado_en:%d/%m/%Y %H:%M}<br/>"
                        f"Estado: {pedido.get_estado_display()}",
                        estilos["DatoFactura"],
                    ),
                ],
            ]
        ],
        colWidths=[100 * mm, 74 * mm],
    )
    encabezado.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LINEBELOW", (0, 0), (-1, -1), 1, LINEA),
            ]
        )
    )
    historia.append(encabezado)
    historia.append(Spacer(1, 8 * mm))

    datos_cliente = [
        [
            Paragraph("FACTURADO A", estilos["Etiqueta"]),
            Paragraph("DATOS DE ENVÍO", estilos["Etiqueta"]),
        ],
        [
            Paragraph(
                f"<b>{pedido.nombre_envio}</b><br/>"
                f"{pedido.email_envio}<br/>"
                f"Tel. {pedido.telefono}<br/>"
                f"Cliente: {pedido.cliente.get_username()}",
                estilos["Valor"],
            ),
            Paragraph(
                f"{pedido.direccion}<br/>"
                f"{pedido.ciudad}, {pedido.departamento}"
                + (f" · CP {pedido.codigo_postal}" if pedido.codigo_postal else "")
                + f"<br/>Método de pago: {pedido.get_metodo_pago_display()}"
                + (
                    f"<br/>Tarjeta terminada en {pedido.tarjeta_ultimos4}"
                    if pedido.tarjeta_ultimos4
                    else ""
                ),
                estilos["Valor"],
            ),
        ],
    ]
    tabla_cliente = Table(datos_cliente, colWidths=[87 * mm, 87 * mm])
    tabla_cliente.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, 0), FONDO),
                ("BOX", (0, 0), (-1, -1), 0.6, LINEA),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, LINEA),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    historia.append(tabla_cliente)
    historia.append(Spacer(1, 7 * mm))

    filas = [
        [
            Paragraph("PRODUCTO", estilos["Etiqueta"]),
            Paragraph("CANT.", estilos["Etiqueta"]),
            Paragraph("PRECIO UNIT.", estilos["Etiqueta"]),
            Paragraph("SUBTOTAL", estilos["Etiqueta"]),
        ]
    ]
    for detalle in pedido.detalles.all():
        filas.append(
            [
                [
                    Paragraph(detalle.nombre_producto, estilos["Celda"]),
                    Paragraph(
                        f"{detalle.producto.marca.nombre} · {detalle.producto.categoria.nombre}",
                        estilos["CeldaMini"],
                    ),
                ],
                Paragraph(str(detalle.cantidad), estilos["Celda"]),
                Paragraph(formato_cop(detalle.precio_unitario), estilos["Celda"]),
                Paragraph(formato_cop(detalle.subtotal), estilos["Celda"]),
            ]
        )

    tabla_items = Table(filas, colWidths=[92 * mm, 18 * mm, 32 * mm, 32 * mm], repeatRows=1)
    tabla_items.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), AZUL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.6, LINEA),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINEA),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO]),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ]
        )
    )
    historia.append(tabla_items)
    historia.append(Spacer(1, 6 * mm))

    totales = Table(
        [
            ["Subtotal", formato_cop(pedido.subtotal)],
            [
                "Envío",
                "Gratis" if pedido.envio == 0 else formato_cop(pedido.envio),
            ],
            ["TOTAL", formato_cop(pedido.total)],
        ],
        colWidths=[38 * mm, 38 * mm],
        hAlign="RIGHT",
    )
    totales.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (-1, -1), GRIS),
                ("LINEABOVE", (0, 0), (-1, 0), 0.6, LINEA),
                ("LINEBELOW", (0, 0), (-1, 0), 0.4, LINEA),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                ("FONTSIZE", (0, 2), (-1, 2), 12),
                ("TEXTCOLOR", (0, 2), (-1, 2), VERDE),
                ("LINEABOVE", (0, 2), (-1, 2), 0.8, VERDE),
            ]
        )
    )
    historia.append(totales)
    historia.append(Spacer(1, 7 * mm))

    historia.append(
        Paragraph(
            "Precios expresados en pesos colombianos (COP) e IVA incluido. "
            "Esta factura corresponde a una compra con pago simulado en el marco de un "
            "proyecto académico: no representa un cobro real. "
            "Garantía sujeta a las políticas publicadas en la tienda.",
            estilos["CeldaMini"],
        )
    )
    historia.append(Spacer(1, 3 * mm))
    historia.append(
        Paragraph(
            "Gracias por elegir SONORA. Para consultas sobre tu pedido escribe a "
            "ventas@sonora.com.co o comunícate por WhatsApp.",
            estilos["CeldaMini"],
        )
    )

    documento.build(historia, onFirstPage=_pie, onLaterPages=_pie)
    pdf = buffer.getvalue()
    buffer.close()

    if guardar:
        if pedido.factura:
            pedido.factura.delete(save=False)
        pedido.factura.save(
            f"{pedido.numero_factura}.pdf", ContentFile(pdf), save=True
        )

    return pdf
