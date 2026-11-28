"""Rutas del carrito, checkout y pedidos."""

from django.urls import path

from . import views

app_name = "pedidos"

urlpatterns = [
    path("carrito/", views.ver_carrito, name="carrito"),
    path("carrito/agregar/<int:producto_id>/", views.agregar, name="agregar"),
    path(
        "carrito/actualizar/<int:producto_id>/",
        views.actualizar,
        name="actualizar",
    ),
    path("carrito/eliminar/<int:producto_id>/", views.eliminar, name="eliminar"),
    path("carrito/vaciar/", views.vaciar, name="vaciar"),
    path("checkout/", views.checkout, name="checkout"),
    path(
        "checkout/confirmacion/<str:numero>/",
        views.confirmacion,
        name="confirmacion",
    ),
    path("mis-pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("mis-pedidos/<str:numero>/", views.detalle_pedido, name="detalle"),
    path("mis-pedidos/<str:numero>/factura/", views.factura, name="factura"),
    path("mis-pedidos/<str:numero>/cancelar/", views.cancelar, name="cancelar"),
]
