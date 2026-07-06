# Django Backend Lab

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-3.16-A30000)
![Postgres](https://img.shields.io/badge/Postgres-17-4169E1?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

Four backend concepts I care about, each implemented as a small, **runnable**
Django REST Framework endpoint with seed data, a focused write-up, and tests
that *prove* the claim rather than assert it in prose.

| # | Concept | What it shows | Proof |
|---|---|---|---|
| 1 | [**The N+1 query problem**](apps/nplusone/) | ORM query optimization: `select_related`, `prefetch_related`, and `annotate` | `assertNumQueries` pins `1 + 2N` → `2` → `1` |
| 2 | [**Dijkstra & A\***](apps/routing/) | Shortest path on a map graph; why A\* is the one map apps use | A\* returns Dijkstra's optimal cost while expanding fewer nodes |
| 3 | [**A\* search**](apps/routing/) | Admissible/consistent heuristics; A\* with `h=0` *is* Dijkstra | Equivalence pinned in tests |
| 4 | [**Geohashing**](apps/geo/) | Prefix-based proximity search on a plain B-tree index — no PostGIS | Prefix search == brute-force haversine over 80 points |

Each app folder has its own README with the details. Start at `/api/` — the API
root lists every endpoint.

## Tech stack

Latest Django 6 / DRF 3.16 on Python 3.13, Postgres 17 via `psycopg` 3,
configured with `django-environ`, linted and formatted with `ruff`. The layout
mirrors my other services (a `config` project package with a settings split,
local apps under `apps/`, split `requirements/`, Docker Compose, GitHub Actions
CI) but trims the infra that these demos don't need — no Celery, S3, JWT or
allauth — so the algorithms stay front and centre.

## Quick start

### Docker (recommended — Postgres and the app both in containers)

Everything runs in containers; all you need installed is Docker.

```bash
docker compose -f local.yml up --build
```

This builds the image, starts **Postgres**, waits for it to be healthy, then
runs migrations, seeds all three demos, and serves the API at
http://localhost:8000/api/. Database data persists in the `local_postgres_data`
volume between runs.

Everyday commands:

```bash
docker compose -f local.yml up --build          # start (foreground)
docker compose -f local.yml up -d               # start (detached)
docker compose -f local.yml logs -f django      # tail the app logs
docker compose -f local.yml down                # stop the stack
docker compose -f local.yml down -v             # stop and wipe the DB volume

# run any manage.py command inside the app container:
docker compose -f local.yml run --rm django python manage.py createsuperuser
docker compose -f local.yml run --rm django python manage.py test
```

Configuration lives in `.envs/.local/` (throwaway dev values, safe to commit for
a demo). The app reaches Postgres over the Compose network via `DATABASE_URL`
(`...@postgres:5432/...`, where `postgres` is the service name).

### Without Docker (local Python)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/local.txt

# Point DATABASE_URL at any Postgres, or use SQLite for zero setup:
export DATABASE_URL=postgres://lab:lab@localhost:5432/backend_lab
# export DATABASE_URL=sqlite:///db.sqlite3

python manage.py migrate
python manage.py seed_nplusone && python manage.py seed_routing && python manage.py seed_geo
python manage.py runserver
```

The database is chosen entirely by `DATABASE_URL` (parsed by `django-environ`),
so the same code runs on Postgres or SQLite without edits.

## API map

```
GET /api/                                   # self-documenting index of everything

GET /api/nplusone/books/naive/              # 1 + 2N queries
GET /api/nplusone/books/optimized/          # 2 queries, identical output
GET /api/nplusone/books/annotated/          # 1 query (aggregates in the DB)

GET /api/routing/nodes/                      # list graph nodes (find ids)
GET /api/routing/dijkstra/?source=1&target=36
GET /api/routing/astar/?source=1&target=36   # same path, fewer nodes expanded

GET /api/geo/places/
GET /api/geo/encode/?lat=40.4168&lng=-3.7038&precision=7
GET /api/geo/nearby/?lat=40.4168&lng=-3.7038&radius_m=1500
```

## Tests & linting

The tests are the point of the repo — they demonstrate each concept is real:

```bash
python manage.py test        # full suite
ruff check . && ruff format --check .
```

CI (`.github/workflows/ci.yml`) runs both against a real Postgres service on
every push.

## Project structure

```
django-backend-lab/
├── config/                  # project package
│   ├── settings/            # settings split: settings.py (base) + local + production
│   ├── urls.py              # routes /api/ to each app, redirects / -> /api/
│   └── wsgi.py / asgi.py
├── apps/
│   ├── core/                # API index + health check
│   ├── nplusone/            # the N+1 problem and three fixes
│   ├── routing/             # Dijkstra & A* over a graph (algorithms.py is pure Python)
│   └── geo/                 # geohashing proximity search (algorithms.py is pure Python)
├── requirements/            # base / local / production
├── compose/local/django/    # Dockerfile + start script
├── local.yml                # docker compose (web + postgres)
├── .github/workflows/ci.yml # lint + tests on Postgres
└── pyproject.toml           # ruff config
```

Each `apps/*/algorithms.py` deliberately imports **no Django** — the algorithms
are plain Python, unit-tested in isolation, and the views just load data from the
ORM and hand it over.

## License

MIT — see [LICENSE](LICENSE).
