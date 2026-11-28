"""Formularios de registro, acceso y perfil."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import PerfilUsuario


class RegistroForm(UserCreationForm):
    first_name = forms.CharField(label="Nombres", max_length=150)
    last_name = forms.CharField(label="Apellidos", max_length=150)
    email = forms.EmailField(label="Correo electrónico")
    telefono = forms.CharField(
        label="Teléfono", max_length=20, required=False, help_text="Opcional."
    )
    acepta_terminos = forms.BooleanField(
        label="Acepto las políticas de tratamiento de datos y los términos de la tienda.",
        required=True,
        error_messages={
            "required": "Debes aceptar los términos para crear tu cuenta."
        },
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "telefono",
            "password1",
            "password2",
            "acepta_terminos",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {
            "username": "Ej. juanperez",
            "first_name": "Ej. Juan",
            "last_name": "Ej. Pérez",
            "email": "tucorreo@ejemplo.com",
            "telefono": "300 123 4567",
        }
        for nombre, campo in self.fields.items():
            campo.widget.attrs.setdefault("class", "input-sonora")
            if nombre in placeholders:
                campo.widget.attrs["placeholder"] = placeholders[nombre]
        self.fields["username"].help_text = (
            "Máximo 150 caracteres. Letras, números y @/./+/-/_."
        )
        self.fields["password1"].help_text = (
            "Mínimo 8 caracteres, no puede ser completamente numérica."
        )
        self.fields["password2"].help_text = "Repite la contraseña."

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta registrada con este correo.")
        return email

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.email = self.cleaned_data["email"]
        usuario.first_name = self.cleaned_data["first_name"]
        usuario.last_name = self.cleaned_data["last_name"]
        if commit:
            usuario.save()
            perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
            perfil.telefono = self.cleaned_data.get("telefono", "")
            perfil.save(update_fields=["telefono"])
        return usuario


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "input-sonora", "placeholder": "Tu usuario"}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "input-sonora", "placeholder": "Tu contraseña"}
        )


class DatosPersonalesForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        labels = {
            "first_name": "Nombres",
            "last_name": "Apellidos",
            "email": "Correo electrónico",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "input-sonora")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        repetido = (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        )
        if repetido:
            raise forms.ValidationError("Ese correo ya está en uso por otra cuenta.")
        return email


class PerfilForm(forms.ModelForm):
    class Meta:
        model = PerfilUsuario
        fields = ["telefono", "direccion", "ciudad", "departamento"]
        labels = {
            "telefono": "Teléfono",
            "direccion": "Dirección de envío",
            "ciudad": "Ciudad",
            "departamento": "Departamento",
        }
        widgets = {
            "direccion": forms.TextInput(
                attrs={"placeholder": "Calle 123 # 45-67, barrio..."}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "input-sonora")
