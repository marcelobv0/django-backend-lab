"""Deterministic grid-graph generator, shared by the seeder and the tests.

A regular lat/lng grid is the clearest way to see A* beat Dijkstra: with a
straight-line heuristic, A* marches toward the goal while Dijkstra expands a
circle around the source.
"""

from apps.routing.algorithms import haversine

# Centre roughly on Madrid; ~0.003 deg between nodes is ~300 m.
DEFAULT_CENTER = (40.4168, -3.7038)


def build_grid(
    rows: int = 6,
    cols: int = 6,
    center: tuple[float, float] = DEFAULT_CENTER,
    step_deg: float = 0.003,
) -> tuple[list[dict], list[tuple[int, int, float]]]:
    """Return ``(nodes, edges)``.

    ``nodes`` is a row-major list of ``{"name", "lat", "lng"}``.
    ``edges`` is a list of undirected ``(i, j, weight_m)`` pairs referencing
    node *indices* (0-based); the caller expands them into both directions.
    """
    center_lat, center_lng = center
    nodes: list[dict] = []
    index: dict[tuple[int, int], int] = {}

    for r in range(rows):
        for c in range(cols):
            index[(r, c)] = len(nodes)
            nodes.append(
                {
                    "name": f"r{r}c{c}",
                    "lat": center_lat + (r - rows / 2) * step_deg,
                    "lng": center_lng + (c - cols / 2) * step_deg,
                }
            )

    edges: list[tuple[int, int, float]] = []
    for r in range(rows):
        for c in range(cols):
            i = index[(r, c)]
            for dr, dc in ((0, 1), (1, 0)):  # right and down neighbours
                nr, nc = r + dr, c + dc
                if nr < rows and nc < cols:
                    j = index[(nr, nc)]
                    weight = haversine(
                        nodes[i]["lat"],
                        nodes[i]["lng"],
                        nodes[j]["lat"],
                        nodes[j]["lng"],
                    )
                    edges.append((i, j, weight))

    return nodes, edges


def to_adjacency(
    node_ids: list[int], edges: list[tuple[int, int, float]]
) -> dict[int, list[tuple[int, float]]]:
    """Turn indexed undirected edges into a bidirectional adjacency map."""
    graph: dict[int, list[tuple[int, float]]] = {nid: [] for nid in node_ids}
    for i, j, weight in edges:
        graph[node_ids[i]].append((node_ids[j], weight))
        graph[node_ids[j]].append((node_ids[i], weight))
    return graph
