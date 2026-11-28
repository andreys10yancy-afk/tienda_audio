"""Formularios de checkout y gestión de pedidos."""

import re

from django import forms
from django.utils import timezone

from .models import Pedido


def _luhn(numero):
    suma = 0
    alternar = False
    for digito in reversed(numero):
        valor = int(digito)
        if alternar:
            valor *= 2
            if valor > 9:
                valor -= 9
        suma += valor
        alternar = not alternar
    return suma % 10 == 0


class CheckoutForm(forms.Form):
    nombre_completo = forms.CharField(
        max_length=160,
        label="Nombre completo",
        widget=forms.TextInput(attrs={"placeholder": "Ej. Juan Pérez", "autocomplete": "name"}),
    )
    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={"placeholder": "tucorreo@ejemplo.com", "autocomplete": "email"}
        ),
    )
    telefono = forms.CharField(
        max_length=20,
        label="Teléfono",
        widget=forms.TextInput(
            attrs={"placeholder": "300 123 4567", "autocomplete": "tel"}
        ),
    )
    direccion = forms.CharField(
        max_length=220,
        label="Dirección de envío",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Calle 123 # 45-67, barrio, referencias",
                "autocomplete": "street-address",
            }
        ),
    )
    ciudad = forms.CharField(
        max_length=80,
        label="Ciudad",
        widget=forms.TextInput(attrs={"autocomplete": "address-level2"}),
    )
    departamento = forms.CharField(
        max_length=80,
        label="Departamento",
        widget=forms.TextInput(attrs={"autocomplete": "address-level1"}),
    )
    codigo_postal = forms.CharField(
        max_length=12,
        required=False,
        label="Código postal (opcional)",
    )
    notas = forms.CharField(
        required=False,
        label="Notas para la entrega (opcional)",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Torre, apartamento, horario..."}),
    )
    metodo_pago = forms.ChoiceField(
        choices=Pedido.METODOS_PAGO,
        label="Método de pago",
        widget=forms.RadioSelect,
    )
    numero_tarjeta = forms.CharField(
        max_length=25,
        required=False,
        label="Número de tarjeta",
        widget=forms.TextInput(
            attrs={
                "placeholder": "4242 4242 4242 4242",
                "inputmode": "numeric",
                "autocomplete": "cc-number",
            }
        ),
    )
    titular = forms.CharField(
        max_length=120,
        required=False,
        label="Nombre del titular",
        widget=forms.TextInput(attrs={"autocomplete": "cc-name"}),
    )
    vencimiento = forms.CharField(
        max_length=5,
        required=False,
        label="Vencimiento (MM/AA)",
        widget=forms.TextInput(
            attrs={"placeholder": "12/30", "autocomplete": "cc-exp"}
        ),
    )
    cvv = forms.CharField(
        max_length=4,
        required=False,
        label="CVV",
        widget=forms.TextInput(
            attrs={
                "placeholder": "123",
                "inputmode": "numeric",
                "autocomplete": "cc-csc",
            }
        ),
    )
    acepta_terminos = forms.BooleanField(
        label="Acepto los términos, la política de privacidad y la política de devoluciones.",
        required=True,
        error_messages={
            "required": "Debes aceptar los términos para completar la compra."
        },
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            if nombre == "metodo_pago":
                continue
            if isinstance(campo.widget, forms.CheckboxInput):
                continue
            campo.widget.attrs.setdefault("class", "input-sonora")

    # ------------------------------------------------------------------
    # Validaciones
    # ------------------------------------------------------------------

    def clean_nombre_completo(self):
        nombre = self.cleaned_data["nombre_completo"].strip()
        if len(nombre.split()) < 2:
            raise forms.ValidationError("Escribe tu nombre y apellido.")
        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"].strip()
        digitos = re.sub(r"\D", "", telefono)
        if len(digitos) < 7 or len(digitos) > 12:
            raise forms.ValidationError("Ingresa un teléfono válido (entre 7 y 12 dígitos).")
        return telefono

    def clean_direccion(self):
        direccion = self.cleaned_data["direccion"].strip()
        if len(direccion) < 8:
            raise forms.ValidationError("La dirección es demasiado corta.")
        return direccion

    def clean_codigo_postal(self):
        valor = self.cleaned_data.get("codigo_postal", "").strip()
        if valor and not re.fullmatch(r"\d{4,8}", valor):
            raise forms.ValidationError("El código postal debe tener entre 4 y 8 dígitos.")
        return valor

    def clean_numero_tarjeta(self):
        numero = re.sub(r"[\s-]", "", self.cleaned_data.get("numero_tarjeta", ""))
        if numero and (not numero.isdigit() or len(numero) < 13 or len(numero) > 19):
            raise forms.ValidationError("El número de tarjeta debe tener entre 13 y 19 dígitos.")
        if numero and not _luhn(numero):
            raise forms.ValidationError("El número de tarjeta no es válido.")
        return numero

    def clean_vencimiento(self):
        valor = self.cleaned_data.get("vencimiento", "").strip()
        if not valor:
            return valor
        coincidencia = re.fullmatch(r"(0[1-9]|1[0-2])/(\d{2})", valor)
        if not coincidencia:
            raise forms.ValidationError("Usa el formato MM/AA, por ejemplo 12/30.")
        mes = int(coincidencia.group(1))
        anio = 2000 + int(coincidencia.group(2))
        hoy = timezone.localdate()
        if (anio, mes) < (hoy.year, hoy.month):
            raise forms.ValidationError("La tarjeta está vencida.")
        if anio > hoy.year + 15:
            raise forms.ValidationError("Verifica el año de vencimiento.")
        return valor

    def clean_cvv(self):
        valor = self.cleaned_data.get("cvv", "").strip()
        if valor and not re.fullmatch(r"\d{3,4}", valor):
            raise forms.ValidationError("El CVV debe tener 3 o 4 dígitos.")
        return valor

    def clean(self):
        datos = super().clean()
        metodo = datos.get("metodo_pago")
        if metodo == "tarjeta":
            requeridos = {
                "numero_tarjeta": "Ingresa el número de la tarjeta.",
                "titular": "Ingresa el nombre del titular.",
                "vencimiento": "Ingresa el vencimiento.",
                "cvv": "Ingresa el CVV.",
            }
            for campo, mensaje in requeridos.items():
                if not datos.get(campo):
                    self.add_error(campo, mensaje)
        else:
            # Nunca se guardan datos de tarjeta si se paga por otro medio.
            datos["numero_tarjeta"] = ""
            datos["titular"] = ""
            datos["vencimiento"] = ""
            datos["cvv"] = ""
        return datos


class EstadoPedidoForm(forms.Form):
    estado = forms.ChoiceField(choices=Pedido.ESTADOS, label="Nuevo estado")
    nota = forms.CharField(
        required=False,
        label="Nota interna (opcional)",
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, estados_permitidos=None, **kwargs):
        super().__init__(*args, **kwargs)
        if estados_permitidos is not None:
            self.fields["estado"].choices = [
                (valor, etiqueta)
                for valor, etiqueta in Pedido.ESTADOS
                if valor in estados_permitidos
            ]
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "input-sonora")
