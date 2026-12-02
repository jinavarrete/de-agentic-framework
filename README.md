# Agentic Data Platform

**An autonomous, governed data platform where AI agents do the data engineering, and you can
measure how well they do it.**

![Status](https://img.shields.io/badge/status-v0.1%20in%20progress-orange)
![Python](https://img.shields.io/badge/python-3.12-blue)
![dbt](https://img.shields.io/badge/dbt-DuckDB%20%7C%20Databricks-ff694b)
![License](https://img.shields.io/badge/license-Apache--2.0-green)

A realistic e-commerce data platform built on the public
[Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (100k orders, nine
related tables, real customer reviews in Portuguese). It runs like production: data lands every
day, schemas drift, keys go null, new sources appear. A team of AI agents builds the pipelines,
documents them, detects and repairs incidents, and answers business questions over governed data,
with humans approving through pull requests.

Every agent has an eval suite, a cost budget and a full audit trail, and is **compared against a
baseline that uses no LLM at all**.

## Why this matters

Language models can already write SQL. That is not the hard part of data engineering. The hard
parts are knowing the grain of a table before joining it, finding out at 6 a.m. *what* broke and
*why*, keeping one definition of revenue, never leaking a customer's address, and proving that
any of this works.

Most "agentic data" demos show one successful run on a clean dataset. This project treats agents
like any other production component: specified before they are built, gated by deterministic
checks, observed step by step, and measured against the boring alternative. If an agent does not
beat its baseline, the scoreboard says so.

## Three ideas this repo proves

| | Idea | What it looks like here |
|---|---|---|
| 1 | **AI for data** | Agents that spec, build, test, review and repair dbt pipelines, and open a PR with evidence instead of committing to `main`. |
| 2 | **Data for AI** | A semantic layer, a metadata catalog and PII guardrails that let agents and LLMs query data safely and get the same answer twice. |
| 3 | **Measured, not vibes** | A chaos simulator injects incidents with known ground truth; every agent is scored against it, against a non-LLM baseline, over repeated runs with variance reported. |

## Architecture

```mermaid
flowchart LR
    subgraph world["Production-like world"]
        olist[("Olist dataset")] --> sim["Simulator<br/>daily replay + chaos"]
        sim --> manifest[["chaos manifest<br/>ground truth"]]
    end

    subgraph lake["Governed lakehouse · dbt on DuckDB / Databricks"]
        landing["Landing"] --> bronze["Bronze"] --> silver["Silver"] --> gold["Gold<br/>star schema"]
        gold --> semantic["Semantic layer<br/>catalog · PII tags"]
    end

    subgraph agentic["Agents"]
        orch["Orchestrator<br/>spec → build → reviewers → approver"]
        quality["Quality agent"]
        builder["Builder agent"]
        docs["Docs agent"]
        analyst["Analyst MCP server"]
    end

    sim --> landing
    gold -. incidents .-> quality
    landing -. new source .-> builder
    semantic --> docs
    semantic --> analyst
    orch --> quality
    orch --> builder
    orch --> docs
    quality --> pr["Pull request<br/>human approval"]
    builder --> pr
    docs --> pr
    pr --> lake
    manifest --> evals["Evals vs non-LLM baseline<br/>accuracy · cost · variance"]
    agentic -. traces .-> evals
```

- **Simulator.** Replays Olist one business day at a time and injects labelled incidents: schema
  drift, null spikes, duplicates, late and out-of-order data, referential breaks, volume anomalies,
  and new sources. Deterministic with a seed.
- **Lakehouse.** One dbt project with two execution targets: DuckDB locally (fast, free, what CI
  runs) and Databricks Free Edition with Delta and Unity Catalog. Contracts, tests and PII tags on
  every Silver and Gold model. See [ADR-001](docs/adr/001-architecture-and-execution-targets.md).
- **Agents.** Claude models on a thin, model-agnostic runtime with typed tools, per-run budgets and
  JSON-lines traces. See [ADR-002](docs/adr/002-agent-runtime.md).
  - **Quality:** detects incidents, traces the root cause through lineage, proposes a fix or a
    quarantine.
  - **Builder:** turns a new source into staging-to-mart models, tests and docs.
  - **Docs:** writes semantic documentation for every column and metric.
  - **Analyst:** an MCP server that answers business questions through the semantic layer first,
    with PII guardrails.
  - **Orchestrator:** runs the spec → build → parallel review → approval loop, and escalates to a
    human when unsure.

## A day on the platform (target state)

1. **06:00.** The simulator lands yesterday's orders. In one batch, `customer_id` is 40% null.
2. **06:02.** `dbt build` runs. A contract holds, but a not-null test fails on one batch only.
3. **06:03.** The Quality agent reads the failure, walks lineage up to Bronze, classifies it as a
   source issue rather than a pipeline bug, quarantines the batch and opens a PR with an incident
   report.
4. **09:30.** A marketing-funnel source appears. The Builder agent writes a spec, generates the
   models, tests and docs, iterates until `dbt build` passes, and opens a PR.
5. **All day.** Analysts ask "what was GMV by state last month?" through the MCP server and get the
   SQL, the answer and a confidence. The eval harness scores every action above against the chaos
   manifest.

## How agents are measured

- **Baseline first.** Each agent is compared with a non-LLM approach: dbt tests plus statistical
  checks for Quality, templates and keyword matching for the Analyst. Losing results get published
  too.
- **Deterministic gates decide; LLM judges advise.** `dbt build`, contracts, tests and the chaos
  manifest give pass/fail. LLM judges are used only where no deterministic check exists, they read
  the full trace, and they never gate CI on their own.
- **Variance, not lucky runs.** Every eval runs 3–5 times; we report the mean and the per-case
  deviation, plus cost and latency.

| Agent | Headline metric | Baseline |
|---|---|---|
| Quality | Incident detection precision / recall, correct root cause % | dbt tests + statistical checks |
| Builder | Models passing `dbt build` within 3 attempts | — (target ≥ 70%) |
| Docs | Completeness %, accuracy on a human-labeled sample | dbt docs as generated |
| Analyst | Execution accuracy on 50+ golden questions, guardrail violations | Template / keyword SQL |

*Scoreboard: first numbers arrive with v0.2.*

## Roadmap

Each release ships with a short demo.

| Release | Scope | Done when | Status |
|---|---|---|---|
| **v0.1 Foundation** | Scaffold, CI, simulator with 3 chaos scenarios, Bronze/Silver/Gold on DuckDB | `make demo` runs end to end from a fresh clone in < 5 min | 🚧 in progress |
| **v0.2 Quality agent** | Full chaos catalog, detection + root cause + fix PRs, non-LLM baseline, Evidence dashboard and eval scoreboard | Precision/recall vs. baseline published with variance | planned |
| **v0.3 Builder agent** | New source → dbt models, tests, docs → PR | ≥ 70% of models pass `dbt build` within 3 attempts | planned |
| **v0.4 Analyst MCP** | Semantic-layer-first text-to-SQL, guardrails, golden set | Execution accuracy vs. baseline published | planned |
| **v0.5 Databricks** | Same dbt project on Databricks Free Edition; Analyst vs. Genie benchmark | One command deploys and runs; benchmark published | planned |
| **v0.6 Docs agent** | Semantic docs for 100% of Gold, PII tags, catalog publishing | Completeness ≥ 95%, accuracy on labeled sample | planned |
| **v0.7 GenAI reviews** | Classify Portuguese review texts; LLM vs. cheap baseline | Cost/quality trade-off published | planned |
| **v1.0 Factory loop** | Orchestrator with parallel reviewers, approver, autonomy levels, observability views | Full autonomous day-cycle demo | planned |

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and `make`.

```bash
git clone <this repo> && cd agentic-data-platform
make setup      # Python 3.12, locked dependencies, git hooks
make check      # lint, strict typing, tests
```

The end-to-end demo (`make data`, `make demo`) lands with the rest of v0.1. You will need a free
Kaggle account to download the dataset.

## How this repo is built

- **Spec-driven.** Every change starts as a spec, a plan with a verification command and a
  rollback per phase, and acceptance criteria whose expected values never come from the system
  under test. See [`specs/`](specs/).
- **Skills as playbooks.** The [Claude Code skills](.claude/skills/) used to build this repo (dbt
  conventions, design gate, reconciliation, isolated review, ...) are the same playbooks the agents
  follow. Changing a skill changes an agent, so skills are reviewed and evaluated like code.
- **Decisions on record.** Architecture choices are [ADRs](docs/adr/), with the alternatives that
  lost and why.
- **Guardrails in the harness.** Pre-commit and Claude Code hooks block skipped checks and forced
  pushes; pushing and publishing always require a human. See [CLAUDE.md](CLAUDE.md).

## License

Code: [Apache-2.0](LICENSE). Data: the Olist dataset is published by Olist on Kaggle under
CC BY-NC-SA 4.0 (non-commercial, share-alike, attribution). It is downloaded at run time and never
redistributed in this repository.

This is a personal project, not affiliated with Olist or any company.
