.PHONY: help up down build build-frontend build-containers migrate test lint backend worker frontend logs clean pull-model

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Docker ───────────────────────────────────────────

up: ## Start all services
	docker compose up -d

down: ## Stop all services
	docker compose down

build: build-frontend build-containers ## Build principal (frontend + containers)

build-frontend: ## Validate and build frontend locally
	cd frontend && npm ci && npm run lint && npm run build

build-containers: ## Build all containers
	docker compose build

logs: ## Show logs (follow)
	docker compose logs -f

clean: ## Remove containers, volumes and images
	docker compose down -v --rmi local

# ── Database ─────────────────────────────────────────

migrate: ## Run Alembic migrations
	docker compose exec backend alembic upgrade head

migrate-gen: ## Auto-generate a migration (usage: make migrate-gen msg="add users")
	docker compose exec backend alembic revision --autogenerate -m "$(msg)"

migrate-down: ## Downgrade one migration
	docker compose exec backend alembic downgrade -1

# ── Backend ──────────────────────────────────────────

backend: ## Run backend locally (dev)
	cd backend && uvicorn app.main:app --reload --port 8000

worker: ## Run Celery worker locally
	cd backend && celery -A app.workers.celery_app worker --loglevel=info --queues=default,ai --concurrency=2

# ── Frontend ─────────────────────────────────────────

frontend: ## Run frontend dev server
	cd frontend && npm run dev

# ── Testing ──────────────────────────────────────────

test: ## Run backend tests
	cd backend && python -m pytest -v

test-cov: ## Run tests with coverage
	cd backend && python -m pytest --cov=app --cov-report=html -v

# ── Code Quality ─────────────────────────────────────

lint: ## Lint backend code
	cd backend && python -m ruff check app tests

format: ## Format backend code
	cd backend && python -m ruff format app tests

# ── Ollama ───────────────────────────────────────────

pull-model: ## Pull the Ollama model
	docker compose exec ollama ollama pull llama3.2:3b
