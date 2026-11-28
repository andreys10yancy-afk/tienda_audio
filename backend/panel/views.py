"""Panel de vendedor y administrador."""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Avg, Count, DecimalField, F, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogo.models import Categoria, Producto
from cuentas.decoradores import solo_admin, vendedor_o_admin
from cuentas.models import PerfilUsuario
from pedidos.forms import EstadoPedidoForm
from pedidos.models import DetallePedido, Pedido
from pedidos.servicios import cambiar_estado, estados_siguientes

from .forms import ProductoForm, ProductoImagenFormSet, UsuarioRolForm

MESES = [
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]


def _rango_mes_actual():
    hoy = timezone.localdate()
    return hoy.replace(day=1), hoy


@vendedor_o_admin
def dashboard(request):
    hoy = timezone.localdate()
    inicio_mes, _ = _rango_mes_actual()
    ventas_mes = (
        Pedido.objects.filter(
            estado__in=Pedido.ESTADOS_VENTA,
            creado_en__date__gte=inicio_mes,
        ).aggregate(total=Sum("total"))["total"]
        or Decimal("0")
    )
    contexto = {
        "pedidos_pendientes": Pedido.objects.filter(
            estado__in=[Pedido.PENDIENTE, Pedido.PAGADO, Pedido.PREPARANDO]
        ).count(),
        "pedidos_hoy": Pedido.objects.filter(creado_en__date=hoy).count(),
        "stock_bajo": Producto.objects.filter(
            activo=True, stock__lte=settings.UMBRAL_STOCK_BAJO
        ).count(),
        "ventas_mes": ventas_mes,
        "ultimos_pedidos": Pedido.objects.select_related("cliente")[:6],
        "productos_stock_bajo": Producto.objects.filter(
            activo=True, stock__lte=settings.UMBRAL_STOCK_BAJO
        ).order_by("stock")[:5],
        "total_productos": Producto.objects.filter(activo=True).count(),
        "total_clientes": PerfilUsuario.objects.filter(rol="cliente").count(),
    }
    return render(request, "panel/dashboard.html", contexto)


@vendedor_o_admin
def productos(request):
    queryset = (
        Producto.objects.select_related("marca", "categoria")
        .prefetch_related("imagenes")
        .order_by("nombre")
    )
    busqueda = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "")
    stock = request.GET.get("stock", "")
    activo = request.GET.get("activo", "")

    if busqueda:
        queryset = queryset.filter(
            Q(nombre__icontains=busqueda)
            | Q(sku__icontains=busqueda)
            | Q(marca__nombre__icontains=busqueda)
        )
    if categoria:
        queryset = queryset.filter(categoria__slug=categoria)
    if stock == "bajo":
        queryset = queryset.filter(stock__lte=settings.UMBRAL_STOCK_BAJO)
    elif stock == "agotado":
        queryset = queryset.filter(stock=0)
    if activo == "1":
        queryset = queryset.filter(activo=True)
    elif activo == "0":
        queryset = queryset.filter(activo=False)

    paginador = Paginator(queryset, 15)
    page_obj = paginador.get_page(request.GET.get("page"))

    return render(
        request,
        "panel/productos.html",
        {
            "page_obj": page_obj,
            "total": paginador.count,
            "categorias": Categoria.objects.all(),
            "filtros": {
                "q": busqueda,
                "categoria": categoria,
                "stock": stock,
                "activo": activo,
            },
            "umbral": settings.UMBRAL_STOCK_BAJO,
        },
    )


@vendedor_o_admin
def producto_crear(request):
    if request.method == "POST":
        form = ProductoForm(request.POST)
        formset = ProductoImagenFormSet(request.POST, prefix="imagenes")
        if form.is_valid() and formset.is_valid():
            producto = form.save()
            formset.instance = producto
            formset.save()
            messages.success(request, f"Producto «{producto.nombre}» creado correctamente.")
            return redirect("panel:productos")
        messages.error(request, "Revisa los datos del producto y sus imágenes.")
    else:
        form = ProductoForm()
        formset = ProductoImagenFormSet(prefix="imagenes")

    return render(
        request,
        "panel/producto_form.html",
        {"form": form, "formset": formset, "producto": None},
    )


@vendedor_o_admin
def producto_editar(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == "POST":
        form = ProductoForm(request.POST, instance=producto)
        formset = ProductoImagenFormSet(
            request.POST, instance=producto, prefix="imagenes"
        )
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f"Producto «{producto.nombre}» actualizado.")
            return redirect("panel:productos")
        messages.error(request, "Revisa los datos del producto y sus imágenes.")
    else:
        form = ProductoForm(instance=producto)
        formset = ProductoImagenFormSet(instance=producto, prefix="imagenes")

    return render(
        request,
        "panel/producto_form.html",
        {"form": form, "formset": formset, "producto": producto},
    )


