# v0.1 Foundation + first agent: plan

Spec: [spec.md](spec.md). Acceptance: [acceptance.md](acceptance.md).

Re-planned on 2026-12-04 into the five weeks of the README roadmap. Task IDs are stable: tasks of
the first plan keep their ID (their text is updated where the re-scope changed them), new tasks
start at T-25. Phases 1 to 5 are blocked until the spec is approved again.

### Phase 0: Repository foundation
- Verify: `make check` green; pre-commit passes on all files; CI green on first push
- Rollback: `git revert` the phase's commits; nothing outside the repo is touched
- [x] T-1 Init repo, license, `.gitignore` with reference material, data and credentials (R-1): 0a1ec3c
- [x] T-2 uv project, ruff, mypy strict, pytest, Makefile, pre-commit, confidential-terms guard (R-1): 2d88052
- [x] T-3 CI quality job, actions pinned by SHA (R-9): c74b655
- [x] T-4 Claude Code permissions and hooks (guard on git bypass, format on edit): c74b655
- [x] T-5 CLAUDE.md (R-10)
- [x] T-6 ADR-001 and ADR-002 (R-10): 4ba88ff
- [x] T-7 Skills and subagents rewritten as generic, Olist-based playbooks: 0ba0930
- [x] T-8 README v1 (R-10): ecdf7f6 (stale: superseded by T-9b)
- [x] T-9 This spec, plan and acceptance: 273e316 (stale: superseded by T-9b)
- [x] T-9a ADR-003 to ADR-006 and the business case template (R-10): branch `docs/roadmap-business-layer`
- [x] T-9b README v2, CLAUDE.md layout, this re-scoped spec, week-1 dependencies (R-10): branch `docs/roadmap-business-layer`

### Phase 1 (week 1): Data, ingestion and the lakehouse on DuckDB
- Verify: `make data` exits 0; `uv run python -m ingestion --snapshot` loads the nine tables;
  `uv run dbt build --project-dir dbt_project` reports zero errors; `uv run pytest tests/ingestion
  tests/dbt tests/reconciliation` green (AC-2, AC-5, AC-11, AC-12)
- Rollback: `git revert` the week's commits; `rm -rf data/raw data/warehouse.duckdb data/dlt`
  (everything rebuilds from the download)
- [ ] T-10 Choose downloader with justification; implement `make data` with license verification (R-2)
- [ ] T-11 DATA_LICENSE.md: license, attribution, non-commercial and share-alike implications (R-10)
- [ ] T-25 dlt pipeline in `ingestion/`: one landing folder → `raw_olist`, schema contract of ADR-004, state under `data/`; snapshot mode loads the full dataset as one batch (R-11, R-6)
- [ ] T-16 dbt project, `local` profile, dlt raw tables declared as sources (R-5) *(was: dispatched `read_landing` macro, replaced by ADR-004)*
- [ ] T-17 Bronze models, idempotent per batch, plus the idempotency test (R-5, R-6)
- [ ] T-18 Silver models with contracts and tests (R-5)
- [ ] T-19 Gold star schema with contracts, tests, grain and PII meta (R-5); run `dbt-design-gate` per model
- [ ] T-26 KPI fact with additive components; `dbt-design-gate` before SQL; independent KPI function over CSVs for reconciliation (R-13)
- [ ] T-27 Update skill `dbt-conventions` (Bronze section, layer table) for Bronze reading dlt sources, in the same commit as the first Bronze model (R-7, ADR-004)

### Phase 2 (week 2): Simulator, chaos, orchestration and architecture rules
- Verify: `uv run pytest tests/simulator tests/orchestration tests/architecture` green, including
  byte-identical simulator output for a fixed seed; `uv run dagster asset materialize -m
  orchestration.definitions --select '*' --partition <day>` succeeds for a clean day and fails at
  the expected check for each chaos day (AC-3, AC-4, AC-6, AC-7)
