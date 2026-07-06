"""Pure-Python shortest-path algorithms — no Django imports.

Keeping the algorithms free of the ORM means they are trivially unit-testable
on hand-built graphs and reusable anywhere. The views in ``views.py`` load a
graph out of the database and hand it to these functions.

A *graph* here is a plain adjacency map::

    graph = {
        node_id: [(neighbour_id, weight), ...],
        ...
    }

Weights are non-negative (distances in metres). Both algorithms return a
:class:`SearchResult` so callers can compare not just the path and its cost but
also how many nodes each one had to expand — the whole point of A*.
"""

from __future__ import annotations

import heapq
from collections.abc import Callable
from dataclasses import dataclass, field
from math import asin, cos, radians, sin, sqrt

# Adjacency map: node -> list of (neighbour, weight)
Graph = dict[int, list[tuple[int, float]]]

EARTH_RADIUS_M = 6_371_000.0


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two lat/lng points, in metres.

    This is the straight-line ("as the crow flies") distance on a sphere. It is
    used both to weight the graph edges and as the A* heuristic — and because a
    straight line is never longer than a path along the roads, the heuristic
    never overestimates, which is exactly the admissibility A* requires.
    """
    phi1, phi2 = radians(lat1), radians(lat2)
    d_phi = radians(lat2 - lat1)
    d_lambda = radians(lng2 - lng1)
    a = sin(d_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


@dataclass
class SearchResult:
    """Outcome of a shortest-path search."""

    found: bool
    path: list[int] = field(default_factory=list)
    cost: float = float("inf")
    #: How many nodes were popped from the frontier ("expanded"). Lower is
    #: better — it is the concrete measure of A*'s advantage over Dijkstra.
    expanded: int = 0


def _reconstruct(came_from: dict[int, int], target: int) -> list[int]:
    path = [target]
    while target in came_from:
        target = came_from[target]
        path.append(target)
    path.reverse()
    return path


def dijkstra(graph: Graph, source: int, target: int) -> SearchResult:
    """Dijkstra's algorithm: uniform-cost search with a priority queue.

    Explores outward from ``source`` strictly in order of cheapest-known cost.
    With non-negative weights, the first time a node is finalised its cost is
    optimal. It has no sense of *direction* toward the target, so it fans out in
    all directions like an expanding circle.

    Complexity: ``O((V + E) log V)`` with a binary heap.
    """
    best: dict[int, float] = {source: 0.0}
    came_from: dict[int, int] = {}
    visited: set[int] = set()
    frontier: list[tuple[float, int]] = [(0.0, source)]
    expanded = 0

    while frontier:
        cost, node = heapq.heappop(frontier)
        if node in visited:
            continue
        visited.add(node)
        expanded += 1

        if node == target:
            return SearchResult(True, _reconstruct(came_from, target), cost, expanded)

        for neighbour, weight in graph.get(node, ()):
            new_cost = cost + weight
            if new_cost < best.get(neighbour, float("inf")):
                best[neighbour] = new_cost
                came_from[neighbour] = node
                heapq.heappush(frontier, (new_cost, neighbour))

    return SearchResult(False, expanded=expanded)


def a_star(
    graph: Graph,
    source: int,
    target: int,
    heuristic: Callable[[int], float],
) -> SearchResult:
    """A* search: Dijkstra guided by a heuristic.

    A* orders the frontier by ``f(n) = g(n) + h(n)`` where ``g`` is the known
    cost from the source and ``h`` is an *estimate* of the remaining cost to the
    target. A good heuristic focuses the search toward the goal, so A* typically
    expands far fewer nodes than Dijkstra while returning the same optimal path.

    Guarantees, given the properties this repo's heuristic satisfies:
      * **admissible** (``h`` never overestimates)      -> the path is optimal.
      * **consistent** (``h(a) <= w(a,b) + h(b)``)       -> safe to finalise a
        node the first time it is popped (the closed-set below is correct).

    Straight-line ``haversine`` distance to the target satisfies both on a graph
    whose edge weights are real travel distances. Passing ``heuristic=lambda n: 0``
    makes A* degenerate exactly into Dijkstra.
    """
    g_score: dict[int, float] = {source: 0.0}
    came_from: dict[int, int] = {}
    visited: set[int] = set()
    frontier: list[tuple[float, float, int]] = [(heuristic(source), 0.0, source)]
    expanded = 0

    while frontier:
        _f, g, node = heapq.heappop(frontier)
        if node in visited:
            continue
        visited.add(node)
        expanded += 1

        if node == target:
            return SearchResult(True, _reconstruct(came_from, target), g, expanded)

        for neighbour, weight in graph.get(node, ()):
            tentative = g + weight
            if tentative < g_score.get(neighbour, float("inf")):
                g_score[neighbour] = tentative
                came_from[neighbour] = node
                f = tentative + heuristic(neighbour)
                heapq.heappush(frontier, (f, tentative, neighbour))

    return SearchResult(False, expanded=expanded)