@vendedor_o_admin
@require_POST
def producto_eliminar(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    if producto.detalles_pedido.exists():
        producto.activo = False
        producto.save(update_fields=["activo"])
        messages.warning(
            request,
            "El producto tiene pedidos asociados, así que se desactivó en lugar de eliminarse.",
        )
    else:
        nombre = producto.nombre
        producto.delete()
        messages.success(request, f"Producto «{nombre}» eliminado.")
    return redirect("panel:productos")


@vendedor_o_admin
def pedidos(request):
    queryset = Pedido.objects.select_related("cliente").order_by("-creado_en")
    estado = request.GET.get("estado", "")
    busqueda = request.GET.get("q", "").strip()
    if estado:
        queryset = queryset.filter(estado=estado)
    if busqueda:
        queryset = queryset.filter(
            Q(numero__icontains=busqueda)
            | Q(cliente__username__icontains=busqueda)
            | Q(cliente__email__icontains=busqueda)
            | Q(nombre_envio__icontains=busqueda)
        )
    paginador = Paginator(queryset, 15)
    page_obj = paginador.get_page(request.GET.get("page"))
    return render(
        request,
        "panel/pedidos.html",
        {
            "page_obj": page_obj,
            "total": paginador.count,
            "estados": Pedido.ESTADOS,
            "filtros": {"estado": estado, "q": busqueda},
        },
    )


@vendedor_o_admin
def pedido_detalle(request, numero):
    pedido = get_object_or_404(
        Pedido.objects.select_related("cliente").prefetch_related(
            "detalles__producto__marca", "historial__creado_por"
        ),
        numero=numero,
    )
    siguientes = estados_siguientes(pedido)
    form = EstadoPedidoForm(estados_permitidos=siguientes)
    return render(
        request,
        "panel/pedido_detalle.html",
        {"pedido": pedido, "form": form, "siguientes": siguientes},
    )


@vendedor_o_admin
@require_POST
def pedido_estado(request, numero):
    pedido = get_object_or_404(Pedido, numero=numero)
    form = EstadoPedidoForm(
        request.POST, estados_permitidos=estados_siguientes(pedido)
    )
    if form.is_valid():
        try:
            cambiar_estado(
                pedido,
                form.cleaned_data["estado"],
                request.user,
                form.cleaned_data.get("nota", ""),
            )
        except ValueError as error:
            messages.error(request, str(error))
        else:
            messages.success(
                request,
                f"El pedido {pedido.numero} pasó a «{pedido.get_estado_display()}».",
            )
    else:
        messages.error(request, "Selecciona un estado válido.")
    return redirect("panel:pedido_detalle", numero=pedido.numero)


@solo_admin
def usuarios(request):
    queryset = User.objects.select_related("perfil").order_by("username")
    busqueda = request.GET.get("q", "").strip()
    if busqueda:
        queryset = queryset.filter(
            Q(username__icontains=busqueda)
            | Q(email__icontains=busqueda)
            | Q(first_name__icontains=busqueda)
            | Q(last_name__icontains=busqueda)
        )
    paginador = Paginator(queryset, 20)
    page_obj = paginador.get_page(request.GET.get("page"))
    return render(
        request,
        "panel/usuarios.html",
        {
            "page_obj": page_obj,
            "total": paginador.count,
            "roles": PerfilUsuario.ROLES,
            "busqueda": busqueda,
        },
    )


@solo_admin
@require_POST
def usuario_editar(request, user_id):
    usuario = get_object_or_404(User, pk=user_id)
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
    form = UsuarioRolForm(request.POST)
    if form.is_valid():
        nuevo_rol = form.cleaned_data["rol"]
        activo = form.cleaned_data["activo"]
        if usuario == request.user and (nuevo_rol != PerfilUsuario.ADMIN or not activo):
            messages.error(
                request, "No puedes quitarte el rol de administrador ni desactivar tu propia cuenta."
            )
        elif usuario.is_superuser and nuevo_rol != PerfilUsuario.ADMIN:
            messages.error(
                request, "Un superusuario debe conservar el rol de administrador."
            )
        else:
            perfil.rol = nuevo_rol
            perfil.save(update_fields=["rol"])
            usuario.is_active = activo
            usuario.save(update_fields=["is_active"])
            messages.success(
                request, f"Usuario «{usuario.username}» actualizado correctamente."
            )
    else:
        messages.error(request, "Los datos del usuario no son válidos.")
    return redirect("panel:usuarios")


@solo_admin
def estadisticas(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    # Ventas de los últimos 12 meses (incluyendo el actual).
    meses = []
    for i in range(11, -1, -1):
        anio = hoy.year
        mes = hoy.month - i
        while mes <= 0:
            mes += 12
            anio -= 1
        meses.append((anio, mes))
    inicio = date(meses[0][0], meses[0][1], 1)

    ventas_por_mes = (
        Pedido.objects.filter(
            estado__in=Pedido.ESTADOS_VENTA, creado_en__date__gte=inicio
        )
        .annotate(mes=TruncMonth("creado_en"))
        .values("mes")
        .annotate(total=Sum("total"))
        .order_by("mes")
    )
    mapa_ventas = {
        (fila["mes"].year, fila["mes"].month): fila["total"] for fila in ventas_por_mes
    }
    etiquetas_meses = [f"{MESES[mes - 1]} {str(anio)[2:]}" for anio, mes in meses]
    valores_meses = [float(mapa_ventas.get((anio, mes), 0)) for anio, mes in meses]
    maximo_mes = max(valores_meses) if valores_meses and max(valores_meses) else 1
    serie_meses = [
        {
            "etiqueta": etiqueta,
            "valor": valor,
            "porcentaje": round((valor / maximo_mes) * 100),
        }
        for etiqueta, valor in zip(etiquetas_meses, valores_meses)
    ]

    top_productos = list(
        DetallePedido.objects.filter(pedido__estado__in=Pedido.ESTADOS_VENTA)
        .values("nombre_producto")
        .annotate(
            unidades=Sum("cantidad"),
            ingresos=Sum(
                F("cantidad") * F("precio_unitario"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            ),
        )
        .order_by("-unidades")[:6]
    )
    maximo_unidades = max([p["unidades"] for p in top_productos], default=1) or 1
    for producto in top_productos:
        producto["porcentaje"] = round((producto["unidades"] / maximo_unidades) * 100)

    ventas_categoria = list(
        DetallePedido.objects.filter(pedido__estado__in=Pedido.ESTADOS_VENTA)
        .values("producto__categoria__nombre")
        .annotate(
            ingresos=Sum(
                F("cantidad") * F("precio_unitario"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
        .order_by("-ingresos")
    )
    maximo_categoria = max(
        [float(c["ingresos"]) for c in ventas_categoria], default=1
    ) or 1
    for categoria in ventas_categoria:
        categoria["porcentaje"] = round(
            (float(categoria["ingresos"]) / maximo_categoria) * 100
        )

    por_estado = {
        fila["estado"]: fila["total"]
        for fila in Pedido.objects.values("estado").annotate(total=Count("id"))
    }
    estados_resumen = [
        {"valor": valor, "etiqueta": etiqueta, "total": por_estado.get(valor, 0)}
        for valor, etiqueta in Pedido.ESTADOS
    ]

    contexto = {
        "ventas_mes_actual": Pedido.objects.filter(
            estado__in=Pedido.ESTADOS_VENTA, creado_en__date__gte=inicio_mes
        ).aggregate(total=Sum("total"))["total"]
        or 0,
        "pedidos_mes_actual": Pedido.objects.filter(
            creado_en__date__gte=inicio_mes
        ).count(),
        "clientes_total": PerfilUsuario.objects.filter(rol=PerfilUsuario.CLIENTE).count(),
        "ticket_promedio": Pedido.objects.filter(
            estado__in=Pedido.ESTADOS_VENTA
        ).aggregate(promedio=Avg("total"))["promedio"]
        or 0,
        "etiquetas_meses": etiquetas_meses,
        "valores_meses": valores_meses,
        "maximo_mes": maximo_mes,
        "serie_meses": serie_meses,
        "top_productos": top_productos,
        "maximo_unidades": maximo_unidades,
        "ventas_categoria": ventas_categoria,
        "maximo_categoria": maximo_categoria,
        "stock_bajo": Producto.objects.filter(
            activo=True, stock__lte=settings.UMBRAL_STOCK_BAJO
        ).order_by("stock"),
        "por_estado": por_estado,
        "estados_resumen": estados_resumen,
        "estados": Pedido.ESTADOS,
        "umbral": settings.UMBRAL_STOCK_BAJO,
        "total_ventas": Pedido.objects.filter(
            estado__in=Pedido.ESTADOS_VENTA
        ).aggregate(total=Sum("total"))["total"]
        or 0,
    }
    return render(request, "panel/estadisticas.html", contexto)
