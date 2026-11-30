"""Carga los datos de demostración solo si el catálogo está vacío.

Se usa desde build.sh en Render: garantiza que la tienda tenga productos en el
primer deploy sin sobrescribir los datos en despliegues posteriores.
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand

from catalogo.models import Categoria, Producto


class Command(BaseCommand):
    help = "Ejecuta seed solo cuando no hay categorías ni productos."

    def handle(self, *args, **options):
        if Categoria.objects.exists() and Producto.objects.exists():
            self.stdout.write("Datos de demostración ya presentes; no se hace nada.")
            return

        self.stdout.write("Catálogo vacío: cargando datos de demostración...")
        call_command("seed", stdout=self.stdout)
