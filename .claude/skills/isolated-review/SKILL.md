---
name: isolated-review
description: Review a spec, plan, ADR or design document with fresh-context reviewers, one per rubric ("lens"), before its human gate, then triage the findings. Use when the user asks to review such a document or before moving a spec to APPROVED. Not for code (use code review), single models (dbt-design-gate) or data (data-reconciliation). The same findings contract is used by the orchestrator's parallel reviewers and by LLM judges in evals.
---

# Isolated review

Whoever wrote a document with full context cannot see what the document fails to say. This
method sends the document to reviewers that read **only** what they are given, each with one
rubric, and leaves the decisions to a human.

Reviewers run as the `isolated-reviewer` subagent with fresh context (never a fork of the
author's conversation). If the runtime cannot start a fresh-context reviewer, **stop and say so**:
a review in the author's context is not isolated, and reporting it as isolated is false evidence.

## References

- [references/findings-contract.md](references/findings-contract.md): severity, finding format, output structure.
- [references/lenses.md](references/lenses.md): the rubrics and which inputs each lens receives.

## When

After drafting or materially changing a spec, plan, ADR or design note, and **before** its human
gate (IN_REVIEW → APPROVED). Run deterministic checks first; a reviewer is not a linter.

Skip it for: small or mechanical changes, documents under ~100 lines, a second run without
material changes.

| Document | Default lenses (max 3 per run) |
|---|---|
| `specs/*/spec.md` + `plan.md` | data-model, scope-consistency |
| `docs/adr/*.md` | scope-consistency, comprehension |
| README or public docs | comprehension |
| Any change touching PII-tagged columns, secrets or MCP configuration | add pii-security |

## Procedure

1. **Prepare.** Resolve lenses and the inputs per lens (see `lenses.md`). Create the run folder
   `specs/<spec>/reviews/<YYYY-MM-DD>[-n]/`. Record `git hash-object <doc>` and
   `git status --porcelain`.
2. **Review.** Launch one `isolated-reviewer` per lens **in parallel**, each with a prompt that
   contains only file paths, the lens rubric path and the findings contract path. Save the exact
   prompts to `prompts.md` in the run folder.
3. **Consolidate.** Concatenate each lens's YAML findings into `findings.yml`, ordered by severity
   and grouped by location. Do not merge or rewrite findings; deduplication is a human decision.
4. **Verify the run.**

   | Condition | Effect |
   |---|---|
   | document hash changed during the run | run invalid |
   | a reviewer's "Files read" lists paths outside its inputs | that lens invalid |
   | a reviewer declares it received project instructions or memory | that lens marked "partially isolated" |

5. **Report** in chat: counts per severity, one line per blocker, the run folder path.

## Triage

Walk `findings.yml` by severity with the human. Decisions: **apply** (edit the document; if it
changes an approved decision, go through `spec-driven-workflow` or a new ADR), **reject** (record
why), **defer** (add to the document's open questions with the finding id). A blocker cannot be
deferred: it is applied or rejected with a reason. Record every decision in `triage.md`.

## Beyond documents

The orchestrator's reviewers (data quality, semantic model, PII/security, tests) and the evals'
LLM judges use the same findings contract. Judges receive the full run trace (tool calls,
generated SQL, dbt logs, query results) as their input files. Their findings advise; the
deterministic gates decide.
