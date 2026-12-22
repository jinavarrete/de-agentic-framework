---
id: 2026-12-22_v0.3-investigator
status: IN_PROGRESS
owner: human
approved_by: maintainer (explicit approval, 2026-12-22)
autonomy: human-approval
---

# v0.3 · Does an investigator improve incident diagnosis?

## Business case

| Field | Content |
|---|---|
| Pain | After a batch is blocked, the engineer must decide what went wrong and what to check next without exposing customer data. |
| Who feels it | The on-call engineer spends time investigating. Analysts wait for verified figures. |
| Today without the agent | The [v0.2 rules](../../orchestration/diagnostics.py) map a failed check to a cause and a next action. An engineer handles ambiguity. |
| Value metric | Paired gain in exact, supported diagnosis with safe advice, in percentage points on answerable incidents, measured by AC-13. |
| Supporting metrics | Unsafe advice rate from AC-15, p95 elapsed seconds and billed model USD per investigation from AC-17. |
| Assumptions | No monetary benefit assumed. Human minutes saved and incident frequency are unmeasured. No ROI claim or assumptions file required for this comparison. |
| Cost budget | Proposed policy of USD 0.10 per agent attempt and USD 12 across the entire live campaign including failures. No live spend authorized by this draft. |
| Success threshold | Advance only under the predeclared [decision rule](protocol.md#decision). A positive result permits a larger supervised trial only. |
| Kill criterion | Stop on leakage, forbidden execution or budget violation. Retain rules on unsafe advice, no improvement or inconclusive evidence. |
| Decision owner | Juan Ignacio Navarrete reviews the locked report, including losses. |

[Roadmap](../../ROADMAP.md) · [Requirements](../release-criteria.md) · [Protocol](protocol.md) · [Plan](plan.md) · [Acceptance](acceptance.md)

## Problem

The [recovery rehearsal](../2026-12-20_v0.2-reliability/acceptance.md) establishes that a corrected partition can restore the warehouse. It does not establish that an agent can diagnose a new incident. The first failed check often identifies the cause already. A fluent restatement could cost more and add no useful information.

## Goals

Measure incremental diagnostic value under equal evidence, quantify wrong or unsupported advice, and publish a reproducible comparison even if rules win. Preserve the existing offline pipeline and its publication controls.

## Out of scope

Automatic remediation, write access, SQL generation or execution, changes to the detector, production routing, additional agents, a second provider, model selection on test results, external trace export, Databricks and business ROI. T-34 stays in the [backlog](../../ROADMAP.md#backlog-beyond-the-initial-release-series). No claim about real incident prevalence, engineer time saved or production readiness.

## Requirements

- **R-15** T-30, T-32 and T-33. Use the typed client, fake and first Anthropic adapter in [ADR-002](../../docs/adr/002-agent-runtime.md). Accept only bounded read-only evidence lookups. Return a typed disposition, cause codes, evidence references per claim, affected KPIs, signed estimates with units or unavailable reasons, and next-action codes. Reject unknown fields and unsupported references. No free-form executable instructions.
- **R-16** T-31. Record local [ADR-005](../../docs/adr/005-agent-traces-with-opentelemetry.md) spans and enforce independent call, time and spend limits before dispatch. Default to offline operation. A live run requires separate explicit authorization and a frozen model and price sheet.
- **R-17** T-35. Implement the [paired protocol](protocol.md) and [acceptance matrix](acceptance.md). Separate detection, diagnosis and impact. A valid negative result satisfies delivery. A fake run cannot establish live model performance.

## Design notes

1. Compare with the actual runbook. Give it the same deterministic aggregation layer as the agent. Comparing with an empty prompt or a weaker rewritten rule set would inflate apparent benefit.
2. Use structured, independently scored outputs. A model judge could reward eloquence or its own phrasing. Human review resolves the rubric before testing.
3. Keep investigator access outside the publication path. Replay isolated observations after detection. An inline assistant would add operational risk and change the baseline being measured.

## Open questions

- Resolved 2026-12-22. The maintainer approved the design, metrics and proposed limits. Live spending remains separate.
- Maintainer, before any live call. Confirm an available immutable model ID, documented rate card, permitted aggregate payload and actual spend authorization. If these remain unresolved, stop at offline verification.
