"""Generador de ilustraciones SVG locales para los productos.

Cada producto recibe tres variantes para que la ficha tenga galería, sin
depender de internet ni de fotografías con derechos de autor.
"""

from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings

# Formatos aceptados para las fotos reales de los productos. El orden define
# cuál se prefiere cuando existe más de un archivo para la misma variante.
EXTENSIONES_IMAGEN = (".webp", ".jpg", ".jpeg", ".png", ".avif")

PALETAS = {
    "audifonos-y-diademas": ("#4de2c0", "#4bc0ff", "#071018", "AUDÍFONOS"),
    "parlantes-y-monitores": ("#ffb703", "#fb8500", "#140f05", "MONITORES"),
    "amplificadores": ("#b06cff", "#4bc0ff", "#0b0714", "AMPLIFICACIÓN"),
    "microfonos": ("#ff8a5b", "#ffd166", "#160b0d", "MICRÓFONOS"),
    "interfaces-de-audio": ("#4bc0ff", "#4de2c0", "#061018", "INTERFACES"),
    "cables-y-accesorios": ("#9be564", "#4de2c0", "#0a1208", "ACCESORIOS"),
}


def _icono(categoria, c1, c2):
    if categoria == "audifonos-y-diademas":
        return f"""
        <path d="M-95 -10 v-35 a95 95 0 0 1 190 0 v35" fill="none" stroke="{c1}" stroke-width="12" stroke-linecap="round"/>
        <rect x="-118" y="-18" width="44" height="100" rx="18" fill="{c2}" opacity=".92"/>
        <rect x="74" y="-18" width="44" height="100" rx="18" fill="{c2}" opacity=".92"/>"""
    if categoria == "parlantes-y-monitores":
        return f"""
        <rect x="-82" y="-155" width="164" height="310" rx="24" fill="none" stroke="{c1}" stroke-width="10"/>
        <circle cx="0" cy="58" r="58" fill="none" stroke="{c2}" stroke-width="9"/>
        <circle cx="0" cy="58" r="24" fill="{c2}" opacity=".75"/>
        <circle cx="0" cy="-72" r="32" fill="none" stroke="{c1}" stroke-width="7"/>
        <path d="M-40 -155 v-18 h80 v18" fill="none" stroke="{c2}" stroke-width="8"/>"""
    if categoria == "amplificadores":
        return f"""
        <rect x="-125" y="-95" width="250" height="190" rx="20" fill="none" stroke="{c1}" stroke-width="10"/>
        <circle cx="-72" cy="-28" r="25" fill="none" stroke="{c2}" stroke-width="7"/>
        <circle cx="-10" cy="-28" r="25" fill="none" stroke="{c2}" stroke-width="7"/>
        <circle cx="55" cy="-28" r="25" fill="none" stroke="{c1}" stroke-width="7"/>
        <rect x="-85" y="32" width="170" height="12" rx="6" fill="{c2}" opacity=".8"/>
        <rect x="-85" y="60" width="115" height="9" rx="4" fill="{c1}" opacity=".5"/>"""
    if categoria == "microfonos":
        return f"""
        <rect x="-40" y="-165" width="80" height="195" rx="40" fill="none" stroke="{c1}" stroke-width="11"/>
        <g stroke="{c2}" stroke-width="5" opacity=".8">
          <path d="M-22 -120h44M-22 -96h44M-22 -72h44M-22 -48h44"/>
        </g>
        <path d="M-90 -60 a90 90 0 0 0 180 0" fill="none" stroke="{c2}" stroke-width="11" stroke-linecap="round"/>
        <path d="M0 30 v92 M-62 122 h124" stroke="{c2}" stroke-width="11" stroke-linecap="round"/>"""
    if categoria == "interfaces-de-audio":
        return f"""
        <rect x="-145" y="-90" width="290" height="180" rx="22" fill="none" stroke="{c1}" stroke-width="10"/>
        <circle cx="-88" cy="-28" r="27" fill="none" stroke="{c2}" stroke-width="7"/>
        <circle cx="-16" cy="-28" r="27" fill="none" stroke="{c2}" stroke-width="7"/>
        <circle cx="72" cy="-22" r="36" fill="none" stroke="{c1}" stroke-width="8"/>
        <rect x="-115" y="34" width="230" height="13" rx="6" fill="{c2}" opacity=".72"/>
        <rect x="-115" y="62" width="150" height="9" rx="4" fill="{c1}" opacity=".5"/>"""
    return f"""
        <path d="M-120 -80 C -40 -170, 40 100, 120 20" fill="none" stroke="{c1}" stroke-width="15" stroke-linecap="round"/>
        <rect x="-168" y="-108" width="58" height="54" rx="12" fill="{c2}"/>
        <rect x="110" y="-6" width="58" height="54" rx="12" fill="{c2}"/>
        <circle cx="-139" cy="-81" r="8" fill="#0b1220"/>
        <circle cx="139" cy="21" r="8" fill="#0b1220"/>"""


