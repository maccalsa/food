.PHONY: install test lint type-check format clean docker-build docker-up docker-down extract-data run help

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install dependencies via Poetry
	poetry install

install-pre-commit: ## Install pre-commit hooks
	poetry run pre-commit install

test: ## Run tests with coverage
	poetry run pytest

test-watch: ## Run tests in watch mode
	poetry run pytest-watch

lint: ## Run all linting tools (ruff)
	poetry run ruff check app tests scripts

lint-fix: ## Run ruff with auto-fix
	poetry run ruff check --fix app tests scripts

type-check: ## Run mypy type checking
	poetry run mypy app scripts

format: ## Format code with black
	poetry run black app tests scripts

format-check: ## Check code formatting without making changes
	poetry run black --check app tests scripts

check-all: lint type-check format-check test ## Run all checks (lint, type-check, format-check, test)

clean: ## Clean cache files
	find . -type d -name "__pycache__" -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} +
	find . -type d -name ".pytest_cache" -exec rm -r {} +
	find . -type d -name ".mypy_cache" -exec rm -r {} +
	find . -type d -name ".ruff_cache" -exec rm -r {} +
	rm -rf htmlcov .coverage coverage.xml

docker-build: ## Build Docker image
	docker-compose build

docker-up: ## Start services with docker-compose
	docker-compose up -d

docker-down: ## Stop services
	docker-compose down

docker-logs: ## View docker logs
	docker-compose logs -f

extract-data: ## Run data extraction script (parse + insert)
	poetry run python scripts/extract_cofid_data.py

parse-only: ## Parse Excel and save to JSON (no database insertion)
	poetry run python scripts/extract_cofid_data.py --parse-only

load-json: ## Load from JSON and insert into database
	@if [ -z "$(JSON)" ]; then \
		echo "Error: JSON file path required. Usage: make load-json JSON=path/to/file.json"; \
		exit 1; \
	fi
	poetry run python scripts/extract_cofid_data.py --load-json $(JSON)

run: ## Run development server
	poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-prod: ## Run production server
	poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000

db-init: ## Initialize database
	poetry run python scripts/init_db.py

