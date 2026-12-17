# Agentic Data Platform

**An autonomous, governed data platform where AI agents do the data engineering, you can
measure how well they do it, and every number traces back to a business decision.**

![Status](https://img.shields.io/badge/status-v0.1%20in%20progress-orange)
![Python](https://img.shields.io/badge/python-3.12-blue)
![dbt](https://img.shields.io/badge/dbt-DuckDB%20%7C%20Databricks-ff694b)
![Dagster](https://img.shields.io/badge/orchestration-Dagster-4f43dd)
![License](https://img.shields.io/badge/license-Apache--2.0-green)

A realistic e-commerce data platform built on the public
[Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (100k orders, nine
related tables, real customer reviews in Portuguese). It runs like production: data lands every
day, schemas drift, keys go null, new sources appear. A team of AI agents builds the pipelines,
documents them, detects and repairs incidents, and explains what the data means for the business,
with humans approving through pull requests.

Every agent has a business case, an eval suite, a cost budget and a full audit trail, and is
**compared against a baseline that uses no LLM at all**.

## Why this matters

Language models can already write SQL. That is not the hard part of data engineering. The hard
parts are knowing the grain of a table before joining it, finding out at 6 a.m. *what* broke and
*why*, keeping one definition of revenue, never leaking a customer's address, proving that any of
this works, and **explaining to the business why it was worth doing**.

Most "agentic data" demos show one successful run on a clean dataset. This project treats agents
like any other production investment: justified by a business case before they are built, gated by
deterministic checks, observed step by step, measured against the boring alternative, and reported
in money and hours, not only in accuracy. If an agent does not beat its baseline, or does not pay
for itself, the scoreboard says so.

## Four ideas this repo proves

| | Idea | What it looks like here |
|---|---|---|
| 1 | **AI for data** | Agents that spec, build, test, review and repair dbt pipelines, and open a PR with evidence instead of committing to `main`. |
| 2 | **Data for AI** | A semantic layer, a metadata catalog, lineage and PII guardrails that let agents and LLMs query data safely and get the same answer twice. |
| 3 | **Measured, not vibes** | A chaos simulator injects incidents with known ground truth; every agent is scored against it, against a non-LLM baseline, over repeated runs with variance reported. |
| 4 | **Data to business** | Gold answers real business questions, every agent reports its ROI, and an Insights agent turns metrics and incidents into an executive narrative with recommendations. |

## Architecture

```mermaid
flowchart LR
    subgraph world["Production-like world"]
        olist[("Olist dataset")] --> sim["Simulator<br/>daily replay + chaos"]
        sim --> manifest[["chaos manifest<br/>ground truth"]]
    end

    subgraph lake["Governed lakehouse · dlt + dbt on DuckDB / Databricks · Dagster"]
        landing["Landing"] --> bronze["Bronze"] --> silver["Silver"] --> gold["Gold<br/>star schema + business KPIs"]
        gold --> semantic["Semantic layer<br/>metrics · catalog · lineage · PII tags"]
    end

    subgraph agentic["Agents"]
        orch["Orchestrator<br/>spec → build → reviewers → approver"]
        quality["Quality agent"]
        builder["Builder agent"]
        docs["Docs agent"]
        analyst["Analyst MCP server"]
        insights["Insights agent<br/>executive narrative"]
    end

    subgraph business["Business layer"]
        roi["ROI ledger<br/>hours saved · incidents caught · cost per run"]
        onepager["Executive one-pager<br/>what happened · why · what to do"]
    end

    sim --> landing
    gold -. incidents .-> quality
    landing -. new source .-> builder
    semantic --> docs
    semantic --> analyst
    semantic --> insights
    orch --> quality
    orch --> builder
    orch --> docs
    quality --> pr["Pull request<br/>human approval"]
    builder --> pr
    docs --> pr
    pr --> lake
    manifest --> evals["Evals vs non-LLM baseline<br/>accuracy · cost · variance"]
    agentic -. traces .-> evals
    evals --> roi
    quality -. KPI impact .-> insights
    roi --> onepager
    insights --> onepager
```

- **Simulator.** Replays Olist one business day at a time and injects labelled incidents: schema
  drift, null spikes, duplicates, late and out-of-order data, referential breaks, volume anomalies,
  and new sources. Deterministic with a seed.
- **Lakehouse.** dlt loads each landing batch into the warehouse under a schema contract, so
  schema drift fails at load ([ADR-004](docs/adr/004-ingestion-with-dlt.md)). One dbt project with
  two execution targets: DuckDB locally (fast, free, what CI runs) and Databricks Free Edition with
  Delta and Unity Catalog ([ADR-001](docs/adr/001-architecture-and-execution-targets.md)).
  Dagster runs the cycle as software-defined assets, in process for the demo and CI
  ([ADR-003](docs/adr/003-orchestration-with-dagster.md)). Contracts, tests and PII tags on every
  Silver and Gold model.
- **Governance.** Metrics defined once in the dbt semantic layer (MetricFlow), lineage emitted with
  OpenLineage, PII tags enforced by the agents' tools.
- **Agents.** Claude models on a thin, model-agnostic runtime with typed tools and per-run budgets
  ([ADR-002](docs/adr/002-agent-runtime.md), which also records why it was chosen over the Claude
  Agent SDK or LangGraph). Every run is traced as OpenTelemetry spans in a local file that the
  evals read; Langfuse can display them, but nothing requires it
  ([ADR-005](docs/adr/005-agent-traces-with-opentelemetry.md)).
  - **Quality:** detects incidents, traces the root cause through lineage, estimates which business
    KPIs would have been wrong and by how much, and proposes a fix or a quarantine.
  - **Builder:** turns a new source into staging-to-mart models, tests and docs.
  - **Docs:** writes semantic documentation for every column and metric.
  - **Analyst:** an MCP server that answers business questions through the semantic layer first,
    with PII guardrails.
  - **Insights:** writes a weekly executive narrative: what moved, why, what to do about it, with
    what confidence, and whether a data incident distorted any number.
  - **Orchestrator:** runs the spec → build → parallel review → approval loop, and escalates to a
    human when unsure.

## Tech stack

The target stack, and the release that brings each piece in.

| Layer | Tools | Since |
|---|---|---|
| Ingestion | dlt, with schema contracts | v0.1 |
| Transformation | dbt Core (contracts, tests) | v0.1 |
| Storage / compute | DuckDB (local, CI) | v0.1 |
| | Databricks Free Edition with Delta and Unity Catalog | v0.5 |
| Orchestration | Dagster (dbt and dlt assets, schedules; sensors later) | v0.1 |
| Data quality | dbt tests and contracts, dlt schema contracts, statistical checks (non-LLM baseline) | v0.1 |
| | elementary | v0.2 |
| Governance | PII tags | v0.1 |
| | MetricFlow metrics, OpenLineage | v0.2 |
| | Unity Catalog | v0.5 |
| Agents | Claude models, typed tools, per-run budgets | v0.1 |
| | MCP (Analyst server) | v0.3 |
| Observability | OpenTelemetry spans to a local file | v0.1 |
| | Langfuse as an optional viewer | v0.2 |
| Evals | Chaos manifest ground truth, repeated runs with variance | v0.1 |
| | Golden question sets | v0.3 |
| Business reporting | ROI ledger and executive one-pager as generated markdown | v0.1 |
| | Evidence (scoreboard, KPIs, ROI ledger, one-pager) | v0.2 |
| Engineering | uv, ruff, strict typing, pytest, pre-commit, GitHub Actions, ADRs, spec-driven changes | v0.1 |

## The business layer

Technical metrics answer "does it work?". The business layer answers "was it worth it?"
([ADR-006](docs/adr/006-business-layer.md)).

- **Business case per agent.** Every agent spec opens with the pain it removes, who feels it, how
  it is measured, its cost budget and the result that would kill it
  ([template](.claude/skills/spec-driven-workflow/references/business-case.md)).
- **Versioned assumptions.** Anything not measured (analyst hourly cost, minutes to triage an
  incident by hand) is a named assumption in one versioned file, with source and date. Changing
  one is a reviewed commit, never a hidden constant.
- **Business KPIs in Gold.** Gold answers the questions an Olist manager would ask. v0.1 starts
  with GMV, average ticket, late-delivery rate and average review score by state and day; repeat
  purchases and category trends follow.
- **ROI ledger.** For each agent: incidents caught before they reached a dashboard, time to
  detection, LLM cost per incident or per answer, and engineering hours saved, compared with the
  baseline. Each line says whether it is measured or estimated from an assumption.
- **KPI impact of incidents.** When the Quality agent catches an incident, it reports which KPI
  would have been wrong and by how much had the batch gone through.
- **Executive one-pager.** One page, reviewed by a human before it is published: what happened,
  why, what to do next, and what the platform cost versus what it is estimated to have saved.
  Generated from a template in v0.1, drafted by the Insights agent from v0.2.

## A day on the platform (target state)

1. **06:00.** The simulator lands yesterday's orders. In one batch, `customer_id` is 40% null.
2. **06:02.** Dagster loads the batch with dlt and runs `dbt build`. A contract holds, but a
   not-null test fails on one batch only.
3. **06:03.** The Quality agent reads the failure, walks lineage up to Bronze, classifies it as a
   source issue rather than a pipeline bug, quarantines the batch and opens a PR with an incident
   report: had this batch gone through, those orders would have lost their customer state, and
   GMV by state would have been understated by the share of revenue they carry.
4. **09:30.** A marketing-funnel source appears. The Builder agent writes a spec, generates the
   models, tests and docs, iterates until `dbt build` passes, and opens a PR.
5. **All day.** Analysts ask "what was GMV by state last month?" through the MCP server and get the
   SQL, the answer and a confidence.
6. **Monday 08:00.** The Insights agent publishes the weekly one-pager: late deliveries in the
   Northeast rose, review scores followed, and here is the recommended action. The ROI ledger shows
   incidents caught, hours saved and LLM spend for the week.

## How agents are measured

- **Baseline first.** Each agent is compared with a non-LLM approach: dbt tests plus statistical
  checks for Quality, templates and keyword matching for the Analyst, a fixed KPI report template
  for Insights. Losing results get published too.
- **Deterministic gates decide; LLM judges advise.** `dbt build`, contracts, tests and the chaos
  manifest give pass/fail. LLM judges are used only where no deterministic check exists, they read
  the full trace, and they never gate CI on their own.
- **Variance, not lucky runs.** Every eval runs 3–5 times; we report the mean and the per-case
  deviation, plus cost and latency.
- **Business value, not only accuracy.** Each agent also reports its ROI line in the ledger.

| Agent | Headline metric | Business metric | Baseline |
|---|---|---|---|
| Quality | Incident detection precision / recall, correct root cause % | Time to detection, KPI error avoided, cost per incident | dbt tests + statistical checks |
| Builder | Models passing `dbt build` within 3 attempts | Engineering hours per new source | — (target ≥ 70%) |
| Docs | Completeness %, accuracy on a human-labeled sample | Hours of documentation saved | dbt docs as generated |
| Analyst | Execution accuracy on 50+ golden questions, guardrail violations | Analyst requests answered without a human, cost per answer | Template / keyword SQL |
| Insights | Factual accuracy of claims vs. Gold, human rating of recommendations | Decisions supported per week | Fixed KPI report template |

*Scoreboard: first numbers arrive with v0.1 (Quality agent).*

## Roadmap

Each release ships with a short demo video and a post explaining the result, including what did
not work.

| Release | Scope | Done when | Status |
|---|---|---|---|
| **v0.1 Foundation + first agent** (5 weeks) | Scaffold, CI, dlt ingestion, Bronze/Silver/Gold on DuckDB with 4 business KPIs, Dagster, simulator with 3 chaos scenarios (null spike, schema drift, duplicates), minimal Quality agent with KPI-impact report and PR, non-LLM baseline, first ROI ledger and executive one-pager | `make demo` runs end to end from a fresh clone in < 5 min; precision/recall vs. baseline over 3 runs and the one-pager are published | 🚧 in progress |
| **v0.2 Quality depth + Insights** | Full chaos catalog, root-cause accuracy, fix PRs, MetricFlow, OpenLineage, elementary, Evidence scoreboard; Insights agent with weekly narrative | Quality and Insights scored vs. baselines with variance; ROI ledger updated weekly | planned |
| **v0.3 Analyst MCP** | Semantic-layer-first text-to-SQL, guardrails, golden set | Execution accuracy vs. baseline published | planned |
| **v0.4 Builder agent** | New source → dbt models, tests, docs → PR | ≥ 70% of models pass `dbt build` within 3 attempts | planned |
| **v0.5 Databricks** | Same dbt project on Databricks Free Edition; Analyst vs. Genie benchmark | One command deploys and runs; benchmark published | planned |
| **v0.6 Docs agent** | Semantic docs for 100% of Gold, PII tags, catalog publishing | Completeness ≥ 95%, accuracy on labeled sample | planned |
| **v0.7 GenAI reviews** | Classify Portuguese review texts; LLM vs. cheap baseline; feed themes into Insights | Cost/quality trade-off published | planned |
| **v1.0 Factory loop** | Orchestrator with parallel reviewers, approver, autonomy levels, observability views | Full autonomous day-cycle demo with weekly one-pager | planned |

### v0.1 week by week

The full plan, with a verification command and a rollback per phase, is in
[the v0.1 spec](specs/2026-12-01_v0.1-foundation/plan.md).

| Week | Deliverable |
|---|---|
| 1 | `make data`; dlt loads the full Olist snapshot as one batch; Bronze/Silver/Gold on DuckDB with contracts and tests; 4 KPIs in Gold (GMV, average ticket, late-delivery %, average review score) |
| 2 | Simulator with 3 chaos scenarios and the chaos manifest; dlt loads one batch per simulated day; Dagster assets and daily schedule; architecture rules |
| 3 | Non-LLM baseline; Quality agent detects the incident and walks lineage to the root cause, traced with OpenTelemetry |
| 4 | Quality agent estimates KPI impact, quarantines and opens a PR; eval over 3 runs vs. baseline |
| 5 | `make demo`, ROI ledger, executive one-pager, 3-minute video, write-up |

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and `make`.

```bash
git clone https://github.com/jinavarrete/de-agentic-framework.git && cd de-agentic-framework
make setup      # Python 3.12, locked dependencies, git hooks
make check      # lint, strict typing, tests
```

The end-to-end demo (`make data`, `make demo`) lands with the rest of v0.1. You will need a free
Kaggle account to download the dataset. The Quality agent needs an Anthropic API key; without
one, `make demo` runs the non-LLM baseline and says so.

## How this repo is built

- **Spec-driven.** Every change starts as a spec: the business case, a plan with a verification
  command and a rollback per phase, and acceptance criteria whose expected values never come from
  the system under test. See [`specs/`](specs/).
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
