"""Inicio, páginas informativas, contacto y 404."""

from django.contrib import messages
from django.db.models import Count, F, Q
from django.shortcuts import redirect, render

from catalogo.models import Categoria, Marca, Producto
from pedidos.correos import enviar_mensaje_contacto

from .forms import ContactoForm


def _productos():
    return Producto.objects.filter(activo=True).select_related(
        "marca", "categoria"
    ).prefetch_related("imagenes")


def home(request):
    categorias = Categoria.objects.annotate(
        total=Count("productos", filter=Q(productos__activo=True))
    ).order_by("orden", "nombre")
    destacados = _productos().filter(destacado=True)[:8]
    ofertas = _productos().filter(
        precio_oferta__isnull=False, precio_oferta__lt=F("precio")
    )[:4]
    recientes = _productos().order_by("-creado_en")[:4]
    descuento_max = max(
        (producto.descuento_porcentaje for producto in ofertas), default=0
    )
    marcas = (
        Marca.objects.annotate(
            total=Count("productos", filter=Q(productos__activo=True))
        )
        .filter(total__gt=0)
        .order_by("nombre")
    )

    return render(
        request,
        "paginas/home.html",
        {
            "categorias": categorias,
            "destacados": destacados,
            "ofertas": ofertas,
            "recientes": recientes,
            "marcas": marcas,
            "descuento_max": descuento_max,
        },
    )


def nosotros(request):
    return render(request, "paginas/nosotros.html")


def faq(request):
    return render(request, "paginas/faq.html")


def garantia(request):
    return render(request, "paginas/garantia.html")


def devoluciones(request):
    return render(request, "paginas/devoluciones.html")


def contacto(request):
    if request.method == "POST":
        form = ContactoForm(request.POST)
        if form.is_valid():
            mensaje = form.save()
            enviar_mensaje_contacto(mensaje)
            messages.success(
                request,
                "Recibimos tu mensaje. Te responderemos al correo indicado en un plazo "
                "de 24 a 48 horas hábiles.",
            )
            return redirect("paginas:contacto")
        messages.error(request, "Revisa los campos marcados antes de enviar.")
    else:
        form = ContactoForm()

    return render(request, "paginas/contacto.html", {"form": form})


def error_404(request, exception=None):
    return render(request, "paginas/404.html", status=404)
