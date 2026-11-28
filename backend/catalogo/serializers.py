"""Serializers: convierten los modelos en JSON (y viceversa)."""

from rest_framework import serializers

from .models import Categoria, Marca, Producto, ProductoImagen


class MarcaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Marca
        fields = ["id", "nombre", "slug", "pais", "sitio_web"]


class CategoriaSerializer(serializers.ModelSerializer):
    total_productos = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Categoria
        fields = ["id", "nombre", "slug", "descripcion", "icono", "total_productos"]


class ProductoImagenSerializer(serializers.ModelSerializer):
    url = serializers.CharField(read_only=True)

    class Meta:
        model = ProductoImagen
        fields = ["id", "imagen", "url", "alt", "orden"]


class ProductoSerializer(serializers.ModelSerializer):
    # Lectura: objetos anidados para que el frontend muestre los nombres.
    marca = MarcaSerializer(read_only=True)
    categoria = CategoriaSerializer(read_only=True)
    imagenes = ProductoImagenSerializer(many=True, read_only=True)

    # Escritura: el panel/API usa IDs.
    marca_id = serializers.PrimaryKeyRelatedField(
        queryset=Marca.objects.all(), source="marca", write_only=True
    )
    categoria_id = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(), source="categoria", write_only=True
    )

    disponible = serializers.BooleanField(read_only=True)
    precio_actual = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    tiene_oferta = serializers.BooleanField(read_only=True)
    descuento_porcentaje = serializers.IntegerField(read_only=True)
    imagen_url = serializers.CharField(read_only=True)

    class Meta:
        model = Producto
        fields = [
            "id",
            "nombre",
            "slug",
            "sku",
            "marca",
            "marca_id",
            "categoria",
            "categoria_id",
            "precio",
            "precio_oferta",
            "precio_actual",
            "tiene_oferta",
            "descuento_porcentaje",
            "stock",
            "disponible",
            "descripcion",
            "imagen",
            "imagen_url",
            "imagenes",
            "potencia_w",
            "impedancia_ohm",
            "conectividad",
            "garantia_meses",
            "destacado",
            "activo",
            "creado_en",
            "actualizado_en",
        ]
