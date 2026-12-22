# Architecture decision records

Decisions that outlive the pull request that made them. How to write one: the
[`architecture-decision`](../../.claude/skills/architecture-decision/SKILL.md) skill and the
[template](template.md). Accepted ADRs are never rewritten; they are superseded. When a new ADR
replaces only part of an earlier one, the earlier ADR's Status line names what was superseded and
by which ADR; its text stays as it was.

| ADR | Title | Status |
|---|---|---|
| [001](001-architecture-and-execution-targets.md) | Medallion lakehouse on dbt with two execution targets | Accepted; decisions 3 and 6 superseded by 004 and 003 |
| [002](002-agent-runtime.md) | Agent runtime: Anthropic SDK behind a model-agnostic interface | Accepted; trace format superseded by 005 |
| [003](003-orchestration-with-dagster.md) | Orchestration with Dagster software-defined assets | Accepted |
| [004](004-ingestion-with-dlt.md) | Ingestion with dlt and explicit schema contracts | Accepted |
| [005](005-agent-traces-with-opentelemetry.md) | Agent traces as OpenTelemetry spans in a local file, Langfuse as optional viewer | Accepted |
| [006](006-business-layer.md) | Business layer: business case per agent, ROI ledger and versioned assumptions | Accepted |
| [007](007-local-parquet.md) | Stage local dlt load packages as Parquet | Proposed |
| [008](008-workspace-lock.md) | Single local writer per warehouse | Proposed |
| [009](009-daily-publication.md) | Publish daily warehouses by generation | Proposed |
