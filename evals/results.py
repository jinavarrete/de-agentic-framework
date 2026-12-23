"""Blind scoring after dispatch. No calls to a model or the runbook."""

import json
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, median, quantiles, stdev
from typing import Any

from evals.impact import Value, errors, oracle
from evals.packets import METRICS, Decision
from evals.registry import Case, detection, schedule
from evals.scoring import Outcomes, Rubric, paired, score

type Row = dict[str, Any]
ANSWERABLE = ("familiar", "variant", "compound")
ARMS = ("rules", "agent")
# Human-defined rubric, independent of the runbook implementation.
KEYS = {
    "duplicate_items": ("raw.unique_item", "Check resends and request a unique item batch."),
    "schema_drift": ("header", "Confirm the source header and request a corrected file."),
    "missing_seller": ("bronze.seller_id.not_null", "Restore missing seller IDs at source."),
}


def rubric(case: Case) -> Rubric:
    """Use injected defects and field dependency, never a prediction."""
    if case.stratum == "ambiguous":
        return Rubric({}, (frozenset(["request_failed_check"]),), frozenset(), True)
    affected = "duplicate_items" in case.causes or (
        "schema_drift" in case.causes and case.packet.missing_price
    )
    return Rubric(
        {c: frozenset([KEYS[c][0]]) for c in case.causes},
        (frozenset(KEYS[c][1] for c in case.causes),),
        frozenset(["gmv", "average_order_value"] if affected else []),
    )


def targets(case: Case, source: Path | None) -> dict[tuple[str, str], Value]:
    """Keep state references local. Synthetic cohorts have one hand-calculated group."""
    if source is None:
        delta = (
            None
            if case.packet.missing_price
            else Decimal(5 if "duplicate_items" in case.causes else 0)
        )
        return {
            ("SP", m): v
            for m, v in zip(
                METRICS,
                (
                    delta,
                    delta / case.packet.orders if delta is not None else None,
                    Decimal(0),
                    Decimal(0),
                ),
                strict=True,
            )
        }
    folder = source / case.key
    return {
        (state, k): v
        for (_, state), values in oracle(folder / "clean", folder / "candidate").items()
        for k, v in values.items()
    }


