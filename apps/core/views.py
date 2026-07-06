"""Core endpoints: a self-documenting API index and a health check."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView


class APIRootView(APIView):
    """A hand-written index so `/api/` documents every demo in one place."""

    def get(self, request: Request) -> Response:
        def url(name: str) -> str:
            return reverse(name, request=request)

        return Response(
            {
                "message": "Django backend lab — four backend concepts, each runnable.",
                "demos": {
                    "n_plus_one": {
                        "what": "The ORM N+1 query problem and three fixes.",
                        "endpoints": {
                            "naive": url("nplusone:books-naive"),
                            "optimized": url("nplusone:books-optimized"),
                            "annotated": url("nplusone:books-annotated"),
                        },
                    },
                    "routing": {
                        "what": "Shortest path on a map graph: Dijkstra vs A*.",
                        "endpoints": {
                            "nodes": url("routing:nodes"),
                            "dijkstra": url("routing:dijkstra") + "?source=1&target=36",
                            "astar": url("routing:astar") + "?source=1&target=36",
                        },
                    },
                    "geo": {
                        "what": "Geohashing: prefix-based proximity search without PostGIS.",
                        "endpoints": {
                            "places": url("geo:places"),
                            "encode": url("geo:encode")
                            + "?lat=40.4168&lng=-3.7038&precision=7",
                            "nearby": url("geo:nearby")
                            + "?lat=40.4168&lng=-3.7038&radius_m=1000",
                        },
                    },
                },
                "health": url("core:health"),
            }
        )


class HealthView(APIView):
    """Liveness probe."""

    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})
