# Maps & shortest paths: Dijkstra and A*

**Concept:** a road network is a weighted graph — intersections are *nodes*,
roads are *edges*, and the weight is travel cost. "Fastest route from A to B" is
the shortest path. Two classic algorithms solve it; A* is the one that actually
powers map apps.

## The data model

```
Node (name, lat, lng)
Edge (source -> target, weight in metres)
```

Undirected roads are stored as two directed edges. Each weight is the
**haversine** (great-circle) distance between the endpoints, which matters for
the heuristic below.

The algorithms themselves live in [`algorithms.py`](algorithms.py) and take a
plain adjacency map — **no Django imports** — so they're unit-tested on
hand-built graphs. [`services.py`](services.py) loads the graph from the
database in two queries and hands it over.

## Dijkstra

Uniform-cost search with a priority queue (`heapq`). It always expands the
cheapest-known node next, so with non-negative weights the first time a node is
finalised, its cost is optimal. It has **no notion of direction** toward the
target — it fans out in every direction like an expanding circle.

Complexity: `O((V + E) log V)`.

## A*

A* is Dijkstra plus a heuristic. It orders the frontier by

```
f(n) = g(n) + h(n)
       │       └── estimated remaining cost from n to the target
       └────────── known cost from the source to n
```

With a good `h`, the search is pulled toward the goal and expands far fewer
nodes — for the **same optimal path**.

Two properties make that guarantee hold, and this repo's heuristic has both:

- **Admissible** — `h` never *overestimates* the true remaining cost ⇒ the
  path A* returns is optimal.
- **Consistent** — `h(a) ≤ w(a, b) + h(b)` for every edge ⇒ it's safe to
  finalise a node the first time it's popped (so the closed-set is correct).

The heuristic here is the straight-line **haversine distance to the target**.
Because a straight line is never longer than the road distance, it can't
overestimate — admissible by construction. Set `h(n) = 0` and A* degenerates
back into Dijkstra exactly; a test pins that equivalence.

## Try it

```
GET /api/routing/nodes/                        # list node ids
GET /api/routing/dijkstra/?source=1&target=36
GET /api/routing/astar/?source=1&target=36
```

Both return the path, `cost_m`, and `nodes_expanded`. On the seeded 6×6 grid A*
and Dijkstra return the identical path and cost, but A* reports a smaller
`nodes_expanded` — its concrete advantage, in one number.

```jsonc
{
  "algorithm": "a_star",
  "cost_m": 2937.7,
  "hops": 10,
  "nodes_expanded": 31,      // Dijkstra expands 36 (the whole grid) for the same answer
  "path": [ { "id": 1, "name": "r0c0", ... }, ... ]
}
```

*(Node ids come from the seed; run `GET /api/routing/nodes/` to see them, or
read the ids the seeder prints.)*

## How it's proven

[`tests/test_algorithms.py`](tests/test_algorithms.py):

- haversine matches the known ~111.19 km per degree of longitude at the equator;
- Dijkstra picks the cheaper multi-hop path over a pricey direct edge;
- on an 8×8 grid, **A*'s cost equals Dijkstra's** (optimality) while
  **A* expands strictly fewer nodes**;
- **A* with `h = 0` equals Dijkstra** in both cost and nodes expanded.

[`tests/test_api.py`](tests/test_api.py) seeds a small graph through the ORM and
checks the endpoints return the cheapest path and agree with each other.

## Where this goes in the real world

Production routers (OSRM, Valhalla, pgRouting) are A* / contraction-hierarchy
variants over the same idea. The heuristic changes with the cost model — great-
circle distance for shortest distance, `distance / max_speed` for fastest time.
