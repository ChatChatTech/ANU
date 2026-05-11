# ANU API — FastAPI + Granian
# Multi-stage: builder installs deps with uv; runtime is slim.

FROM python:3.12-slim-bookworm AS builder

ARG UV_VERSION=0.5.11
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && curl -LsSf "https://astral.sh/uv/${UV_VERSION}/install.sh" | sh \
    && mv /root/.local/bin/uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev || \
    uv sync --no-install-project --no-dev

COPY . /app
# Bring install.sh in from the repo root via docker-compose `additional_contexts`.
COPY --from=repo-root install.sh /app/install.sh
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev || uv sync --no-dev

# ─────────────────────────────────────────────────────────────────────────
FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r anu --gid 1000 \
    && useradd -r -g anu --uid 1000 --create-home anu

WORKDIR /app
COPY --from=builder --chown=anu:anu /app /app

USER anu
EXPOSE 8000

# Granian — Rust ASGI server. Falls back to uvicorn if granian unavailable.
CMD ["sh", "-c", "alembic upgrade head && exec granian --interface asgi --host 0.0.0.0 --port 8000 --workers ${WORKERS:-1} --reload-paths /app/anu anu.main:app"]
