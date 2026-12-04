# ADR-002: Agent runtime: Anthropic SDK behind a model-agnostic interface

- **Status:** Accepted. Trace format superseded by
  [ADR-005](005-agent-traces-with-opentelemetry.md) (2026-12-04)
- **Date:** 2026-12-02
- **Deciders:** maintainer

## Context

The agents (Quality, Builder, Docs, Analyst and the orchestrator's reviewers) are evaluated, not
demoed. That sets the requirements for their runtime:

- **Reproducible evals.** Every agent runs 3–5 times per eval case, and results are compared
  across releases. Anything that changes agent behavior must be a versioned change in this repo.
- **Cost and budget control.** Tokens and cost per task are logged, and a per-run budget stops
  the agent when it is exceeded.
- **Full trace.** Every model call, tool call, input, output and decision goes to a JSON-lines run
  log. LLM judges read that trace.
- **Narrow, typed tools.** Tools are deterministic Python functions (run dbt, query metadata, read
  lineage, open a pull request) with validated inputs and outputs. An agent can only do what a tool
  allows.
- **Model-agnostic.** Swapping in another provider must not touch the agents.

Facts verified on 2026-12-01: the Claude Agent SDK for Python (0.2.x) bundles the Claude Code CLI,
whose version moves with the SDK, and provides file and shell tools, hooks, permission modes and
subagents. The Anthropic Python SDK provides the Messages API with tool use and structured output.
The MCP Python SDK 2.x is the stable line, used separately for the Analyst server.

## Decision

We will run the agents on the **Anthropic Python SDK**, driven by a thin agent loop of our own in
`agents/core/`, behind a provider-agnostic `ModelClient` protocol (messages, tool definitions,
structured output, usage).

- Tools are typed Python functions in a tool registry, with Pydantic models for input and output.
  File-writing tools are scoped to the paths an agent owns, for example the Builder can write only
  under `dbt_project/models/`.
- The loop owns stop conditions, retries, budget enforcement and the run log. Cost is computed
  from reported usage and a versioned price table.
- The model is configuration per agent, and every run records the exact model id.
- The `anthropic` dependency is added with the first agent (v0.2), not before.

## Consequences

- Easier: every behavior change is a diff in this repo; traces and costs are exact; a second
  provider is one `ModelClient` adapter plus an eval run.
- Harder: we own a few hundred lines that a framework would provide (loop, retries, context
  management), and we build file and dbt tools instead of using a general shell.
- To watch: if the Builder's pass rate within three attempts is limited by its tools rather than
  the model, evaluate an Agent SDK adapter for the Builder only, behind the same interface, in a
  new ADR with eval numbers.

## Alternatives considered

### Claude Agent SDK for all agents
A strong coding harness, especially for the Builder. It loses because its behavior also depends
on the bundled CLI version and its broad default tool surface, which we would have to restrict
tool by tool. Both work against reproducible, release-over-release evals. It also ties the runtime
to one provider.

### LangGraph
A graph framework and its dependency tree are more than five agents with short loops need. The
orchestrator's flow (spec, build, parallel reviewers, approver) is clearer as plain code.

### PydanticAI
The closest fit: model-agnostic, typed tools, light. It loses narrowly because we want the loop
itself explicit for tracing and evals, and the core not coupled to a fast-moving framework. To be
reconsidered if our loop grows beyond a thin layer.
