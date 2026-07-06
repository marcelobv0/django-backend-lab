"""Root URL configuration.

/                     -> redirects to /api/
/api/                 -> browsable index of every demo endpoint
/api/nplusone/...     -> the N+1 query problem
/api/routing/...      -> Dijkstra & A* pathfinding
/api/geo/...          -> geohashing proximity search
/admin/               -> Django admin
/api-auth/            -> login/logout for the DRF browsable API
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic.base import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/api/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    path("api/nplusone/", include("apps.nplusone.urls")),
    path("api/routing/", include("apps.routing.urls")),
    path("api/geo/", include("apps.geo.urls")),
    path("api-auth/", include("rest_framework.urls")),
]
