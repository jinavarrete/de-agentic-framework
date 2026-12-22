# Delivery roadmap

[Version guide](VERSIONS.md) | [v0.2.0 recovery results](specs/2026-12-20_v0.2-reliability/acceptance.md)

[v0.2.0](https://github.com/jinavarrete/de-agentic-framework/releases/tag/v0.2.0) is released.
The [v0.3 specification](specs/2026-12-22_v0.3-investigator/spec.md) is approved.
The proposed [experiment](specs/2026-12-22_v0.3-investigator/protocol.md) compares rules with a read-only investigator on 40 held-out cases. A valid negative result is publishable.

Versions here supersede delivery dates in earlier ADRs and devlogs. Estimates assume focused work and exclude
waiting for cloud access. Each release can stand alone as a portfolio example.

| Release | Effort | Exit evidence | Evidence for the series |
|---|---|---|---|
| [v0.1 · Local pipeline](specs/2026-12-01_v0.1-foundation/plan.md) | 1–2 weeks | Timed offline fixture demo, tested star schema, four reconciled KPIs | How to reproduce a warehouse locally |
| [v0.2 · Reliability](specs/2026-12-20_v0.2-reliability/spec.md) | Complete | Clean, failed and recovered batches with independent totals | How repeated items can distort GMV |
| [v0.3 · Investigation](specs/2026-12-22_v0.3-investigator/plan.md) | 1–2 weeks proposed | Paired diagnosis, uncertainty, safety, cost and latency | When does a model improve on a runbook? |
| v0.4 · Portability | 1–2 weeks | Engine parity report, PySpark plans and measured trade-offs | What changed moving to Databricks? |
| v0.5 · Governance and value | 1 week | Reviewed one-page report, assumptions and operational limits | Prepare evidence for the final case study |
| v1.0 · Portfolio release | 1 week | Fresh-clone rehearsal, tagged release and short walkthrough | Results, limitations and architecture decisions |

[Requirements and acceptance for v0.2–v1.0](specs/release-criteria.md) ·
[v0.1 checks](specs/2026-12-01_v0.1-foundation/acceptance.md)

## LinkedIn series

| Post | Release | Story |
|---|---|---|
| [1 · Published](https://lnkd.in/p/dFnSrH8q) | v0.1 | Why build the platform and what the timezone incident revealed |
| 2 · Planned | v0.3 | Revisit the timezone finding, then follow a controlled v0.2 incident through detection and recovery. Compare rules and a read-only agent on separate held-out cases, including failures, latency and cost. |
| 3 · Planned | v0.5 | Combine v0.4 portability results with the cost, governance and business decision. Explain what to keep and why. |

Keep v1.0 as the complete repository case study and walkthrough. Keep the first
screen of the README current with links to the demo, measured results and limitations.
Review all public artifacts for credentials, personal data and dataset redistribution.

## Backlog beyond the initial release series

These items have no committed delivery date. Promote one through a separate spec when
its trigger is met. The local pipeline and first benchmark must remain independently runnable.

| Area | Deferred work | Revisit when |
|---|---|---|
| Remediation | T-34 agent-generated quarantine branches, fix PRs and reviewed SQL repairs | Safe recommendations beat the runbook and rollback is proven |
| Additional agents | Builder for new sources, Docs for semantic coverage, Insights for weekly narratives | A recurring task has a measurable manual or template baseline |
| Analytics | Analyst MCP server, golden SQL questions, Genie comparison | Governed metrics and access controls are tested |
| Coordination | Multi-agent planning, parallel reviewers, autonomy levels, approval workflow | Multiple agents independently pass their evaluations |
| Domain expansion | Review classification, repeat purchases, category trends, second domain | A new business question justifies additional data |
| Reliability | Referential breaks, volume anomalies, out-of-order events, novel sources and drift variants | The three core scenarios and late arrivals are reproducible |
| Portability | Airflow DAG, second live LLM provider, API or PostgreSQL source, S3 or ADLS adapter | A second deployment needs that interface |
| Governance | MetricFlow, OpenLineage, Elementary, Langfuse viewer and optional OTLP export | Manual metric definitions, lineage or trace inspection become limiting |
| Presentation | Evidence site, Power BI dashboard, MkDocs or GitHub Pages | The reviewed report and demo need a richer interface |
| Operations | Dagster sensors and daemon, Docker Compose, Kafka, Kubernetes, multi-cloud | Always-on services, streaming or additional environments are justified |
| Scale | Ten million orders and larger stress runs | Smaller benchmarks reveal a bottleneck and a spend limit is agreed |

Keep publication, pushes and merges under human control throughout.
