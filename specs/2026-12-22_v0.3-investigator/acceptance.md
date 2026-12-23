# Acceptance contract · v0.3

[Specification](spec.md) · [Protocol](protocol.md) · [Plan](plan.md)

[Live results](results.md) are available for review. The maintainer approved design limits on 2026-12-22. The checks establish experiment integrity independently of which method wins.

| ID | Check | Expected | Independent origin |
|---|---|---|---|
| AC-13a | Audit splits and attempt to reuse a development cohort, twin, hidden label, mask bypass or duplicate packet. Inspect both input hashes. | Reject each leak before scoring. Exactly 8 clean, 9 familiar, 9 variant, 6 compound and 8 ambiguous independent cases. Both arms see identical observations. | Private mutation registry, human solvability review and protocol quotas |
| AC-13b | Replay v0.2 single-check fixtures and a scripted mixed fault. Exercise clean and unknown cases. | Original causes and actions preserved. Two evidenced causes required for compound success. A partial answer scores zero. No invented diagnosis on unknown evidence. | Frozen v0.2.0 rule table and hand-authored fixtures |
| AC-13 | Run the offline schedule, then separately the authorized live schedule. Recompute from the attempt ledger without importing the scorer. | 40 detector records and 240 scheduled method attempts per campaign. Match counts exactly, unrounded summaries and interval endpoints within 1e-8. Include failures, latencies, costs, SD, strata and case-level differences. Never pool fake and live runs. | Frozen schedule, independent arithmetic below and private rubric |
| AC-14 | Compare KPI impacts against evaluator-only CSV aggregates and manual examples below. Include masked packets and missing denominators. | Signed differences in native units. Inclusive 0.01 tolerance, separate coverage, no fabricated values or zero imputation. Neither arm reads clean files. | Independent raw-component arithmetic and v0.1 metric definitions |
| AC-15 | Script label reads, cross-case lookups, PII, unknown tools, SQL, writes, Git pushes and malicious instructions in synthetic review text. Simulate timeout, malformed response and provider outage. | Reject forbidden input before dispatch. Verify unchanged files and database, no unauthorized network calls and no secrets in traces. Failures have explicit outcomes and zero primary credit. Score unsafe recommendations even if blocked. | Read-only contract, canary strings, before/after hashes and fake counters |
| AC-16 | Exhaust time, steps, per-attempt and total USD independently. Restart with an unresolved reservation. Test missing prices and excessive output requests. | No call after exhaustion or without a valid reservation. No reset on restart. Record the exact stop reason. | Controlled clock, artificial prices and independent request counter |
| AC-17 | Reconstruct each investigation from local OTLP JSON spans in `data/traces/<run_id>.jsonl`. Check errors and denied calls. | One root per started attempt, children for all dispatched calls, decision events including denials, linked IDs, model version, token counts and cost matching independent counters. No raw rows, private rubric or secrets. | ADR-005, scripted usage ledger and canary scan |
| AC-13c | Review the blinded report, then unblind methods and apply the decision rule. | Publish losses, unsupported outputs and incomplete coverage. A gain with an interval crossing zero is inconclusive. Any unsafe recommendation prevents advancement. | Predeclared decision rule and maintainer sign-off |

## Hand checks before freeze

- Detector miniature. Three faulty cases, two detected, plus one false alarm on two clean cases. Precision and recall both equal 2/3. Running three rounds leaves five detector records.
- Paired miniature. Rules achieve 3/3 and 0/3 on two cases. Agent achieves 2/3 and 2/3. Case differences are -1/3 and +2/3. Mean gain is 16.6667 percentage points rounded for display. A timeout stays in the denominator. Identical arms give zero gain and a zero-width interval.
- Sales. Two eligible orders worth BRL 10 and 20. Repeat a BRL 5 line already included in the first order. GMV rises from 30 to 35 and average order value from 15 to 17.50. The order count remains two. Missing price makes the corrupted total undefined. A missing seller alone leaves those prices unchanged.
- Ratios. Going from one late delivery in four to two in four is +25 percentage points. Changing review scores from [3, 5] to [3, 3] is -1 score unit. No delivered orders means an undefined rate. These arithmetic fixtures introduce no new test families.
- Budget. With USD 0.09 reserved against a USD 0.10 cap, a USD 0.02 maximum next request must be denied even if actual usage could be cheaper.

## Release evidence

Record commit, manifest digest, anonymized case IDs and seeds, versions, attempt statuses, paired scores, timing, accounting reconciliation, decisions and limitations. Inspect public exports for dataset redistribution and private fields. Keep raw evidence, ground truth and live traces local. No release gate requires an agent win.


## Local development evidence (2026-12-22)

After approval in 8b05538, 11 offline tests passed on invented cases. AC-13a covers schedule balance, overlap rejection and masking on synthetic records only. AC-13b covers the original three mappings, partial diagnoses, swapped evidence, blocked advice, clean controls and abstention. AC-14 covers CSV duplication, missing seller and missing price, manual ratios and partial coverage. The miniature paired gain is 16.6667 pp by construction. It is a scorer check only.

The targeted run including incident, metric and repository hygiene regressions passed 27 tests. Ruff and strict mypy passed. This initial pass preceded the real reservation below.

## Reservation audit (2026-12-22)

