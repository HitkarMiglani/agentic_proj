.PHONY: install up format-check lint types unit integration e2e scans gate

install:
	uv sync && npm --prefix apps/web ci

up:
	docker compose -f infra/docker-compose.yml up -d

format-check:
	uv run ruff format --check . && npm --prefix apps/web run format:check

lint:
	uv run ruff check . && uv run lint-imports && npm --prefix apps/web run lint

types:
	uv run mypy --strict engine apps/api && npm --prefix apps/web run typecheck

unit:
	uv run pytest tests/unit -q

integration:
	uv run pytest tests/integration -q

e2e:
	npm --prefix apps/web run test:e2e

scans:
	gitleaks detect --no-banner && uv run pip-audit && npm --prefix apps/web audit --omit=dev

gate: format-check lint types unit integration scans
	@echo "Gate passed."
