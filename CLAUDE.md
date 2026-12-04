# CLAUDE.md

Instructions for Claude Code and for the agents in `agents/` when working in this repository.
Humans: the same rules apply to you; [README.md](README.md) is the better starting point.

## What this is

An autonomous, governed data platform on the public Olist e-commerce dataset, where AI agents
build, test, document, monitor and repair the pipelines, and every agent is measured against a
non-LLM baseline and reports its business value. Decisions: architecture
[ADR-001](docs/adr/001-architecture-and-execution-targets.md), agent runtime
[ADR-002](docs/adr/002-agent-runtime.md), orchestration
[ADR-003](docs/adr/003-orchestration-with-dagster.md), ingestion
[ADR-004](docs/adr/004-ingestion-with-dlt.md), agent traces
[ADR-005](docs/adr/005-agent-traces-with-opentelemetry.md), business layer
[ADR-006](docs/adr/006-business-layer.md).

## Non-negotiables

1. **Spec before code.** Any non-trivial change starts as `specs/<YYYY-MM-DD>_<slug>/` (spec, plan,
   acceptance) and follows its state machine. Only a human approves a spec unless an autonomy
   policy says otherwise. An agent's spec opens with its business case. Skill:
   `spec-driven-workflow`.
2. **Never write to `main` as an agent.** Agent output is a branch and a pull request with
   evidence. Pushing, creating repos, merging and releasing always need a human. Skill:
   `pull-request`.
3. **Never bypass the gates.** No `--no-verify`, no skipped tests, no editing an expected value to
   match an output. If a rule is wrong, change the rule in its own reviewed commit.
4. **Deterministic gates decide, LLM judges advise.** `dbt build`, contracts, tests, architecture
   tests and chaos-manifest ground truth are pass/fail. LLM judgment never gates CI on its own.
5. **No data in git.** Raw, landing and derived data, DuckDB files and credentials stay out. The
   dataset is downloaded by `make data`; credentials come from environment variables.
6. **Public and neutral.** Only public data (Olist) and generic patterns. No employer, client,
   consultancy or brand names, no internal details. A local pre-commit hook enforces a denylist.
7. **No new dependency without a one-line justification** in the PR, or an ADR for runtime
   dependencies. Skill: `architecture-decision`.
8. **Verify, don't assume.** Check current versions and APIs before relying on them; report
   verifications as executed, pending or not applicable, never "should work".

## Commands

```bash
make setup      # Python 3.12 + locked dependencies + git hooks
make check      # lint + typecheck + tests (what CI runs)
make format     # auto-fix and format
make help       # everything else
```

Run a single test with `uv run pytest tests/test_x.py::test_name`. Data, simulation and dbt
targets arrive with the v0.1 pipeline work.

## Layout

| Path | Contents | Since |
|---|---|---|
| `simulator/` | Day-by-day Olist replay into landing, chaos injection, `chaos_manifest.json` | v0.1 |
| `ingestion/` | dlt pipelines from landing into the warehouse; target selection (`local` DuckDB, later `databricks`) | v0.1 |
| `orchestration/` | Dagster definitions: dlt and dbt assets, schedules, later sensors | v0.1 |
| `dbt_project/` | Bronze, Silver, Gold models, tests, contracts, later metrics | v0.1 |
| `devtools/` | Repository tooling: pre-commit and Claude Code hooks | v0.1 |
| `tests/` | Unit tests, and `tests/architecture/` rules over the dbt manifest | v0.1 |
| `specs/` | Spec-driven change records | v0.1 |
| `docs/adr/` | Architecture decision records | v0.1 |
| `agents/`, `evals/` | Agent runtime and agents (OpenTelemetry traces); eval harness, versioned business assumptions, ROI ledger | v0.1 |
| `docs/reports/` | Executive one-pagers, published after human review | v0.1 |
| `dashboards/`, `observability/` | Evidence sites; optional Langfuse viewer setup | v0.2 |
| `mcp_server/`, `genai/` | Analyst MCP server, LLM enrichment of reviews | v0.3, v0.7 |

Folders appear in the release that fills them; there are no placeholder packages.

## Code conventions

- **Python:** 3.12, fully typed (`mypy --strict`), Google-style docstrings on public functions,
  `pathlib` over `os.path`, no notebooks in the core path, no dead code. Tests next to the behavior
  they protect, named after it.
- **dbt:** layers, naming, contracts, YAML and PII tags as in skill `dbt-conventions`. Design
  checks before SQL with `dbt-design-gate`; data checks after the build with `data-reconciliation`.
- **Commits:** small, Conventional Commits, English, body explains why.
- **Language:** everything in the repository is in English.

## Skills are the agents' playbooks

The skills in `.claude/skills/` are used twice: by people working here in Claude Code, and as
building blocks of the platform's agents. The Builder agent generates models from
`dbt-conventions` and runs `dbt-design-gate` before writing SQL; the Quality agent's non-LLM
baseline is `data-reconciliation`; the orchestrator's reviewers and the eval judges share the
`isolated-review` findings contract. Change a skill and you change an agent's behavior, so skill
changes go through review and evals like code.

| Skill | Use it to |
|---|---|
| `spec-driven-workflow` | write or update spec / plan / acceptance and move their state |
| `dimensional-modeling` | design or review the Gold star schema, grain first |
| `dbt-design-gate` | check a model's design before writing its SQL |
| `dbt-conventions` | write or review dbt models; the pre-commit checklist |
| `data-reconciliation` | prove the data is right after a build; write acceptance cases |
| `isolated-review` | review a spec, plan or ADR with fresh-context reviewers |
| `pull-request` | commit and open a PR with real evidence |
| `architecture-decision` | record a decision or evaluate a new dependency |
| `devlog` | append a factual entry to the public build journal in `docs/devlog/` |

Subagents: `data-architect` (dimensional design during planning) and `isolated-reviewer`
(launched only by `isolated-review`).

## Definition of done

The spec's acceptance criteria are checked with evidence, `make check` is green, new behavior has
tests, decisions are in an ADR or the PR description, the README reflects anything a newcomer
would need, and the session or PR has its devlog entry.
