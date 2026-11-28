"""Rutas del panel de gestión."""

from django.urls import path

from . import views

app_name = "panel"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("productos/", views.productos, name="productos"),
    path("productos/nuevo/", views.producto_crear, name="producto_crear"),
    path("productos/<int:pk>/editar/", views.producto_editar, name="producto_editar"),
    path(
        "productos/<int:pk>/eliminar/",
        views.producto_eliminar,
        name="producto_eliminar",
    ),
    path("pedidos/", views.pedidos, name="pedidos"),
    path("pedidos/<str:numero>/", views.pedido_detalle, name="pedido_detalle"),
    path("pedidos/<str:numero>/estado/", views.pedido_estado, name="pedido_estado"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/<int:user_id>/", views.usuario_editar, name="usuario_editar"),
    path("estadisticas/", views.estadisticas, name="estadisticas"),
]
