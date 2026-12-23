# Offline evaluation primitives

Run `uv run pytest tests/evals` from the repository root. These tests use invented inputs, require no API key and do not estimate model performance.

## Investigator boundary

[Capture](capture.py) accepts a v0.2 diagnostic input, or `None` for no alert, and the eligible order count at the observation grain. Preserve the first return value for detector scoring. Pass only the second, a frozen [packet](packets.py), to investigators. Supplemental check codes must come from independent candidate observations. Never infer them from the injected mutation. Mask before distribution to both arms. Unknown check names collapse to a generic failure.

The rules adapter delegates each check to the original runbook. An unrecognized check requests the failed observation. Empty checks represent a clean packet. The observed sales helper returns repeated BRL and BRL per eligible order when the repeated value is identifiable. A missing seller alone contributes zero sales distortion. A missing price, an unquantified duplicate or masked evidence cannot support a numerical sales estimate. Zero orders make the average undefined.

[Candidate probes](observations.py) inspect one purchase day at a time. Each group
contains a state, eligible order count, delivered orders with dates, review count
and unambiguous repeated value in cents. The three supported item faults preserve
order membership, delivery dates and review scores. Under that restriction the
estimated change in late rate and review score is zero when the respective
denominator exists. A zero denominator means undefined. Missing prices or
conflicting copies suppress the affected sales estimates. These assumptions do
not extend to arbitrary order or review mutations.

A masked packet retains only a generic failure and the eligible order count.
No state breakdown, pattern or impact lookup may bypass that mask. Use
`estimates(packet)` for signed changes at the state grain. An empty result for
a masked packet means no visible estimates. The evaluator still counts all
computable targets when scoring coverage.

## Evaluator only

- [Registry](registry.py) requires opaque case IDs, stable cohort membership, mutation fingerprints and prior human review. Supply every development exclusion, including v0.2 windows. The digest commits to the test registry, not the complete future campaign manifest. The scheduled pairs share a packet digest. Never send a registry, schedule or private paths to the model.
- [Impact](impact.py) reads paired CSV directories. At each original day/state it counts repeated item prices before deduplication, counts eligible orders once and computes ratios from their own denominators. Undefined targets and missing estimates have separate counts. Run error summaries per KPI and stratum.
- [Scoring](scoring.py) requires evaluator-authored evidence predicates and complete allowed action sets. Keep restraint cases out of the primary bootstrap. Failed attempts remain false in their original round. The scorer rejects unstable rule outcomes.

The [synthetic schedule](../tests/evals/test_protocol.py) checks quotas and pairing only. Its identifiers, trivial variants and review flags are artificial. It is not a private holdout. The real reservation lives outside Git.

[Experimental protocol](../specs/2026-12-22_v0.3-investigator/protocol.md)

## Review an existing private reservation

The maintainer stages the private mutations before prompt development. Keep the
generator, mutation definitions, detector records and both deliveries under
ignored local storage. Only the evaluation operator runs this command. Choose
a fresh output directory separate from the private reservation.

```sh
uv run python -m evals.review data/v3/final data/raw data/v3/review
```

The input root contains a private.json case list with opaque keys, days, strata,
seeds and mutations. Each key has a clean directory with the original daily
transaction files, a candidate directory with all nine files, and detector.json
containing the original first failure or JSON null after successful verification.
The command checks membership against Olist, reference hashes, independent
observable signals, distinct variants, coverage of day/state groups and the
paired schedule. It neither reruns detection nor scores any method.

Review only the generated **index.html**. For every packet confirm the evidence
supports the indicated checks. Require independent observations for multiple
causes. When decisive evidence is absent, identify at least two explanations
and a discriminating missing observation. Record exceptions by opaque ID or
position. If a packet fails, replace it and repeat the audit before freezing.
A human must approve the complete reservation before sealing. A candidate hash
is not the signed campaign manifest. No review action authorizes model spend.

## Approved v0.3 split

Use `evals.freeze.verify_frozen` with the private reservation, original source,
blind HTML and [benchmark lock](../specs/2026-12-22_v0.3-investigator/benchmark-lock.json)
before scheduling. Stop if verification fails. The approved seal covers the
40 reviewed cases and 120 scheduled pairs. Keep the original reservation receipt
for verification. The full model campaign requires its own later approval.
