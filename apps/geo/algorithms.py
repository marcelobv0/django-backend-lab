"""Geohashing — pure Python, no dependencies.

A **geohash** encodes a (lat, lng) point as a short base-32 string by
interleaving the bits of latitude and longitude (a Z-order / Morton curve).
Its defining property:

    points that are close together share a long common prefix.

That turns "find things near me" — normally a 2-D range query needing PostGIS
or a spatial index — into a **string prefix match** on an ordinary B-tree
index. The catch is the boundary problem (two nearby points can straddle a cell
edge and share no prefix), which `neighbors()` / `expand()` solve by also
searching the eight surrounding cells.

Reference value: ``encode(57.64911, 10.40744, 11) == "u4pruydqqvj"``.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"
_BITS = (16, 8, 4, 2, 1)

EARTH_RADIUS_M = 6_371_000.0


def encode(lat: float, lng: float, precision: int = 12) -> str:
    """Encode a coordinate to a geohash of ``precision`` characters."""
    lat_lo, lat_hi = -90.0, 90.0
    lng_lo, lng_hi = -180.0, 180.0
    geohash: list[str] = []
    bit = 0
    ch = 0
    even = True  # even bits refine longitude, odd bits refine latitude

    while len(geohash) < precision:
        if even:
            mid = (lng_lo + lng_hi) / 2
            if lng >= mid:
                ch |= _BITS[bit]
                lng_lo = mid
            else:
                lng_hi = mid
        else:
            mid = (lat_lo + lat_hi) / 2
            if lat >= mid:
                ch |= _BITS[bit]
                lat_lo = mid
            else:
                lat_hi = mid
        even = not even

        if bit < 4:
            bit += 1
        else:
            geohash.append(_BASE32[ch])
            bit = 0
            ch = 0

    return "".join(geohash)


def bounding_box(geohash: str) -> tuple[float, float, float, float]:
    """Return ``(lat_min, lat_max, lng_min, lng_max)`` for a geohash cell."""
    lat_lo, lat_hi = -90.0, 90.0
    lng_lo, lng_hi = -180.0, 180.0
    even = True

    for char in geohash:
        idx = _BASE32.index(char)
        for mask in _BITS:
            if even:
                mid = (lng_lo + lng_hi) / 2
                if idx & mask:
                    lng_lo = mid
                else:
                    lng_hi = mid
            else:
                mid = (lat_lo + lat_hi) / 2
                if idx & mask:
                    lat_lo = mid
                else:
                    lat_hi = mid
            even = not even

    return lat_lo, lat_hi, lng_lo, lng_hi


def decode(geohash: str) -> tuple[float, float]:
    """Decode a geohash to the ``(lat, lng)`` centre of its cell."""
    lat_lo, lat_hi, lng_lo, lng_hi = bounding_box(geohash)
    return (lat_lo + lat_hi) / 2, (lng_lo + lng_hi) / 2


# --- neighbour computation (Niemeyer's adjacency/border tables) --------------
_NEIGHBOR = {
    "n": {"even": "p0r21436x8zb9dcf5h7kjnmqesgutwvy"},
    "s": {"even": "14365h7k9dcfesgujnmqp0r2twvyx8zb"},
    "e": {"even": "bc01fg45238967deuvhjyznpkmstqrwx"},
    "w": {"even": "238967debc01fg45kmstqrwxuvhjyznp"},
}
_BORDER = {
    "n": {"even": "prxz"},
    "s": {"even": "028b"},
    "e": {"even": "bcfguvyz"},
    "w": {"even": "0145hjnp"},
}
# Odd-length rules are the even rules rotated 90°.
_NEIGHBOR["n"]["odd"] = _NEIGHBOR["e"]["even"]
_NEIGHBOR["s"]["odd"] = _NEIGHBOR["w"]["even"]
_NEIGHBOR["e"]["odd"] = _NEIGHBOR["n"]["even"]
_NEIGHBOR["w"]["odd"] = _NEIGHBOR["s"]["even"]
_BORDER["n"]["odd"] = _BORDER["e"]["even"]
_BORDER["s"]["odd"] = _BORDER["w"]["even"]
_BORDER["e"]["odd"] = _BORDER["n"]["even"]
_BORDER["w"]["odd"] = _BORDER["s"]["even"]


def adjacent(geohash: str, direction: str) -> str:
    """The geohash of the cell touching ``geohash`` on the given side (n/s/e/w)."""
    geohash = geohash.lower()
    last = geohash[-1]
    parent = geohash[:-1]
    kind = "odd" if len(geohash) % 2 else "even"

    if last in _BORDER[direction][kind] and parent:
        parent = adjacent(parent, direction)
    return parent + _BASE32[_NEIGHBOR[direction][kind].index(last)]


def neighbors(geohash: str) -> dict[str, str]:
    """The eight geohashes surrounding ``geohash`` (same precision)."""
    north = adjacent(geohash, "n")
    south = adjacent(geohash, "s")
    return {
        "n": north,
        "s": south,
        "e": adjacent(geohash, "e"),
        "w": adjacent(geohash, "w"),
        "ne": adjacent(north, "e"),
        "nw": adjacent(north, "w"),
        "se": adjacent(south, "e"),
        "sw": adjacent(south, "w"),
    }


def expand(geohash: str) -> list[str]:
    """The 3×3 block: ``geohash`` plus its eight neighbours.

    Querying all nine prefixes is what makes prefix-based proximity search
    correct near cell boundaries.
    """
    return [geohash, *neighbors(geohash).values()]


# --- radius -> precision -----------------------------------------------------
# Approximate geohash cell size (metres) at the equator, indexed by precision.
_CELL_HEIGHT_M = {
    1: 4_992_600,
    2: 624_100,
    3: 156_000,
    4: 19_500,
    5: 4_900,
    6: 609.4,
    7: 152.4,
    8: 19.0,
    9: 4.8,
    10: 1.19,
    11: 0.149,
    12: 0.0186,
}
_CELL_WIDTH_M = {
    1: 5_009_400,
    2: 1_252_300,
    3: 156_500,
    4: 39_100,
    5: 4_900,
    6: 1_220.0,
    7: 152.9,
    8: 38.2,
    9: 4.8,
    10: 1.19,
    11: 0.149,
    12: 0.0372,
}


def precision_for_radius(
    radius_m: float, lat: float = 0.0, max_precision: int = 9
) -> int:
    """Finest precision whose cell is still at least ``radius_m`` on its short side.

    Guarantee: if a cell's shorter side ≥ ``radius_m``, then the 3×3 block from
    ``expand()`` fully covers a ``radius_m`` circle around any point in the
    centre cell — so a prefix search over those nine cells cannot miss a match.
    Longitude cells narrow toward the poles, so we scale width by ``cos(lat)``.
    """
    coslat = max(cos(radians(lat)), 1e-6)
    best = 1
    for precision in range(1, max_precision + 1):
        short_side = min(_CELL_HEIGHT_M[precision], _CELL_WIDTH_M[precision] * coslat)
        if short_side >= radius_m:
            best = precision
    return best


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points, in metres."""
    phi1, phi2 = radians(lat1), radians(lat2)
    d_phi = radians(lat2 - lat1)
    d_lambda = radians(lng2 - lng1)
    a = sin(d_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))