- Rollback: `git revert`; `rm -rf data/landing data/ground_truth data/warehouse.duckdb data/dlt`
- [ ] T-12 Hand-written CSV fixtures with the Olist schema (design note *Test data*)
- [ ] T-13 Day-by-day replay into landing with start date, days and seed (R-3)
- [ ] T-14 Chaos scenarios, clean twins and `chaos_manifest.json` with detection and affected KPIs (R-3, R-4)
- [ ] T-28 Dagster definitions: dlt and dbt assets partitioned by day, daily schedule, run concurrency of one; definitions-load test; `dagster-webserver` in the dev group (R-12, R-9)
- [ ] T-20 Rules C1–C8 over `manifest.json`, known-findings registry with strict xfail (R-7)
- [ ] T-21 Pre-commit hook: `dbt parse` + architecture rules, no database needed (R-7)
- [ ] T-15 Measure and set the `make demo` window (open question)

### Phase 3 (week 3): Baseline and the Quality agent's detection and root cause
- Verify: `uv run pytest tests/evals tests/agents` green with a fake `ModelClient` (no network);
  `make baseline` writes a detection report whose scenarios match the chaos manifest (AC-4,
  AC-15, AC-16, AC-17)
- Rollback: `git revert`; `rm -rf data/traces data/reports`; no warehouse change (the agent's
  tools are read-only in this phase)
- [ ] T-29 Baseline detector: deterministic checks per batch, versioned rule table to root-cause class, detection report schema (R-14)
- [ ] T-30 `agents/core/`: `ModelClient` protocol and Anthropic adapter, tool registry with Pydantic I/O and path scoping, loop with stop conditions, budget and price table; `anthropic` added with its one-line justification (R-15, R-16, ADR-002)
- [ ] T-31 OpenTelemetry tracing to `data/traces/<run_id>.jsonl`, GenAI conventions pinned, `adp.*` attributes; OTLP exporter only when the standard variables are set (R-16, ADR-005)
- [ ] T-32 Quality agent: read checks and dlt load info, walk dbt lineage, classify root cause, write the detection report (R-15)

### Phase 4 (week 4): KPI impact, quarantine, PR and eval
- Verify: `make eval RUNS=3` writes `evals/results/quality_v0_1_<timestamp>.json` with per-run and
  aggregate metrics for agent and baseline; `uv run pytest tests/evals tests/agents` green (AC-13,
  AC-14, AC-18)
- Rollback: `git revert`; delete the agent's local `agent/quality/*` branches; un-quarantine with
  `make unquarantine BATCH=<day>`
- [ ] T-33 KPI-impact tool: KPI with and without the batch, from the warehouse; scored against the clean twin (R-15, R-4)
- [ ] T-34 Quarantine tool (batch excluded from Silver onwards, reversible) and PR preparation: local branch `agent/quality/<batch>` plus PR description with evidence (R-15)
- [ ] T-35 Eval harness: N runs of baseline and agent, scoring against the manifest and ground truth, mean and standard deviation, cost and latency, results JSON (R-17)

### Phase 5 (week 5): Demo, business layer and release
- Verify: `make demo` from a fresh clone, timed (AC-1, AC-19); ledger generator test refuses an
  assumption without a source (AC-20); one-pager consistency check green (AC-21); fresh-context
  review of README (AC-9); CI dbt job green with the secret (AC-8); confidential-terms hook
  over all files (AC-10)
- Rollback: `git revert`; generated ledger and drafts live under `data/` and are deleted; a
  published one-pager is reverted like any commit
- [ ] T-36 `evals/assumptions.yaml` with sources for both assumptions; ROI ledger generator, measured vs. estimated lines (R-18)
- [ ] T-37 One-pager template, generator, consistency check against ledger and eval results, front matter for the human review (R-19)
- [ ] T-22 `make demo` with the detection report per scenario, the agent's conclusions and the ledger; baseline-only path without an API key (R-8)
- [ ] T-23 CI job `dbt build` on real Olist, cached by dataset version, skipped without secret (R-9)
- [ ] T-24 README quickstart updated with the real commands and timings; devlog entry with the eval numbers