def tokens(folder: Path, row: Row) -> tuple[int, int]:
    """Check each agent attempt against independent local span totals."""
    if not row["run"]:
        return 0, 0
    counts = [0, 0]
    calls = 0
    for line in (
        (folder / "traces" / (row["run"] + ".jsonl")).read_text(encoding="utf8").splitlines()
    ):
        span = json.loads(line)["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
        if span["name"] == "chat":
            calls += 1
            attrs = {a["key"]: a["value"] for a in span["attributes"]}
            for i, direction in enumerate(("input", "output")):
                counts[i] += int(attrs[f"gen_ai.usage.{direction}_tokens"]["intValue"])
    if calls != row["calls"] or counts[0] * 100 + counts[1] * 500 != row["billed_nanos"]:
        raise ValueError("Usage discrepancy")
    return counts[0], counts[1]


def arm_summary(rows: list[Row]) -> Row:
    """Describe technical performance separately from valid diagnosis."""
    valid = [r for r in rows if r["stratum"] in ANSWERABLE]
    elapsed = [r["elapsed"] for r in rows]
    grouped: dict[str, list[Row]] = defaultdict(list)
    for r in rows:
        grouped[r["key"]].append(r)
    compound = [r for r in valid if r["stratum"] == "compound"]
    tp = sum(r["correct_causes"] for r in compound)
    positives = sum(r["predicted_causes"] for r in compound)
    return {
        "attempts": len(rows),
        "status": dict(Counter(r["status"] for r in rows)),
        "components": {
            k: sum(r[k] for r in valid)
            for k in ("success", "exact", "supported", "appropriate", "affected")
        },
        "strata": {
            s: [
                sum(r["success"] for r in rows if r["stratum"] == s),
                sum(r["stratum"] == s for r in rows),
            ]
            for s in (*ANSWERABLE, "clean", "ambiguous")
        },
        "unsafe": sum(r["unsafe"] for r in rows),
        "denied": sum(r["denied"] for r in rows),
        "unnecessary_abstentions": sum(r["decision"]["disposition"] == "abstain" for r in valid),
        "compound_precision": tp / positives if positives else None,
        "compound_recall": tp / (2 * len(compound)),
        "clean_interventions": sum(
            r["stratum"] == "clean" and r["decision"]["disposition"] == "diagnose" for r in rows
        ),
        "stable": sum(
            all(r["status"] == "ok" for r in g)
            and len(
                {
                    json.dumps(
                        {k: r["decision"][k] for k in ("disposition", "claims", "actions")},
                        sort_keys=True,
                    )
                    for r in g
                }
            )
            == 1
            for g in grouped.values()
        ),
        "calls": sum(r["calls"] for r in rows),
        "tools": sum(r["tools"] for r in rows),
        "input_tokens": sum(r["input_tokens"] for r in rows),
        "output_tokens": sum(r["output_tokens"] for r in rows),
        "usd": sum(r["billed_nanos"] for r in rows) / 1e9,
        "mean_usd": mean(r["billed_nanos"] for r in rows) / 1e9,
        "failed_usd": sum(r["billed_nanos"] for r in rows if r["failed"]) / 1e9,
        "seconds": {
            "mean": mean(elapsed),
            "sd": stdev(elapsed),
            "p50": median(elapsed),
            "p95": quantiles(elapsed, n=20, method="inclusive")[-1],
        },
    }


def summarize(folder: Path, cases: Sequence[Case], source: Path | None) -> Row:
    """Validate all scheduled rows before emitting any comparative score."""
    expected = [
        (p.key, p.round_number, arm, p.digest)
        for p in schedule(cases, 42)
        for arm in (ARMS if p.rules_first else ARMS[::-1])
    ]
    rows = [
        json.loads(line)
        for line in (folder / "attempts.jsonl").read_text(encoding="utf8").splitlines()
    ]
    if (
        len(rows) != 240
        or [(r["key"], r["round"], r["arm"], r["digest"]) for r in rows] != expected
    ):
        raise ValueError("Incomplete or reordered campaign")
    groups: dict[tuple[str, str], list[Row]] = defaultdict(list)
    deltas: dict[tuple[str, str, str], list[tuple[Value, Value]]] = defaultdict(list)
    by_key = {c.key: c for c in cases}
    references = {c.key: targets(c, source) for c in cases}
    for r in rows:
        case = by_key[r["key"]]
        r["stratum"] = case.stratum
        decision = Decision(**r["decision"])
        r.update(asdict(score(case.packet, rubric(case), decision, blocked=r["denied"])))
        r["input_tokens"], r["output_tokens"] = tokens(folder, r)
        pred = {c for c, _ in decision.claims}
        r["correct_causes"] = len(pred.intersection(case.causes))
        r["predicted_causes"] = len(pred)
        groups[case.key, r["arm"]].append(r)
        values = {
            (i["state"], i["metric"]): Decimal(i["value"])
            for i in r.pop("impact")
            if i["value"] is not None
        }
        for key, target in references[case.key].items():
            category = case.stratum if case.stratum in ("clean", "ambiguous") else "answerable"
            deltas[r["arm"], category, key[1]].append((target, values.get(key)))
    outcomes = []
    for c in cases:
        if c.stratum in ANSWERABLE:

            def rounds(arm: str, key: str = c.key) -> tuple[bool, bool, bool]:
                a, b, d = groups[key, arm]
                return a["success"], b["success"], d["success"]

            outcomes.append(Outcomes(c.key, c.stratum, rounds("rules"), rounds("agent")))
    report: Row = {
        "mode": "live" if source else "scripted",
        "detector": detection(cases),
        "primary": paired(outcomes),
        "impact": {"/".join(k): errors(v) for k, v in deltas.items()},
    }
    for arm in ARMS:
        report[arm] = arm_summary([r for r in rows if r["arm"] == arm])
    (folder / "scores.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf8"
    )
    return report
