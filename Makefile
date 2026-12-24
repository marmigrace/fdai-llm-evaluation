SHELL := /bin/bash
.PHONY: bootstrap lint typecheck test test-integration eval up down build security-scan
bootstrap:
	uv sync --all-extras
lint:
	uv run ruff check .
typecheck:
	uv run mypy src
test:
	uv run pytest tests/unit tests/contract
test-integration:
	uv run pytest tests/integration
eval:
	uv run fdai-eval validate-dataset datasets/synthetic/manifest.json
up:
	docker compose up --build
down:
	docker compose down --remove-orphans
build:
	docker build -t fdai-llm-evaluation:local .
security-scan:
	uv run pip-audit