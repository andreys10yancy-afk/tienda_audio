"""Normaliza las fotos del catálogo y sincroniza las rutas de la base de datos.

Convierte cada imagen de producto a WebP sobre un lienzo cuadrado blanco, de
modo que todas las fichas y tarjetas tengan la misma proporción sin recortes.
También actualiza ``Producto.imagen`` y ``ProductoImagen`` para que apunten a
los archivos nuevos.

Uso:
    python manage.py normalizar_imagenes
    python manage.py normalizar_imagenes --dry-run
    python manage.py normalizar_imagenes --tamano 1200 --calidad 88
"""

import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageOps

from catalogo.models import Producto, ProductoImagen

EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp", ".avif")


def _abrir_imagen(ruta):
    """Abre una imagen, corrige la orientación EXIF y la deja en RGB."""
    with Image.open(ruta) as original:
        imagen = ImageOps.exif_transpose(original)
        if imagen.mode in ("RGBA", "LA", "P"):
            imagen = imagen.convert("RGBA")
            fondo = Image.new("RGB", imagen.size, "white")
            fondo.paste(imagen, mask=imagen.split()[-1])
            return fondo
        return imagen.convert("RGB").copy()


class Command(BaseCommand):
    help = (
        "Convierte las imágenes de los productos a WebP cuadrado y actualiza "
        "las rutas en la base de datos."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Muestra los cambios sin escribir archivos ni tocar la base de datos.",
        )
        parser.add_argument(
            "--tamano",
            type=int,
            default=1000,
            help="Lado del lienzo cuadrado en píxeles (por defecto 1000).",
        )
        parser.add_argument(
            "--calidad",
            type=int,
            default=85,
            help="Calidad de compresión WebP, de 1 a 100 (por defecto 85).",
        )
        parser.add_argument(
            "--sin-copia",
            action="store_true",
            help="No guarda una copia de las imágenes originales en media/.",
        )

    def handle(self, *args, **opciones):
        destino = Path(settings.BASE_DIR) / "static" / "img" / "productos"
        respaldo = Path(settings.MEDIA_ROOT) / "originales_productos"
        tamano = max(200, opciones["tamano"])
        calidad = min(100, max(1, opciones["calidad"]))
        dry_run = opciones["dry_run"]
        guardar_copia = not opciones["sin_copia"]

        if not destino.exists():
            self.stderr.write(f"No existe la carpeta {destino}")
            return

        convertidas = 0
        sin_imagen = []

        for producto in Producto.objects.prefetch_related("imagenes").order_by("slug"):
            rutas = []
            for variante in (1, 2, 3):
                origen = None
                for extension in EXTENSIONES:
                    candidato = destino / f"{producto.slug}-{variante}{extension}"
                    if candidato.exists():
                        origen = candidato
                        break

                if origen is None:
                    sin_imagen.append(f"{producto.slug}-{variante}")
                    rutas = []
                    break

                salida = destino / f"{producto.slug}-{variante}.webp"

                if dry_run:
                    self.stdout.write(f"{origen.name} -> {salida.name}")
                    rutas.append(f"img/productos/{salida.name}")
                    continue

                if guardar_copia:
                    respaldo.mkdir(parents=True, exist_ok=True)
                    copia = respaldo / origen.name
                    if not copia.exists():
                        shutil.copy2(origen, copia)

                imagen = _abrir_imagen(origen)
                imagen.thumbnail((tamano - 40, tamano - 40), Image.LANCZOS)

                lienzo = Image.new("RGB", (tamano, tamano), "white")
                posicion = (
                    (tamano - imagen.width) // 2,
                    (tamano - imagen.height) // 2,
                )
                lienzo.paste(imagen, posicion)

                temporal = destino / f".{producto.slug}-{variante}.tmp.webp"
                lienzo.save(temporal, "WEBP", quality=calidad, method=6)
                temporal.replace(salida)

                if origen.resolve() != salida.resolve():
                    origen.unlink()

                rutas.append(f"img/productos/{salida.name}")
                convertidas += 1

            if dry_run or not rutas:
                continue

            producto.imagen = rutas[0]
            producto.save(update_fields=["imagen"])

            for orden, ruta in enumerate(rutas, start=1):
                ProductoImagen.objects.update_or_create(
                    producto=producto,
                    orden=orden,
                    defaults={
                        "imagen": ruta,
                        "alt": f"{producto.nombre} · vista {orden}",
                    },
                )

            self.stdout.write(
                self.style.SUCCESS(f"{producto.slug}: 3 imágenes WebP actualizadas")
            )

        if sin_imagen:
            self.stderr.write(
                self.style.WARNING(
                    "Productos sin las tres variantes: " + ", ".join(sin_imagen)
                )
            )

        if dry_run:
            self.stdout.write(self.style.WARNING("Simulación: no se escribió nada."))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Listo: {convertidas} imágenes normalizadas a WebP."
                )
            )
