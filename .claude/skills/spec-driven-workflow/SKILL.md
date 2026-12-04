---
name: spec-driven-workflow
description: Use before building any non-trivial change (new dbt model, new source, agent, feature or refactor). Creates or updates the spec → plan → acceptance record under specs/, drives its state machine (DRAFT → IN_REVIEW → APPROVED → IN_PROGRESS → VERIFIED) and keeps the three files consistent when something changes. Followed by humans in Claude Code and by the agents in agents/.
---

# Spec-driven workflow

Every change worth reviewing starts as a written record that a human (or, under an explicit
autonomy policy, an approver agent) signs off **before** code is written. The record is the
contract the change is verified against, and the audit trail an agent leaves behind.

## Where it lives

```
specs/<YYYY-MM-DD>_<slug>/
├── spec.md         # what and why: problem, goals, out of scope, requirements
├── plan.md         # how: phases with verification + rollback, task list
└── acceptance.md   # how we know it is done: checkable criteria with the origin of each expected value
```

`spec.md` starts with front matter that tools and agents parse:

```yaml
---
id: 2026-12-01_v0.1-foundation
status: DRAFT            # DRAFT | IN_REVIEW | APPROVED | IN_PROGRESS | VERIFIED
owner: human             # human | <agent name>
approved_by: null        # who moved it to APPROVED, and when
autonomy: human-approval # human-approval | agent-approval (see the autonomy policy)
---
```

## State machine

| From → To | Who | Requires |
|---|---|---|
| DRAFT → IN_REVIEW | author | All three files exist; no `TODO` left in *Out of scope* or acceptance; agent specs open with a business case |
| IN_REVIEW → APPROVED | **a human**, unless `autonomy: agent-approval` and the policy allows it | Explicit approval recorded in `approved_by` |
| IN_REVIEW → DRAFT | reviewer | Findings that change scope or design |
| APPROVED → IN_PROGRESS | implementer | First task started |
| IN_PROGRESS → VERIFIED | implementer | Every acceptance criterion checked, with evidence |
| VERIFIED → IN_PROGRESS | anyone | A criterion fails again, or verification was wrong |

Never skip a state and never edit an APPROVED spec silently: a scope change goes back to
IN_REVIEW.

## spec.md

0. **Business case** *(agent specs only, mandatory)*: the table from
   [references/business-case.md](references/business-case.md), before *Problem*. An agent spec
   without it cannot move to IN_REVIEW
   ([ADR-006](../../../docs/adr/006-business-layer.md)).
1. **Problem**: who hurts, and how we know. One paragraph.
2. **Goals**: outcomes, not tasks.
3. **Out of scope** *(mandatory)*: what a reasonable reader might expect but this change will not
   do. An empty section is a review blocker; write "Nothing notable" only after thinking.
4. **Requirements**: `R-1`, `R-2`, ... Stable IDs, each testable.
5. **Design notes**: decisions with the alternative that was rejected. Architectural or
   dependency decisions go to an ADR (skill `architecture-decision`) and are linked.
6. **Open questions**: with an owner. A question blocks only the decisions that depend on it.

## plan.md

- Phases in dependency order. **Every phase has a verification command and a rollback step.**
  A phase whose verification is "looks fine" is not a phase.
- Tasks `T-1`, `T-2`, ... as a checklist under their phase, each referencing the `R-n` it serves.
  When done, append the evidence: commit SHA, command output summary, or link.

```markdown
### Phase 2: Silver orders
- Verify: `make build SELECT=slv_orders+` passes and `pytest tests/architecture` is green
- Rollback: `git revert <sha>`; Silver is rebuilt from Bronze, no data is lost
- [x] T-4 slv_orders with dedup on order_id (R-2): a1b2c3d, 12 tests passed
- [ ] T-5 contract on slv_orders (R-3)
```

## acceptance.md

Criteria `AC-1`, `AC-2`, ... each with: the check (command, eval, or human review), the expected
result, and **the origin of the expected value**. Expected values never come from the system
under test: they come from the raw data via an independent query, the chaos manifest, a public
reference, or a human decision recorded with a date.

```markdown
| ID | Check | Expected | Origin |
|---|---|---|---|
| AC-3 | `make demo` on a fresh clone | exits 0 in < 5 min | Release goal (README roadmap) |
| AC-4 | row count of fct_orders | 99,441 | `wc -l` over the raw orders CSV minus header |
```

If a result disagrees with an expected value, investigate. Changing the expected value to match
the output destroys the point of the file; if the expected value was wrong, fix it in its own
commit with its new origin.

## When something changes

Update the owner first, then what depends on it:

| What changed | Update first | Then review |
|---|---|---|
| Scope | spec.md *Goals / Out of scope* | plan, acceptance |
| A requirement | spec.md | plan tasks, acceptance criteria |
| Grain or relationships of a model | spec.md design notes (or ADR) | models, tests, metrics |
| Execution approach | plan.md | tasks |
| Progress | plan.md task evidence | nothing else |

Keep completed tasks and their evidence; mark evidence invalidated by a change as stale instead
of deleting it.

## Reporting

When you stop, report three lists separately: verifications **executed** (with result),
**pending** (with what blocks them), and **not applicable** (with why). Never report a check you
described but did not run.

## For agents

Agents create their own `specs/<date>_<slug>/` record, start at DRAFT, and can only reach
APPROVED through the autonomy policy. Their output is a branch and a pull request that links the
spec (skill `pull-request`), never a commit on `main`.
