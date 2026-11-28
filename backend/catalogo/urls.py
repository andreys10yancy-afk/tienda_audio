"""Rutas de la API REST, generadas por el router de DRF."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("productos", views.ProductoViewSet, basename="producto")
router.register("categorias", views.CategoriaViewSet, basename="categoria")
router.register("marcas", views.MarcaViewSet, basename="marca")

urlpatterns = [
    path("", include(router.urls)),
]
