# The N+1 query problem

**Concept:** an ORM lazily loads related rows, so serializing a list of `N`
parent objects while touching a relation fires **one extra query per row** —
`1 + N` queries (here `1 + 2N`, because each book touches *two* relations).
It never shows up on a laptop with 20 rows; it takes production down at 20,000.

## The schema

```
Author  1───many  Book  1───many  Review
```

Serializing a book renders its author's name, its review count and its average
rating — so each book reaches across both the `author` FK and the `reviews`
reverse relation.

## The three endpoints

All three return the **identical JSON**. Only the query count differs.

| Endpoint | Queryset | Queries for N books |
|---|---|---|
| `GET /api/nplusone/books/naive/` | `Book.objects.all()` | **1 + 2N** |
| `GET /api/nplusone/books/optimized/` | `.select_related("author").prefetch_related("reviews")` | **2** |
| `GET /api/nplusone/books/annotated/` | `.select_related("author").annotate(Count, Avg)` | **1** |

With the seed data (40 books) the naive endpoint runs **81 queries**; the
optimized one runs **2**.

## Why each fix works

- **`select_related("author")`** follows a *forward* FK (or one-to-one) with a
  SQL `JOIN`, so the author arrives in the same row as the book — zero extra
  queries. Use it for to-one relations.
- **`prefetch_related("reviews")`** handles *reverse* FKs and many-to-many. It
  runs **one** additional query (`... WHERE book_id IN (...)`) and stitches the
  results together in Python, caching them on each instance. `list(obj.reviews.all())`
  then reads the cache instead of hitting the database.
  - Subtlety in the code: the serializer uses `len(list(obj.reviews.all()))`,
    **not** `obj.reviews.count()`. `.count()` issues its own `SELECT COUNT(*)`
    every time and bypasses the prefetch cache — a common way to "optimize" and
    still ship an N+1.
- **`.annotate(Count("reviews"), Avg("reviews__rating"))`** pushes the
  aggregation into the database. When you only need totals (not the individual
  reviews) this is the cheapest option of all: a single `GROUP BY` query, and no
  review rows are ever shipped to Python.

## How it's proven

`tests/test_queries.py` pins the counts with `assertNumQueries`, so a
regression (someone drops the `prefetch_related`) fails the build:

```python
with self.assertNumQueries(1 + 2 * N_BOOKS):   # naive
    self.client.get(reverse("nplusone:books-naive"))

with self.assertNumQueries(2):                  # optimized
    self.client.get(reverse("nplusone:books-optimized"))

with self.assertNumQueries(1):                  # annotated
    self.client.get(reverse("nplusone:books-annotated"))
```

A fourth test asserts all three endpoints return byte-for-byte the same payload —
the whole point being that you get the same data for a fraction of the queries.

## Spotting it in the wild

- `django.db.backends` logging at `DEBUG` (wired up in settings) prints every
  query.
- `assertNumQueries` in tests, or `CaptureQueriesContext`.
- `django-debug-toolbar` in a browser.
- The tell: query count grows when the number of rows grows.
