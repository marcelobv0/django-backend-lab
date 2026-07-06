"""Bridge between the ORM and the pure-Python algorithms in ``algorithms.py``.

Building the adjacency map is itself a small N+1 lesson: we pull every edge in a
single ``values_list`` query instead of walking ``node.edges_out`` per node.
"""

from apps.routing.algorithms import Graph
from apps.routing.models import Edge, Node


def load_graph() -> tuple[Graph, dict[int, Node]]:
    """Return ``(adjacency_map, {node_id: Node})`` using two queries total."""
    nodes = {node.id: node for node in Node.objects.all()}

    graph: Graph = {node_id: [] for node_id in nodes}
    # One flat query for the whole edge set — no per-node lookups.
    for source_id, target_id, weight in Edge.objects.values_list(
        "source_id", "target_id", "weight"
    ):
        graph[source_id].append((target_id, weight))

    return graph, nodes
