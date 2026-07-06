"""Endpoint tests: seed a small, geographically consistent graph and route it.

Edge weights are real haversine distances so the straight-line A* heuristic
stays admissible — the direct A->C edge is a long "detour" road, so the cheapest
route is the two-hop path through B, and both algorithms must agree on it.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.routing.algorithms import haversine
from apps.routing.models import Edge, Node


class RoutingAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Three points along the equator, ~556 m apart each.
        cls.a = Node.objects.create(name="A", lat=0.0, lng=0.000)
        cls.b = Node.objects.create(name="B", lat=0.0, lng=0.005)
        cls.c = Node.objects.create(name="C", lat=0.0, lng=0.010)
        w_ab = haversine(cls.a.lat, cls.a.lng, cls.b.lat, cls.b.lng)
        w_bc = haversine(cls.b.lat, cls.b.lng, cls.c.lat, cls.c.lng)
        cls.two_hop_cost = round(w_ab + w_bc, 1)
        # Direct A<->C road exists but detours (5 km), so B is the shortcut.
        for src, dst, weight in [
            (cls.a, cls.b, w_ab),
            (cls.b, cls.c, w_bc),
            (cls.a, cls.c, 5000.0),
        ]:
            Edge.objects.create(source=src, target=dst, weight=weight)
            Edge.objects.create(source=dst, target=src, weight=weight)

    def setUp(self):
        self.client = APIClient()

    def test_dijkstra_takes_the_two_hop_shortcut(self):
        resp = self.client.get(
            reverse("routing:dijkstra"),
            {"source": self.a.id, "target": self.c.id},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual([p["name"] for p in body["path"]], ["A", "B", "C"])
        self.assertEqual(body["hops"], 2)
        self.assertEqual(body["cost_m"], self.two_hop_cost)

    def test_astar_matches_dijkstra(self):
        params = {"source": self.a.id, "target": self.c.id}
        d = self.client.get(reverse("routing:dijkstra"), params).json()
        a = self.client.get(reverse("routing:astar"), params).json()
        self.assertEqual(d["cost_m"], a["cost_m"])
        self.assertEqual([p["name"] for p in d["path"]], [p["name"] for p in a["path"]])

    def test_missing_params_returns_400(self):
        self.assertEqual(self.client.get(reverse("routing:dijkstra")).status_code, 400)

    def test_unknown_node_returns_404(self):
        resp = self.client.get(
            reverse("routing:dijkstra"), {"source": 99999, "target": self.c.id}
        )
        self.assertEqual(resp.status_code, 404)
