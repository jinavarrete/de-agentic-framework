# Developer entry points. Every target runs through uv, so tool versions come from uv.lock.
# Targets for data, simulation and the dbt pipeline are added with v0.1's pipeline work.

.DEFAULT_GOAL := help
UV ?= uv

.PHONY: help setup lint format typecheck test check clean

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ## Install Python 3.12 + locked dependencies and the git hooks
	$(UV) sync --locked
	$(UV) run pre-commit install

lint: ## Lint and verify formatting
	$(UV) run ruff check .
	$(UV) run ruff format --check .

format: ## Auto-fix lint findings and format the code
	$(UV) run ruff check --fix .
	$(UV) run ruff format .

typecheck: ## Static type checking (mypy --strict)
	$(UV) run mypy

test: ## Run the test suite
	$(UV) run pytest

check: lint typecheck test ## Everything CI runs on Python code

clean: ## Remove caches and build artifacts
	rm -rf .mypy_cache .pytest_cache .ruff_cache build dist
