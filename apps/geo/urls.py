from django.urls import path

from apps.geo.views import EncodeView, NearbyView, PlaceListView

app_name = "geo"

urlpatterns = [
    path("places/", PlaceListView.as_view(), name="places"),
    path("encode/", EncodeView.as_view(), name="encode"),
    path("nearby/", NearbyView.as_view(), name="nearby"),
]
