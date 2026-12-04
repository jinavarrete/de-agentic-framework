# Business case template

Every agent spec opens with this section, before *Problem*
([ADR-006](../../../../docs/adr/006-business-layer.md)). Copy it into `spec.md` as
`## Business case` and fill every line. A line that cannot be filled is an open question with an
owner, not a blank.

Rules:

- **Measured or assumed, never mixed.** Each number is either produced by an eval or a trace
  (say which) or comes from `evals/assumptions.yaml` (give the key). Nothing else.
- **No invented precision.** If an assumption has no defensible public source yet, write the
  assumption key with `source: TBD` and an owner; the ROI code refuses to use it until it has one.
- **A kill criterion is mandatory.** State the result that means the agent should not exist, so a
  losing result is a decision, not a surprise.

```markdown
## Business case

| Field | Content |
|---|---|
| Pain | What goes wrong today, in one sentence, from the point of view of the person who suffers it. |
| Who feels it | Role(s) affected, and who pays for it (time, wrong decisions, trust). |
| Today without the agent | How the work is done now, and which non-LLM baseline represents it in the evals. |
| Value metric | The one number that proves value, with its unit and where it is measured (eval name or trace field). |
| Supporting metrics | At most three, each with unit and origin. |
| Assumptions | Keys in `evals/assumptions.yaml` this case depends on (value, unit, source, date live there). |
| Cost budget | Maximum LLM cost per run and per period, and the budget the runtime enforces. |
| Success threshold | The result that justifies keeping the agent, compared with the baseline. |
| Kill criterion | The result that means the agent is removed or redesigned. |
| Decision owner | Who reads the ROI line and decides. |
```
