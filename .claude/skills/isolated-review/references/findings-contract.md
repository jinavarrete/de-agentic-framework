# Findings contract

The single definition of a review finding, shared by document reviews, orchestrator reviewers and
LLM judges.

## Severity

| Severity | Meaning | Effect on the gate |
|---|---|---|
| **blocker** | The document leads to a wrong decision or cannot be executed as written | Must be applied or rejected with a reason |
| **major** | A reasonable reader gets it wrong or has to ask | Apply, reject or defer, with a reason |
| **minor** | Clarity improvement that changes no decision | Optional |

## A finding

```yaml
- id: DM-02                 # lens prefix + two-digit sequence
  lens: data-model
  severity: blocker
  location: "plan.md, Phase 3: Gold"
  quote: "fct_seller_performance joins order items with payments"
  problem: Payments are many per order and items are many per order, so the join multiplies both.
  why_it_matters: GMV per seller is inflated for every order paid in installments.
  proposal: Aggregate items and payments to order grain separately before rolling up to seller-month.
```

Prefixes: `DM` data-model, `SC` scope-consistency, `CO` comprehension, `PS` pii-security.

## Rules

- **Literal quote required** for every objected number or claim. If you cannot quote it, do not
  claim it.
- **Max 12 findings.** When reached, say so and report only blockers from then on.
- Every finding says **where, what, and what to do**. Without a proposal it is not a finding.
- Do not report what the document already lists as an open question, unless it is framed wrongly.
- **"Not covered"** (rubric criteria you could not evaluate, and why) is different from
  **"No findings"** (criteria evaluated without problems). Report both.

## Reviewer output file (`<lens>.md`)

1. `## Inputs received`: what the prompt gave you and, separately, anything the runtime loaded
   without being asked (project instructions, memory, git status, tool or skill lists).
2. `## Findings`: one YAML block.
3. `## No findings`
4. `## Not covered`
5. `## Files read`: every path opened or searched.
