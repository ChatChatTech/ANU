# ANU API

FastAPI 0.115 + Granian + SQLAlchemy 2.0 + Pydantic V2.

## Local dev

```bash
cd apps/api
uv sync                                 # install deps
uv run alembic revision --autogenerate -m "initial"  # first migration
uv run alembic upgrade head
uv run granian --interface asgi --reload anu.main:app
```

## Inside docker compose

The `api` service mounts `apps/api/` for hot-reload (Phase 0). On boot it runs
`alembic upgrade head` before launching Granian.

## Layout

```
anu/
  config.py      — env-driven settings
  db.py          — async engine + session helpers + Base
  main.py        — FastAPI app factory + router wiring
  models/        — ORM models (split per domain)
  routers/       — HTTP endpoints
  schemas/       — Pydantic request/response
  services/      — Business logic (Phase 1+)
alembic/         — Migrations
```
