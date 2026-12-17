# v0.1 review

The README blob matched before and after review. Only the specified inputs were read.
No blockers, two major and two minor findings. Changes below were applied after review.

| Finding | Action | Verification |
|---|---|---|
| CO-01 | Apply shared prerequisites and checkout | Both paths now start at the repository root |
| CO-02 | Apply explicit demo paths | The demo query returned SP and BRL 30.00 |
| CO-03 | Apply currency, eligibility, score scale and denominator | Checked against the fixture |
| CO-04 | Apply acronym expansions and tool roles | Checked the introduction and status table |

## Release evidence

[Push CI for d6e1985](https://github.com/jinavarrete/de-agentic-framework/actions/runs/50136620981)
passed the hooks, tests and offline Dagster demo. The real-data step is restricted to trusted
main runs. The [local walkthrough](../../../../docs/orchestration.md) records full-data results,
timings and backfill checks. A green branch push does not exercise the main-only step.
