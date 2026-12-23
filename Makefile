# Developer entry points. Every target runs through uv, so tool versions come from uv.lock.
.PHONY: data snapshot parse warehouse reconcile demo demo-full catalog

demo: ## Run invented data through Dagster without credentials
	$(UV) run python -m orchestration demo

demo-full: ## Run Olist in data/full via Dagster
	$(UV) run python -m orchestration full

catalog: ## Generate a standalone local lineage explorer
	$(UV) run dbt docs generate --static --project-dir dbt_project --profiles-dir dbt_project

warehouse: ## Build the local warehouse and run dbt tests
	$(UV) run dbt build --project-dir dbt_project --profiles-dir dbt_project

reconcile: ## Check a daily WORKSPACE, or the original snapshot when omitted
ifneq ($(filter environment command line,$(origin WORKSPACE)),)
	$(UV) run python -m orchestration reconcile --root "$(WORKSPACE)"
else
	$(UV) run python -m devtools.reconcile
endif

.DEFAULT_GOAL := help
UV ?= uv

.PHONY: inject-incident investigate recover recovery-demo
recovery-demo: SCENARIO = duplicates
SCENARIO ?= clean
START ?= 2018-01-01
DAYS ?= 3
SEED ?= 42
WORKSPACE ?= data/simulations/$(SCENARIO)

ENGINE ?= cli

recovery-demo: ## Run a full rehearsal with invented data or an explicit Olist SOURCE
	$(UV) run python -m devtools.recovery_check --workspace "$(WORKSPACE)" --scenario "$(SCENARIO)" --start "$(START)" --engine "$(ENGINE)" $(if $(SOURCE),--source "$(SOURCE)")

recover: ## Replay a full corrected partition with explicit START and CORRECTION
	$(if $(filter environment command line,$(origin START)),,$(error Set START to the corrected purchase day))
	$(if $(CORRECTION),,$(error Set CORRECTION to a complete source directory))
	$(UV) run python -m orchestration recover --root "$(WORKSPACE)" --start "$(START)" --correction "$(CORRECTION)" --engine "$(ENGINE)"

investigate: ## Show sanitized evidence and rules for the last blocked daily run
	$(UV) run python -m orchestration investigate --root "$(WORKSPACE)"

inject-incident: ## Generate an isolated daily replay (offline unless SOURCE is set)
	$(UV) run python -m simulator --workspace "$(WORKSPACE)" --start "$(START)" --days "$(DAYS)" --seed "$(SEED)" --scenario "$(SCENARIO)" $(if $(SOURCE),--source "$(SOURCE)") $(if $(INCIDENT_DAY),--incident-day "$(INCIDENT_DAY)")

.PHONY: help setup lint format typecheck test check clean

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ## Install Python 3.12 + locked dependencies and the git hooks
	$(UV) sync --locked
	$(UV) run pre-commit install
	$(MAKE) parse

data: ## Download and validate the Olist CSVs
	$(UV) run python -m ingestion.download

snapshot: ## Load data/raw into DuckDB
	$(UV) run python -m ingestion

parse: ## Validate the local dbt project
	$(UV) run dbt parse --project-dir dbt_project --profiles-dir dbt_project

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

.PHONY: eval
RUNS ?= 3
MODE ?= offline
eval: ## Paired investigation rehearsal, offline by default
	$(UV) run python -m evals.campaign --mode $(MODE) --runs $(RUNS)
