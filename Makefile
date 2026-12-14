# FindMyB developer commands. Run `make help` for the list.
SHELL := /bin/bash
COMPOSE := docker compose
BACKEND_RUN := $(COMPOSE) run --rm --no-deps api
AREA ?= Connaught Place, Delhi

.DEFAULT_GOAL := help
.PHONY: help env up down logs ps migrate health seed crawl-bootstrap crawl-refresh \
        test test-unit test-e2e lint typecheck fmt check web-check

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

env: ## Create .env from .env.example if missing
	@test -f .env || (cp .env.example .env && echo "created .env from .env.example")

up: env ## Build and start the whole stack in the background
	$(COMPOSE) up -d --build

down: ## Stop the stack (keeps data volumes)
	$(COMPOSE) down

logs: ## Tail logs from all services
	$(COMPOSE) logs -f --tail=100

ps: ## Show service status
	$(COMPOSE) ps

migrate: ## Apply database migrations
	$(BACKEND_RUN) alembic upgrade head

health: ## Check every backing service
	$(COMPOSE) exec api findmyb health

seed: ## Load the ~500-business demo dataset
	$(COMPOSE) exec api findmyb seed

crawl-bootstrap: ## Bootstrap-crawl an area: make crawl-bootstrap AREA="Connaught Place, Delhi"
	$(COMPOSE) exec api findmyb crawl-bootstrap --area "$(AREA)"

crawl-refresh: ## Run the incremental refresh and print the diff report
	$(COMPOSE) exec api findmyb crawl-refresh

# --- Quality gates (run on the host; backend uses uv, web uses pnpm) ---------------

test: test-unit test-e2e ## Run all backend tests

test-unit: ## Backend unit tests
	cd backend && uv run pytest -q -m "not e2e"

test-e2e: ## Backend end-to-end tests (needs `make up`)
	cd backend && uv run pytest -q -m e2e

lint: ## Ruff + ESLint
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd web && pnpm lint

typecheck: ## mypy --strict + tsc --noEmit
	cd backend && uv run mypy
	cd web && pnpm typecheck

fmt: ## Auto-format backend code
	cd backend && uv run ruff check --fix . && uv run ruff format .

check: lint typecheck test ## Everything CI would run
