"""Unit tests for the pure-Python algorithms (no database)."""

import unittest

from apps.routing.algorithms import a_star, dijkstra, haversine
from apps.routing.grid import build_grid, to_adjacency


class HaversineTests(unittest.TestCase):
    def test_one_degree_of_longitude_at_equator(self):
        # ~111.19 km per degree of longitude at the equator.
        self.assertAlmostEqual(haversine(0, 0, 0, 1), 111_194.9, delta=5.0)

    def test_zero_distance(self):
        self.assertEqual(haversine(40.0, -3.0, 40.0, -3.0), 0.0)


class DijkstraTests(unittest.TestCase):
    def test_finds_cheaper_multi_hop_path(self):
        # Direct 1->3 costs 10, but 1->2->3 costs 1+1=2.
        graph = {1: [(2, 1.0), (3, 10.0)], 2: [(3, 1.0)], 3: []}
        result = dijkstra(graph, 1, 3)
        self.assertTrue(result.found)
        self.assertEqual(result.path, [1, 2, 3])
        self.assertEqual(result.cost, 2.0)

    def test_unreachable_target(self):
        graph = {1: [(2, 1.0)], 2: [], 3: []}
        result = dijkstra(graph, 1, 3)
        self.assertFalse(result.found)


class AStarVsDijkstraTests(unittest.TestCase):
    def setUp(self):
        nodes, edges = build_grid(rows=8, cols=8)
        self.ids = list(range(len(nodes)))
        self.graph = to_adjacency(self.ids, edges)
        self.coords = {i: (n["lat"], n["lng"]) for i, n in enumerate(nodes)}
        self.source = 0  # r0c0 corner
        self.target = len(nodes) - 1  # r7c7 opposite corner

    def _heuristic(self, target):
        tlat, tlng = self.coords[target]
        return lambda nid: haversine(*self.coords[nid], tlat, tlng)

    def test_astar_matches_dijkstra_cost(self):
        d = dijkstra(self.graph, self.source, self.target)
        a = a_star(self.graph, self.source, self.target, self._heuristic(self.target))
        self.assertTrue(d.found and a.found)
        # Same optimal cost — the heuristic must not change the answer.
        self.assertAlmostEqual(d.cost, a.cost, places=6)

    def test_astar_expands_fewer_nodes(self):
        d = dijkstra(self.graph, self.source, self.target)
        a = a_star(self.graph, self.source, self.target, self._heuristic(self.target))
        self.assertLess(a.expanded, d.expanded)

    def test_zero_heuristic_astar_is_dijkstra(self):
        d = dijkstra(self.graph, self.source, self.target)
        a = a_star(self.graph, self.source, self.target, lambda nid: 0.0)
        # With h=0, A* *is* Dijkstra: same cost and same amount of work.
        self.assertAlmostEqual(d.cost, a.cost, places=6)
        self.assertEqual(d.expanded, a.expanded)