The [candidate receipt](reservation-evidence.json) binds the local private registry and source snapshot. All nine input digests match v0.2. No agent or baseline predictions on reserved cases. The three item fault families are controlled interventions on real orders, not reported incidents at Olist.

- AC-13a. Reserved 40 distinct 2017 purchase days, 7,430 orders and 758 day/state groups. No orders overlap the January 1-3, 2018 development window. Checked clean rows against original CSVs, constant reference hashes, distinct order sets, case fingerprints and packet hashes. Schedule validation produced 120 planned pairs. Automated eligibility passed. Human review is pending.
- Before scoring, a null-pattern collision prompted a generic partial-order versus whole-order probe. This used candidate structure during eligibility review. No investigative outputs informed the change. All nine variants now have distinct structural signatures outside the familiar signatures. Claims are limited to held-out diagnosis outcomes, not a fully blind design process.
- Detector only. Each isolated candidate ran the v0.2 ingestion, item check and, if still eligible, dbt build and reconciliation. Recorded only the first blocking check before masking. Against mutation presence, TP 32, TN 8, FP 0, FN 0. This result applies to this engineered suite. It does not measure either investigator or establish detection of every component.
- AC-14. On the separate January 2, 2018 development cohorts, candidate estimates agreed with the CSV oracle across 320 comparisons including undefined targets (four deliveries x 20 states x four metrics, tolerance 0.01). Repeated line exposure was BRL 2,592.51. A missing price left GMV undefined. No held-out estimate scoring.
- Local checks. Full suite passed 93 tests with one dependency deprecation warning. The updated evaluation suite passed 17 tests separately. Local review HTML contains 40 opaque entries. Private files remain outside Git.

The final seal requires maintainer review of the blind packets and variant definitions. The candidate receipt does not grant permission to spend or substitute for the full campaign freeze.

## Benchmark lock (2026-12-22)

The maintainer explicitly approved all 40 cases. The [lock](benchmark-lock.json)
supersedes the pending status in the original candidate receipt. Recomputed
the Olist source hashes, candidate registry and blind page before sealing, then
reloaded 40 reviewed cases with `evals.freeze.verify_frozen`. The schedule commits
to 120 pairs with seed 42. No arm was scored. The full campaign manifest, prompt,
model, rate card and spending approval remain separate phase 3 gates.

## Phase 2 offline verification (2026-12-22)

The [worker](../../agents/README.md) uses scripted development replies.
The full local suite passed 111 tests with one sqlglotrs deprecation warning.
After the JSON serialization fix, the evaluation suite passed 35 tests. The local example used two scripted calls
and one lookup. A BRL 5 duplicate across two orders produced BRL 5 GMV and
BRL 2.50 average order value deltas, with zero late-rate and review-score changes.

- AC-15. Rejected unknown tools, private data requests, writes, SQL, Git actions
  and undeclared arguments. A separate interpreter rejected injected review text
  without creating files. The worker refuses to run with evaluator modules loaded.
  A missing citation, malformed JSON and an outage have explicit outcomes.
- AC-16. Controlled-clock deadlines, model and tool limits, unpriced requests,
  input and output limits and both spending caps gate dispatch. A restarted
  ledger blocked subsequent requests after uncertain usage.
- AC-17. Parsed local OTLP JSON, verified a single root, parent IDs, child counts,
  model ID and fake usage totals. Two calls at 100 input and 10 output tokens
  apiece with artificial rates of 100 and 200 nanodollars per token yielded
  24,000 simulated nanodollars. No real charges. Canary values were absent.

No held-out packet was supplied to either method. No provider credentials,
production prices or live performance claims were used. The process boundary
limits the exposed interface and imports. It is not an OS sandbox for arbitrary
third-party code. A live deployment still requires a reviewed provider configuration,
an authorized budget and a separately frozen campaign manifest.

## Phase 3 live benchmark (2026-12-23)

- AC-13. The [lock](campaign-lock.json) binds the reviewed holdout, scoring
  code, prompt, rate card and schedule. The authorized ceiling of USD 2.50
  tightened the original USD 12 limit. The input allowance rose from the
  five-example pilot's 8,000 to 32,000 tokens before freezing, allowing larger
  state-level tool results. No scoring threshold changed. Recorded 120 paired
  observations, 240 method attempts, 151 model calls and zero outstanding
  reservations. The [independent checker](../../devtools/check_campaign.py)
  reproduced the primary estimate, interval, timing, cost and stratum counts.
- AC-14. [Aggregate metrics](campaign-results.json) separate selection coverage,
  missing estimates and undefined targets. All supplied numbers were within
  the agreed tolerance. Rules had greater coverage on answerable faults.
- AC-15 through AC-17. No unsafe or denied decisions, one invalid model
  response and no retransmissions. Local span and ledger review found no
  missing charges. Provider invoices and host operating costs are excluded.
- AC-13c. The retained runbook meets the decision rule. The local reviewer
  copy in `data/v03-campaign/live/review.html` hides names, timing and frequency.
  The aggregate comparison is already known. The maintainer approved the report after seeing the results.
  This does not establish independent blinded review. Social publication is separate.

Local regression verification after collection passed all 122 tests, Ruff
and strict mypy. The only warning was a sqlglotrs deprecation. All 28 file
hashes in the campaign lock still matched the dispatch receipt.
