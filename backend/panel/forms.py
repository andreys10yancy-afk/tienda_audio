"""Formularios del panel de gestión."""

from django import forms
from django.forms import inlineformset_factory

from catalogo.models import Producto, ProductoImagen
from cuentas.models import PerfilUsuario


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            "nombre",
            "sku",
            "marca",
            "categoria",
            "precio",
            "precio_oferta",
            "stock",
            "descripcion",
            "imagen",
            "potencia_w",
            "impedancia_ohm",
            "conectividad",
            "garantia_meses",
            "destacado",
            "activo",
        ]
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 4}),
            "imagen": forms.TextInput(
                attrs={"placeholder": "img/productos/mi-producto-1.webp"}
            ),
        }
        help_texts = {
            "imagen": "Ruta dentro de static/ o una URL completa.",
            "precio_oferta": "Opcional. Debe ser menor que el precio normal.",
            "sku": "Opcional. Código interno del producto.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            if isinstance(campo.widget, forms.CheckboxInput):
                continue
            campo.widget.attrs.setdefault("class", "input-sonora")

    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        if precio <= 0:
            raise forms.ValidationError("El precio debe ser mayor que cero.")
        return precio

    def clean(self):
        datos = super().clean()
        precio = datos.get("precio")
        oferta = datos.get("precio_oferta")
        if oferta is not None and precio is not None and oferta >= precio:
            self.add_error(
                "precio_oferta",
                "El precio de oferta debe ser menor que el precio normal.",
            )
        return datos


class ProductoImagenForm(forms.ModelForm):
    class Meta:
        model = ProductoImagen
        fields = ["imagen", "alt", "orden"]
        widgets = {
            "imagen": forms.TextInput(
                attrs={"placeholder": "img/productos/mi-producto-2.webp"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "input-sonora")


ProductoImagenFormSet = inlineformset_factory(
    Producto,
    ProductoImagen,
    form=ProductoImagenForm,
    extra=2,
    can_delete=True,
)


class UsuarioRolForm(forms.Form):
    rol = forms.ChoiceField(choices=PerfilUsuario.ROLES, label="Rol")
    activo = forms.BooleanField(required=False, label="Cuenta activa")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].widget.attrs.setdefault("class", "input-sonora")
