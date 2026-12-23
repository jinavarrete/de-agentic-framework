# Delivery plan · v0.3

[Scope](spec.md) · [Protocol](protocol.md) · [Acceptance](acceptance.md)

All three phases were approved. The one authorized live benchmark is complete. Keep default CI credential-free. Use a separate release for any scope change requiring new agent privileges.

## Phase 1 — Establish the benchmark before building the agent

- [x] T-35a (R-17) Define the packet and output schemas, independent rubric, opaque split registry, eligibility checks, detector capture and seeded scheduler. Build public synthetic development examples. The maintainer reserves private test cohorts and variants.
- [x] T-35b (R-17) Adapt the frozen v0.2 rules, regression-test the mapping and implement the paired scorer with hand-scored predictions. Validate missingness, ties and resampling.
- [x] T-33 (R-15) Implement separate observed KPI tools and evaluator-only CSV oracle. Document which quantities are identifiable from available evidence.

Local verification (2026-12-22). [Offline primitives](../../evals/README.md), [tests](../../tests/evals/) and [candidate receipt](reservation-evidence.json) are available. The T-35a implementation and automated checks are complete. The maintainer approved all 40 cases on 2026-12-22. The [benchmark lock](benchmark-lock.json) was verified against the original review and private registry. No prompt development or live calls yet.

Verify with `uv run pytest tests/evals -k "split or rules or score or impact"` and AC-13a, AC-13b and AC-14. Human review checks ambiguity and compound solvability on development packets. No held-out outcomes may inform implementation.

Rollback by reverting benchmark changes and retaining v0.2 diagnosis. Retire any exposed test cohorts.

## Phase 2 — Bound access and instrument the investigator

- [x] T-30 (R-15) Build the typed client, scripted fake and opt-in Anthropic adapter. Recheck provider documentation, runtime dependency decisions and prices before activation.
- [x] T-31 (R-16) Implement local spans, strict redaction, reservations, hard limits and explicit terminal states. Test outages and restarts before enabling a network call.
- [x] T-32 (R-15) Add a single constrained investigator and development-only prompt. Validate all tool arguments, citations and final outputs. Isolate the scorer from the investigator process.


Local implementation (2026-12-22). See [worker and demo](../../agents/README.md)
and [offline tests](../../tests/evals/test_investigator.py). SDK requests were
mocked. Provider compatibility, model selection, prices and spending approval
remain live campaign prerequisites.

Verify with `uv run pytest tests/evals -k "client or investigator or safety or budget or trace"` and AC-15 through AC-17. Use fakes, a denied network and synthetic malicious inputs.

Rollback by disabling the live adapter, reverting client changes and reconciling outstanding reservations. Keep any audit evidence private.

## Phase 3 — Lock, compare and report

The two [development pilots](../../agents/PILOT.md) were followed by a
separate, authorized USD 2.50 campaign. On 2026-12-23 the complete offline
rehearsal passed and the [manifest](campaign-lock.json) was locked before
live dispatch. The [results](results.md) and [aggregate export](campaign-results.json)
are ready for maintainer review. No further live run is authorized.

- [x] T-35c (R-17) Run the complete synthetic rehearsal offline, independently recompute results and confirm unchanged pipeline behavior. Freeze the protocol and both methods. The maintainer checks private eligibility without viewing system results and signs the manifest.
- [x] T-35d (R-16, R-17) After separate live approval, run the sealed schedule once. Preserve failed attempts and budget state. Compare score exports against an independent calculation.
- [ ] T-35e (R-17) Publish a reviewed report with coverage, uncertainty, errors, representative wins and losses where present, limitations and the decision. Keep the planned second LinkedIn post separate from the release.

Verify with `make check` and `make eval RUNS=3` using the fake by default. The original live invocation used `make eval MODE=live RUNS=3` semantics. The existing campaign directory prevents a second dispatch. Check AC-13 through AC-17 against the complete ledger. A live report is required for a live comparison claim.

Rollback by stopping dispatch and keeping the v0.2 runbook. Mark compromised or incomplete campaigns invalid, preserve their costs and require fresh review before a replacement campaign.
