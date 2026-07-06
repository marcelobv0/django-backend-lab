"""Endpoints that run Dijkstra and A* over the graph in the database.

    GET /api/routing/nodes/                     -> list nodes (to find ids)
    GET /api/routing/dijkstra/?source=&target=  -> shortest path via Dijkstra
    GET /api/routing/astar/?source=&target=     -> shortest path via A*

Both search endpoints return the path, its total cost and — crucially — how
many nodes were expanded, so you can watch A* do less work for the same answer.
"""

from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.routing.algorithms import a_star, dijkstra, haversine
from apps.routing.models import Node
from apps.routing.serializers import NodeSerializer
from apps.routing.services import load_graph


class NodeListView(ListAPIView):
    serializer_class = NodeSerializer
    pagination_class = None
    queryset = Node.objects.all()


class _BaseRouteView(APIView):
    """Shared param parsing + response shaping for the two search endpoints."""

    algorithm = "dijkstra"

    def _get_endpoints(self, request: Request) -> tuple[int, int]:
        try:
            source = int(request.query_params["source"])
            target = int(request.query_params["target"])
        except (KeyError, ValueError):
            raise ValidationError(
                "Provide integer 'source' and 'target' query params, "
                "e.g. ?source=1&target=36"
            ) from None
        return source, target

    def _run(self, graph, nodes, source, target):
        raise NotImplementedError

    def get(self, request: Request) -> Response:
        source, target = self._get_endpoints(request)
        graph, nodes = load_graph()
        if source not in nodes or target not in nodes:
            raise NotFound("Unknown source or target node id.")

        result = self._run(graph, nodes, source, target)
        if not result.found:
            raise NotFound("No path exists between those nodes.")

        return Response(
            {
                "algorithm": self.algorithm,
                "source": NodeSerializer(nodes[source]).data,
                "target": NodeSerializer(nodes[target]).data,
                "cost_m": round(result.cost, 1),
                "hops": len(result.path) - 1,
                "nodes_expanded": result.expanded,
                "path": NodeSerializer([nodes[i] for i in result.path], many=True).data,
            }
        )


class DijkstraView(_BaseRouteView):
    algorithm = "dijkstra"

    def _run(self, graph, nodes, source, target):
        return dijkstra(graph, source, target)


class AStarView(_BaseRouteView):
    algorithm = "a_star"

    def _run(self, graph, nodes, source, target):
        goal = nodes[target]

        def heuristic(node_id: int) -> float:
            node = nodes[node_id]
            return haversine(node.lat, node.lng, goal.lat, goal.lng)

        return a_star(graph, source, target, heuristic)
