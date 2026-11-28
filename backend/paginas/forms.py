"""Formulario de contacto."""

from django import forms

from .models import MensajeContacto


class ContactoForm(forms.ModelForm):
    acepta_politica = forms.BooleanField(
        label="Autorizo el tratamiento de mis datos para responder esta solicitud.",
        required=True,
        error_messages={
            "required": "Debes autorizar el tratamiento de datos para enviar el mensaje."
        },
    )

    class Meta:
        model = MensajeContacto
        fields = ["nombre", "email", "telefono", "asunto", "mensaje"]
        labels = {
            "nombre": "Nombre completo",
            "email": "Correo electrónico",
            "telefono": "Teléfono (opcional)",
            "asunto": "Asunto",
            "mensaje": "Mensaje",
        }
        widgets = {
            "mensaje": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Cuéntanos qué necesitas y te responderemos pronto.",
                }
            ),
            "nombre": forms.TextInput(attrs={"placeholder": "Ej. Ana Gómez"}),
            "email": forms.EmailInput(attrs={"placeholder": "ana@ejemplo.com"}),
            "telefono": forms.TextInput(attrs={"placeholder": "300 123 4567"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            if nombre == "acepta_politica":
                continue
            campo.widget.attrs.setdefault("class", "input-sonora")

    def clean_mensaje(self):
        mensaje = self.cleaned_data["mensaje"].strip()
        if len(mensaje) < 15:
            raise forms.ValidationError("Escribe un mensaje de al menos 15 caracteres.")
        return mensaje

    def clean_telefono(self):
        telefono = self.cleaned_data.get("telefono", "").strip()
        if telefono and len("".join(c for c in telefono if c.isdigit())) < 7:
            raise forms.ValidationError("Ingresa un teléfono válido.")
        return telefono
