"""Registro, acceso, salida y perfil del usuario."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import DatosPersonalesForm, LoginForm, PerfilForm, RegistroForm
from .models import PerfilUsuario


def registro(request):
    if request.user.is_authenticated:
        return redirect("paginas:home")

    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(
                request,
                f"¡Bienvenido a SONORA, {usuario.first_name or usuario.username}! "
                "Tu cuenta fue creada correctamente.",
            )
            return redirect("paginas:home")
        messages.error(request, "Revisa los campos marcados para completar tu registro.")
    else:
        form = RegistroForm()

    return render(request, "cuentas/registro.html", {"form": form})


class IniciarSesion(LoginView):
    template_name = "cuentas/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        usuario = form.get_user()
        messages.success(
            self.request,
            f"Bienvenido de nuevo, {usuario.first_name or usuario.username}.",
        )
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Usuario o contraseña incorrectos.")
        return super().form_invalid(form)


@login_required
def perfil(request):
    perfil_obj, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)

    if request.method == "POST":
        datos_form = DatosPersonalesForm(request.POST, instance=request.user)
        perfil_form = PerfilForm(request.POST, instance=perfil_obj)
        if datos_form.is_valid() and perfil_form.is_valid():
            datos_form.save()
            perfil_form.save()
            messages.success(request, "Tus datos se actualizaron correctamente.")
            return redirect("cuentas:perfil")
        messages.error(request, "Revisa los datos marcados.")
    else:
        datos_form = DatosPersonalesForm(instance=request.user)
        perfil_form = PerfilForm(instance=perfil_obj)

    return render(
        request,
        "cuentas/perfil.html",
        {"datos_form": datos_form, "perfil_form": perfil_form, "perfil": perfil_obj},
    )


class CambiarPassword(PasswordChangeView):
    template_name = "cuentas/password.html"
    success_url = reverse_lazy("cuentas:perfil")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña se actualizó correctamente.")
        return super().form_valid(form)
