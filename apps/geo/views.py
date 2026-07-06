"""Geohashing endpoints.

    GET /api/geo/places/                              -> list places
    GET /api/geo/encode/?lat=&lng=&precision=         -> geohash + box + neighbours
    GET /api/geo/nearby/?lat=&lng=&radius_m=&precision= -> proximity search

`nearby` is the headline: it derives a geohash prefix for the query point,
expands it to the 3×3 block of cells (so points just across a cell boundary
aren't missed), and does an indexed ``geohash__startswith`` search — then ranks
the survivors by true haversine distance.
"""

from django.db.models import Q
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.geo.algorithms import (
    bounding_box,
    encode,
    expand,
    haversine,
    neighbors,
    precision_for_radius,
)
from apps.geo.models import Place
from apps.geo.serializers import NearbyPlaceSerializer, PlaceSerializer


def _float(request: Request, key: str) -> float:
    try:
        return float(request.query_params[key])
    except (KeyError, ValueError):
        raise ValidationError(f"Provide a numeric '{key}' query param.") from None


class PlaceListView(ListAPIView):
    serializer_class = PlaceSerializer
    pagination_class = None
    queryset = Place.objects.all()


class EncodeView(APIView):
    """Educational helper: show the geohash, its cell box and its neighbours."""

    def get(self, request: Request) -> Response:
        lat = _float(request, "lat")
        lng = _float(request, "lng")
        precision = int(request.query_params.get("precision", 9))
        geohash = encode(lat, lng, precision)
        lat_min, lat_max, lng_min, lng_max = bounding_box(geohash)
        return Response(
            {
                "lat": lat,
                "lng": lng,
                "precision": precision,
                "geohash": geohash,
                "bounding_box": {
                    "lat_min": lat_min,
                    "lat_max": lat_max,
                    "lng_min": lng_min,
                    "lng_max": lng_max,
                },
                "neighbors": neighbors(geohash),
            }
        )


class NearbyView(APIView):
    def get(self, request: Request) -> Response:
        lat = _float(request, "lat")
        lng = _float(request, "lng")
        radius_m = float(request.query_params.get("radius_m", 1000))

        # Precision is chosen so one cell is at least `radius_m` on its short
        # side; callers can override to see the effect.
        precision = int(
            request.query_params.get("precision") or precision_for_radius(radius_m, lat)
        )

        center = encode(lat, lng, precision)
        cells = expand(center)

        prefix_filter = Q()
        for cell in cells:
            prefix_filter |= Q(geohash__startswith=cell)

        results = []
        for place in Place.objects.filter(prefix_filter):
            distance = haversine(lat, lng, place.lat, place.lng)
            if distance <= radius_m:
                place.distance_m = round(distance, 1)
                results.append(place)
        results.sort(key=lambda p: p.distance_m)

        return Response(
            {
                "query": {"lat": lat, "lng": lng, "radius_m": radius_m},
                "geohash_precision": precision,
                "cells_searched": cells,
                "count": len(results),
                "results": NearbyPlaceSerializer(results, many=True).data,
            }
        )
