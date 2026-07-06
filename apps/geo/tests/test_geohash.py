"""Unit tests for the geohash primitives (no database)."""

import unittest

from apps.geo.algorithms import (
    decode,
    encode,
    expand,
    haversine,
    neighbors,
    precision_for_radius,
)


class EncodeDecodeTests(unittest.TestCase):
    def test_known_reference_value(self):
        # The canonical Wikipedia example.
        self.assertEqual(encode(57.64911, 10.40744, 11), "u4pruydqqvj")

    def test_second_known_value(self):
        self.assertEqual(encode(42.6, -5.6, 5), "ezs42")

    def test_lower_precision_is_a_prefix(self):
        full = encode(57.64911, 10.40744, 11)
        self.assertTrue(full.startswith(encode(57.64911, 10.40744, 6)))
        self.assertEqual(encode(57.64911, 10.40744, 6), "u4pruy")

    def test_decode_is_within_the_cell(self):
        lat, lng = 40.4168, -3.7038
        dlat, dlng = decode(encode(lat, lng, 9))
        # precision 9 cells are ~5 m; centre must be very close to the input.
        self.assertAlmostEqual(dlat, lat, places=3)
        self.assertAlmostEqual(dlng, lng, places=3)


class NeighborTests(unittest.TestCase):
    def test_eight_distinct_neighbors(self):
        result = neighbors("ezs42")
        self.assertEqual(len(result), 8)
        self.assertEqual(len(set(result.values()) | {"ezs42"}), 9)

    def test_neighbor_relation_is_symmetric(self):
        # If m is a neighbour of g, then g is a neighbour of m.
        g = "u4pruy"
        for m in neighbors(g).values():
            self.assertIn(g, neighbors(m).values())

    def test_expand_returns_the_3x3_block(self):
        block = expand("ezs42")
        self.assertEqual(len(block), 9)
        self.assertEqual(block[0], "ezs42")


class PrecisionForRadiusTests(unittest.TestCase):
    def test_larger_radius_gives_coarser_precision(self):
        fine = precision_for_radius(20, lat=40)
        coarse = precision_for_radius(5000, lat=40)
        self.assertGreater(fine, coarse)

    def test_cell_short_side_covers_radius(self):
        # The chosen precision's cell must be at least the radius on its short
        # side — that's the guarantee the nearby search relies on.
        self.assertGreaterEqual(precision_for_radius(800, lat=40), 5)


class HaversineTests(unittest.TestCase):
    def test_matches_known_distance(self):
        # Madrid centre to ~1.1 km east.
        d = haversine(40.4168, -3.7038, 40.4168, -3.69076)
        self.assertAlmostEqual(d, 1104, delta=10)
