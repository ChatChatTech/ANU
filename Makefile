.PHONY: help up up-core up-full up-obs down logs ps build rebuild fresh \
        api-shell db-shell redis-shell anet-shell migrate revision lint typecheck test

COMPOSE ?= docker compose
PROFILE ?= full

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	  awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ─── Lifecycle ───────────────────────────────────────────────────────────

up: ## Start the full stack (detached)
	$(COMPOSE) --profile $(PROFILE) up -d

up-core: ## Start minimal core (postgres + redis + minio + api + mcp)
	$(COMPOSE) --profile core up -d

up-full: ## Start everything including anet + worker + web + mailhog
	$(COMPOSE) --profile full up -d

up-obs: ## Start with observability stack (otel-collector + grafana)
	$(COMPOSE) --profile obs up -d

down: ## Stop everything (keeps volumes)
	$(COMPOSE) down

fresh: ## Stop AND wipe volumes (destroys data!)
	$(COMPOSE) down -v

logs: ## Tail all logs
	$(COMPOSE) logs -f

ps: ## Show running services
	$(COMPOSE) ps

build: ## Build all images
	$(COMPOSE) build

rebuild: ## Force a clean rebuild
	$(COMPOSE) build --no-cache

# ─── Shells ──────────────────────────────────────────────────────────────

api-shell: ## Shell into the api container
	$(COMPOSE) exec api /bin/bash

db-shell: ## psql into postgres
	$(COMPOSE) exec postgres psql -U anu -d anu

redis-shell: ## redis-cli into redis
	$(COMPOSE) exec redis redis-cli

anet-shell: ## Shell into the anet daemon container
	$(COMPOSE) exec anet-daemon /bin/bash

# ─── DB ──────────────────────────────────────────────────────────────────

migrate: ## Run pending Alembic migrations
	$(COMPOSE) exec api alembic upgrade head

revision: ## Autogenerate a new Alembic revision (M=...)
	$(COMPOSE) exec api alembic revision --autogenerate -m "$(M)"

seed: ## Seed a tiny demo catalog
	$(COMPOSE) exec api python /opt/anu/scripts/seed_data.py

# ─── Dev quality ─────────────────────────────────────────────────────────

lint: ## Ruff lint inside the api container
	$(COMPOSE) exec api ruff check anu

typecheck: ## MyPy strict inside the api container
	$(COMPOSE) exec api mypy anu

test: ## Run API tests
	$(COMPOSE) exec api pytest

# ─── Convenience ─────────────────────────────────────────────────────────

env: ## Copy .env.example -> .env if missing
	@if [ ! -f .env ]; then cp .env.example .env && echo "Created .env — please fill in secrets"; \
	 else echo ".env already exists"; fi

config: ## Print resolved docker-compose config
	$(COMPOSE) config