def _svg(producto, variante):
    c1, c2, fondo, etiqueta = PALETAS.get(
        producto.categoria.slug, ("#4de2c0", "#4bc0ff", "#071018", "AUDIO")
    )
    if variante == 2:
        c1, c2 = c2, c1
        fondo = "#0d1420"
    elif variante == 3:
        fondo = "#101018"
    rotacion = {1: 0, 2: -7, 3: 6}[variante]
    escala = {1: 1, 2: 1.1, 3: 0.94}[variante]
    marca = escape(producto.marca.nombre.upper())
    nombre = escape(producto.nombre)
    tamano = 34 if len(producto.nombre) <= 20 else 28
    etiqueta = escape(etiqueta)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" role="img" aria-label="{escape(producto.nombre)}">
  <defs>
    <linearGradient id="fondo" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{fondo}"/>
      <stop offset="100%" stop-color="#05070c"/>
    </linearGradient>
    <radialGradient id="halo" cx="50%" cy="45%" r="55%">
      <stop offset="0%" stop-color="{c1}" stop-opacity=".22"/>
      <stop offset="100%" stop-color="{c1}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="acento" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="10" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <rect width="800" height="600" fill="url(#fondo)"/>
  <rect width="800" height="600" fill="url(#halo)"/>
  <g opacity=".06" stroke="{c1}" stroke-width="1">
    <path d="M0 120h800M0 240h800M0 360h800M0 480h800M160 0v600M320 0v600M480 0v600M640 0v600"/>
  </g>
  <circle cx="400" cy="300" r="205" fill="none" stroke="{c1}" stroke-opacity=".16" stroke-width="2"/>
  <circle cx="400" cy="300" r="165" fill="none" stroke="{c2}" stroke-opacity=".1" stroke-width="1"/>
  <text x="400" y="62" text-anchor="middle" fill="{c1}" font-family="Arial, Helvetica, sans-serif" font-size="20" font-weight="700" letter-spacing="6">{marca}</text>
  <g transform="translate(400 300) scale({escala}) rotate({rotacion})" filter="url(#glow)">
    {_icono(producto.categoria.slug, "url(#acento)", c2)}
  </g>
  <text x="400" y="520" text-anchor="middle" fill="#eef6ff" font-family="Arial, Helvetica, sans-serif" font-size="{tamano}" font-weight="700" textLength="680" lengthAdjust="spacingAndGlyphs">{nombre}</text>
  <text x="400" y="556" text-anchor="middle" fill="{c2}" font-family="Arial, Helvetica, sans-serif" font-size="16" letter-spacing="4">{etiqueta} · SONORA</text>
</svg>
"""


def _carpeta_productos():
    destino = Path(settings.BASE_DIR) / "static" / "img" / "productos"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def _buscar_imagen(destino, producto, variante):
    """Devuelve el archivo existente para una variante, sin importar el formato."""
    for extension in EXTENSIONES_IMAGEN:
        candidato = destino / f"{producto.slug}-{variante}{extension}"
        if candidato.exists():
            return candidato
    return None


def rutas_imagenes_producto(producto):
    """Rutas de las tres vistas, respetando fotos reales ya presentes.

    Si una variante no existe, se genera el SVG de respaldo solo para esa
    variante. Así el comando ``seed`` nunca reemplaza fotografías reales.
    """
    destino = _carpeta_productos()
    rutas = []
    faltantes = []
    for variante in (1, 2, 3):
        archivo = _buscar_imagen(destino, producto, variante)
        if archivo is None:
            faltantes.append(variante)
            rutas.append(None)
        else:
            rutas.append(f"img/productos/{archivo.name}")

    if faltantes:
        generadas = generar_imagenes_producto(producto)
        for indice in range(3):
            if rutas[indice] is None:
                rutas[indice] = generadas[indice]

    return rutas


def generar_imagenes_producto(producto):
    """Escribe las variantes SVG que falten y devuelve sus rutas relativas.

    Nunca sobrescribe un archivo existente: las fotos o ilustraciones
    personalizadas se conservan al volver a ejecutar ``seed``.
    """
    destino = _carpeta_productos()
    rutas = []
    for variante in (1, 2, 3):
        nombre_archivo = f"{producto.slug}-{variante}.svg"
        archivo = destino / nombre_archivo
        if not archivo.exists():
            archivo.write_text(_svg(producto, variante), encoding="utf-8")
        rutas.append(f"img/productos/{nombre_archivo}")
    return rutas


def generar_placeholder():
    destino = Path(settings.BASE_DIR) / "static" / "img" / "productos"
    destino.mkdir(parents=True, exist_ok=True)
    archivo = destino / "placeholder.svg"
    if not archivo.exists():
        archivo.write_text(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">
  <rect width="800" height="600" fill="#101622"/>
  <text x="400" y="290" text-anchor="middle" fill="#4de2c0" font-family="Arial" font-size="34" font-weight="700">SONORA</text>
  <text x="400" y="330" text-anchor="middle" fill="#8b9bb8" font-family="Arial" font-size="18">Imagen del producto</text>
</svg>""",
            encoding="utf-8",
        )
