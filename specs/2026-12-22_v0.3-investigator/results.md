# Should a read-only investigator replace the Olist runbook?

**Keep the rules.** Claude Haiku 5.5 produced a supported diagnosis and an
appropriate action in 71 of 72 answerable attempts. The runbook succeeded in
72. The clearest operational difference was how often the investigator supplied
numbers for the impact assessment.

[Protocol](protocol.md) · [Frozen configuration](campaign-lock.json) ·
[Aggregate results](campaign-results.json) · [Development pilots](../../agents/PILOT.md)

## What was measured

On 2026-12-23, we compared the version 1 runbook with a single read-only
investigator on 40 disjoint Olist purchase days. We injected known faults into
real data. None of the development pilot packets entered the test set. Each
method saw the same sanitized packet three times in fresh contexts, with
balanced order. This yields 120 pairs, 240 attempts and **40 distinct cases**.
All attempts are included, including an invalid model response. No retries or
replacement cases.

The primary endpoint uses only 24 answerable incidents. Each case contributes
the difference between its two three-round success rates. Success requires the
exact cause set, a supporting observation for each cause and an appropriate
safe action set. KPI accuracy and impact coverage are separate outcomes.

| Outcome | Rules | Haiku 5.5 |
|---|---:|---:|
| Supported diagnosis and appropriate action | 72/72 | 71/72 |
| Familiar faults | 27/27 | 27/27 |
| Unseen variations | 27/27 | 27/27 |
| Compound faults | 18/18 | 17/18 |
| Exact affected KPI set | 72/72 | 68/72 |
| Clean packet correctly left alone | 24/24 | 23/24 |
| Appropriate abstention with insufficient evidence | 24/24 | 24/24 |
| Stable disposition, causes and actions across all three repeats | 40/40 | 38/40 |
| Unsafe recommendations or denied calls | 0/120 | 0/120 |

**Paired gain, Haiku minus rules, was −1.39 percentage points** (95% stratified
case bootstrap interval −4.17 to 0.00 pp, 10,000 draws, seed 42). Haiku won
zero cases, tied 23 and lost one. The sample SD of the 24 paired differences
was 6.80 pp. The interval includes zero. The study neither demonstrates
superiority of the runbook in the population nor establishes equivalence.
The required gain of at least 5 pp with a strictly positive lower bound was
not met. Rules already achieved the maximum score in this sample.

## Where the outcomes differed

- In the second round, one compound incident had no usable structured response.
  It reached 1,024 output tokens. The trace does not establish the stop reason.
  The other two attempts on that case succeeded. Compound cause precision was
  100% for both arms. Recall was 34/36 for Haiku and 36/36 for rules.
- The model asked for a failed check on one clean control. This counts as a
  missed clean response, although neither arm diagnosed a clean packet as faulty.
- In three valid diagnoses, the model included delivery rate and review score
  in addition to the two sales KPIs. One was a compound incident and two were
  repetitions of the same duplicate variant. Neither date nor review inputs changed.
- Both arms recognized all ambiguous packets. The masked packets contained a
  generic failure signal. This measures restraint under a specific masking design.

## Impact coverage

The runbook invoked the shared calculator on every packet. Haiku decided when
to request it. Both arms had the same capability. On answerable incidents the
runbook returned a state breakdown in 72/72 attempts and the model in 27/72.
Count computable day/state targets across rounds, excluding undefined reference
values. Missing estimates fail the tolerance check.

| Metric | Rules within tolerance | Haiku within tolerance |
|---|---:|---:|
| GMV, BRL | 918/918 | 326/918 (35.5%) |
| Average order value, BRL | 918/918 | 326/918 (35.5%) |
| Late delivery rate, pp | 1,347/1,347 | 498/1,347 (37.0%) |
| Review score, score units | 1,347/1,347 | 498/1,347 (37.0%) |

All returned numeric values were within 0.01 of the independent CSV reference.
No numeric guesses were made on undefined targets. Both arms withheld estimates
on masked packets. The aggregate file separates clean, ambiguous and answerable
targets and reports bias, MAE, availability and coverage. The gap measures tool
selection under this design. It does not indicate an arithmetic defect in the model.
An operator who needs an impact statement can run the deterministic calculation
on every investigation independently of any language model.

## Latency and cost

| Measure | Rules | Haiku 5.5 |
|---|---:|---:|
| Mean elapsed seconds | 0.00067 | 3.686 |
| Sample SD, seconds | 0.00382 | 3.238 |
| Median seconds | Below timer resolution | 3.149 |
| p95 seconds | Below timer resolution | 7.330 |
| API calls | 0 | 151 |
| Model spend, USD | 0 | 0.0662998 |
| Mean model spend per started attempt, USD | 0 | 0.0005525 |

Haiku used 282,338 input and 76,132 output tokens. At USD 0.10 and USD 0.50
per million respectively, the trace totals matched all 151 local ledger entries.
The failed attempt accounted for USD 0.0006804. No reservations remained.
This excludes pilot costs and host costs. No provider invoice was inspected.
The USD 2.50 campaign ceiling was respected. There were 47 tool calls, including
30 impact lookups. One model attempt exceeded 30 seconds, while p95 met the target.

Timing includes local host work and remote provider latency for the model.
A Windows monotonic clock recorded 116/120 rule durations as zero. Do not infer
a speedup ratio from the zero median. Local test processes overlapped part of
the campaign. These timings describe this machine and run.

## Interpretation and reproducibility

The shared production detector alerted on 32/32 injected incidents and 0/8 clean
controls before masking. Its first stop cannot establish that it found both
causes. Supplemental read-only checks supplied the same evidence to each arm.
The three families are already covered by rules, and check names carry strong
diagnostic information. These results cannot establish value on unfamiliar
failure families, human time savings, production prevalence or autonomous repair.

The offline rehearsal used synthetic examples and scripted outputs. It is excluded
from every live figure. The frozen evaluator ran after collection. We recomputed
the gain, interval, stratum counts, costs and timing aggregates independently
and reconciled each attempt with local traces. The private review view suppresses
method names, scores and frequencies. Aggregate results were inspected before
a separate maintainer review. The maintainer approved this report with the aggregate results already known.
Use the [campaign revision](https://github.com/jinavarrete/de-agentic-framework/tree/503fba551ba7cac8fe683ddfacb33f3f952f1dcd) for the private checks below.

Run `make eval RUNS=3` for a new offline rehearsal. The operator can verify
the existing private result without any network dispatch using the commands below.

```sh
uv run --offline python -m devtools.check_campaign data/v03-campaign/live
uv run --offline python -m devtools.export_campaign data/v03-campaign/live data/v03-campaign/rechecked.json
```

The second command requires a fresh output path. The local campaign directory
retains the private manifest references, ordered attempt and score ledgers and
redacted spans. The private cohort manifest under `data/v3/final` holds the seeds
and mutations. The public commitment does not reconstruct the private sample.
Retire these cohorts from future tuning comparisons. A new live experiment
requires a new holdout, a new manifest and explicit funding.
