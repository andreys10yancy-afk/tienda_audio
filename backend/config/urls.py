"""URLs principales del proyecto SONORA."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("catalogo.urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("cuenta/", include("cuentas.urls")),
    path("panel/", include("panel.urls")),
    path("catalogo/", include("catalogo.urls_web")),
    path("", include("pedidos.urls")),
    path("", include("paginas.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "paginas.views.error_404"
