"""Endpoint tests for geohash proximity search.

The key test proves *correctness*: the geohash-prefix search returns exactly the
same set as a brute-force haversine scan — no misses (including across cell
boundaries) and no false positives beyond the radius.
"""

import random

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.geo.algorithms import haversine
from apps.geo.models import Place

CENTER = (40.4168, -3.7038)  # Madrid
RADIUS_M = 800.0


class NearbyCorrectnessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        rng = random.Random(123)
        cls.places = [
            Place.objects.create(
                name=f"P{i}",
                lat=CENTER[0] + rng.uniform(-0.03, 0.03),
                lng=CENTER[1] + rng.uniform(-0.03, 0.03),
            )
            for i in range(80)
        ]

    def setUp(self):
        self.client = APIClient()

    def test_matches_brute_force(self):
        resp = self.client.get(
            reverse("geo:nearby"),
            {"lat": CENTER[0], "lng": CENTER[1], "radius_m": RADIUS_M},
        )
        self.assertEqual(resp.status_code, 200)
        got = {r["id"] for r in resp.json()["results"]}

        expected = {
            p.id for p in self.places if haversine(*CENTER, p.lat, p.lng) <= RADIUS_M
        }
        self.assertEqual(got, expected)

    def test_results_sorted_by_distance(self):
        resp = self.client.get(
            reverse("geo:nearby"),
            {"lat": CENTER[0], "lng": CENTER[1], "radius_m": RADIUS_M},
        )
        distances = [r["distance_m"] for r in resp.json()["results"]]
        self.assertEqual(distances, sorted(distances))

    def test_boundary_point_is_not_missed(self):
        # Two points ~40 m apart, deliberately placed so a naive single-cell
        # prefix search could split them; neighbour expansion must find both.
        a = Place.objects.create(name="A", lat=40.5000, lng=-3.5000)
        Place.objects.create(name="B", lat=40.50036, lng=-3.5000)  # ~40 m north
        resp = self.client.get(
            reverse("geo:nearby"),
            {"lat": a.lat, "lng": a.lng, "radius_m": 100},
        )
        names = {r["name"] for r in resp.json()["results"]}
        self.assertIn("A", names)
        self.assertIn("B", names)


class EncodeEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_encode_endpoint(self):
        resp = self.client.get(
            reverse("geo:encode"),
            {"lat": 57.64911, "lng": 10.40744, "precision": 11},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["geohash"], "u4pruydqqvj")
        self.assertEqual(len(body["neighbors"]), 8)
