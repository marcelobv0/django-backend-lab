# Geohashing: proximity search without PostGIS

**Concept:** a geohash encodes a `(lat, lng)` point as a short base-32 string by
**interleaving the bits** of latitude and longitude — a Z-order (Morton) curve
over the globe. Its defining property:

> nearby points share a long common prefix.

That lets you answer "what's near me?" — normally a 2-D spatial query needing
PostGIS or an R-tree — with a plain **string prefix match on a B-tree index**.

## How the encoding works

Longitude and latitude are each binary-searched (is it in the west or east
half? north or south?), and the yes/no bits are **interleaved** and grouped into
5-bit base-32 characters. Each extra character makes the cell ~32× smaller:

| precision | cell size (≈) |
|---|---|
| 4 | 39 km × 20 km |
| 6 | 1.2 km × 0.6 km |
| 8 | 38 m × 19 m |
| 9 | ~5 m × 5 m |

So `encode(57.64911, 10.40744, 11) → "u4pruydqqvj"`, and `"u4pruy"` (its
6-char prefix) is the enclosing ~1 km cell.

## The boundary problem (and the fix)

Prefix matching has one trap: two points can be metres apart but sit on opposite
sides of a cell edge, sharing **no** prefix. The fix is to search the query
cell **plus its eight neighbours** — the 3×3 block from `expand()`. `neighbors()`
implements Niemeyer's adjacency/border tables; a test asserts the relation is
symmetric (if *m* borders *g*, then *g* borders *m*).

`precision_for_radius()` then picks a precision whose cell is at least the search
radius on its short side, which **guarantees** the 3×3 block fully covers a
radius-sized circle around any point in the centre cell — so the prefix search
can't miss a match.

## Try it

```
GET /api/geo/encode/?lat=40.4168&lng=-3.7038&precision=7
GET /api/geo/nearby/?lat=40.4168&lng=-3.7038&radius_m=1500
GET /api/geo/places/
```

`nearby` returns the matches ranked by true haversine distance, plus the exact
`cells_searched` so you can see the 3×3 block:

```jsonc
{
  "query": { "lat": 40.4168, "lng": -3.7038, "radius_m": 1500 },
  "geohash_precision": 5,
  "cells_searched": ["ezjmg", "ezjmu", "ezjms", ...],   // 9 cells
  "count": 7,
  "results": [ { "name": "Madrid Cafe 3", "distance_m": 210.4, ... }, ... ]
}
```

The database query is the interesting part — an indexed prefix range scan:

```python
q = Q()
for cell in expand(center_geohash):        # 9 prefixes
    q |= Q(geohash__startswith=cell)       # -> B-tree range scan on geohash
Place.objects.filter(q)
```

## How it's proven

[`tests/test_geohash.py`](tests/test_geohash.py) checks encode against the
canonical values (`u4pruydqqvj`, `ezs42`), the prefix property, decode round-trip,
and neighbour symmetry.

[`tests/test_api.py`](tests/test_api.py) proves **correctness end-to-end**: over
80 random places the geohash-prefix search returns *exactly* the same set as a
brute-force haversine scan, and a dedicated test places two points across a cell
boundary to confirm neighbour expansion doesn't miss either one.

## Trade-offs vs PostGIS

Geohashing is a lightweight, index-only, database-agnostic approach — great when
you can't (or don't want to) run PostGIS. Its limits: cells are rectangular
(not true radius), sizes jump 32× per character, and it distorts near the poles.
For exact k-NN or polygon queries, reach for PostGIS / `ST_DWithin`. This demo
is precisely the case *for* geohashing — proximity search on a plain Postgres
column.
