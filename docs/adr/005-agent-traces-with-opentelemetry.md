# ADR-005: Agent traces as OpenTelemetry spans in a local file, Langfuse as optional viewer

- **Status:** Accepted
- **Date:** 2026-12-04
- **Deciders:** maintainer
- **Supersedes:** the trace format in [ADR-002](002-agent-runtime.md) ("every model call, tool
  call, input, output and decision goes to a JSON-lines run log"). The rest of ADR-002 stands.

## Context

ADR-002 requires a full trace of every agent run: model calls, tool calls, inputs, outputs,
decisions, tokens and cost. Evals and LLM judges read that trace, so it must be complete,
reproducible and available offline. ADR-002 chose a JSON-lines run log in our own format.

A format of our own means we also own its schema, its tooling and its viewer, and that nothing
outside the repo understands it. OpenTelemetry is the standard way to describe a run as spans,
and LLM observability tools ingest it. At the same time, the project's constraints are unchanged:
a fresh clone runs without credentials or services, and evals must be reproducible offline.

Facts verified on 2026-12-04:

- `opentelemetry-sdk` 1.45.3 (2026-12-01), Apache-2.0.
- The OpenTelemetry **GenAI semantic conventions** (`gen_ai.*` attributes, spans and events) are
  at status **Development** and have moved to a dedicated `semantic-conventions-genai`
  repository; no GenAI attribute is marked Stable (opentelemetry.io, GenAI semantic conventions
  pages). Names can still change.
- **Langfuse** ingests OTLP traces over HTTP at `/api/public/otel` (Langfuse docs,
  *OpenTelemetry*). Self-hosting needs PostgreSQL, Redis or Valkey, ClickHouse and S3-compatible
  storage; Docker Compose is the supported route for testing and low scale (Langfuse docs,
  *Self-host*). Langfuse Cloud needs a project key pair. `langfuse` Python SDK 5.3.0, MIT.

## Decision

We will emit agent traces as **OpenTelemetry spans** from `agents/core/`, and write them by
default to a **local JSON-lines file** per run, one span per line in OTLP JSON shape. That file
is the source of truth that evals, LLM judges and the ROI ledger read.

- Span tree: one root span per agent run, child spans per model call and per tool call; the
  agent's step decisions are span events. Each model-call span records the exact model id,
  input and output tokens and computed cost.
- Attributes follow the GenAI semantic conventions where they exist, **pinned to the version
  named in `agents/core/`**, because the conventions are still at Development status. Project
  attributes use the `adp.*` prefix (run id, agent, spec id, eval case, budget).
- **Langfuse is an optional viewer.** Setting the standard `OTEL_EXPORTER_OTLP_*` variables adds
  an OTLP exporter next to the file exporter; nothing in the repo needs Langfuse to run, test or
  evaluate. Instructions for a local Langfuse via its Docker Compose live in the docs, not in
  `make setup`.
- Only `opentelemetry-api`, `opentelemetry-sdk` and the OTLP HTTP exporter become dependencies,
  with the first agent. The `langfuse` SDK is not added.

## Consequences

- Easier: the trace is a standard; any OTLP backend can display it; we no longer design a trace
  schema of our own; the offline, credential-free run is preserved.
- Harder: a span model is more verbose than a flat log, and evals must reconstruct a run from a
  span tree; renamed GenAI attributes mean a migration when we move the pinned version.
- To watch: GenAI conventions reaching Release Candidate or Stable; Langfuse's OTLP ingestion
  limits (traces only, HTTP only).

## Alternatives considered

### JSON-lines run log in our own format (ADR-002's original choice)
The simplest thing that works, and fully under our control. It loses because a custom schema
needs a custom viewer and is invisible to standard tooling, while OpenTelemetry costs little
more and keeps the same property that matters: a local file the evals read.

### Langfuse as the required trace store
The best viewer for LLM runs, with scoring and datasets built in. It loses as a requirement
because it is a service: either four infrastructure components in Docker or a cloud account with
keys, both of which break the credential-free five-minute run and offline, reproducible evals.
It stays as the recommended viewer.
