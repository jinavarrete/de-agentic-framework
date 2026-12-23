"""Local, pre-evaluation split audit. Never run an investigator or publish labels."""

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from devtools.reconcile import rows
from evals.impact import oracle
from evals.observations import observe
from evals.registry import QUOTAS, Case, audit, schedule
from ingestion.sources import FILES
from simulator.replay import REFERENCE, _split

FAMILIES = {"drift": "schema_drift", "duplicates": "duplicate_items", "nulls": "missing_seller"}
SIGNALS = {
    "header": "schema_drift",
    "raw.unique_item": "duplicate_items",
    "bronze.seller_id.not_null": "missing_seller",
}


def digest(path: Path) -> str:
    """Bind an input without disclosing its contents."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class Reservation:
    """Private cases and a separate aggregate receipt for review."""

    cases: tuple[Case, ...]
    report: dict[str, Any]

    def review(self) -> list[dict[str, Any]]:
        """Exclude day, mutation, ground truth, raw keys and detector result."""
        return [
            {"id": c.key, "digest": c.packet.digest(), "packet": asdict(c.packet)}
            for c in sorted(self.cases, key=lambda x: x.key)
        ]


def reserve(root: Path, source: Path, excluded: Sequence[Case] = ()) -> Reservation:
    """Audit local staged candidates, their matching source cohorts and first stops."""
    manifest = root / "private.json"
    configs = json.loads(manifest.read_text(encoding="utf8"))["cases"]
    dates = [c["day"] for c in configs]
    if len(set(dates)) != 40 or len(dates) != 40 or any(not d.startswith("2017-") for d in dates):
        raise ValueError("Expected 40 separate 2017 cohorts")
    pristine = _split(source, dates)
    refs = {k: digest(source / FILES[k]) for k in REFERENCE}
    by_day = {d: {r["order_id"] for r in b["orders"]} for d, b in pristine.items()}
    previous = set()
    for row in rows(source, "orders"):
        day = row["order_purchase_timestamp"][:10]
        if day in {"2018-01-01", "2018-01-02", "2018-01-03"}:
            previous.add(row["order_id"])
    cases = []
    groups = 0
    structural: dict[str, set[tuple[str, ...]]] = {name: set() for name in FAMILIES.values()}
    familiar = set()
    for cfg in configs:
        key = cfg["key"]
        if len(key) != 32 or not key.isalnum():
            raise ValueError("Invalid identifier")
        folder = root / key
        clean, bad = folder / "clean", folder / "candidate"
        orders = tuple(sorted(by_day[cfg["day"]]))
        if previous.intersection(orders) or not orders:
            raise ValueError("Development leakage or empty cohort")
        for table, expected in pristine[cfg["day"]].items():
            if list(rows(clean, table)) != expected:
                raise ValueError("Clean twin differs from source")
            if table != "order_items" and list(rows(bad, table)) != expected:
                raise ValueError("Unexpected change outside item lines")
        if any(digest(bad / FILES[k]) != ref for k, ref in refs.items()):
            raise ValueError("Reference table changed")
        if not {r["order_id"] for r in rows(bad, "order_items")} <= by_day[cfg["day"]]:
            raise ValueError("Unexpected item key outside cohort")
        record = json.loads((folder / "detector.json").read_text(encoding="utf8"))
        first = record["check"] if record is not None else None
        group = cfg["group"]
        truth = tuple(sorted(FAMILIES[m] for m in cfg["mutations"]))
        observed = observe(bad, None)
        if tuple(sorted(SIGNALS[check] for check in observed.checks)) != truth:
            raise ValueError("Independent evidence disagrees with injected faults")
        if group == "familiar":
            familiar.add(observed.signals)
        if group == "variant":
            structural[truth[0]].add(observed.signals)
        packet = observe(bad, first, mask=group == "ambiguous")
        if group == "ambiguous" and (
            packet.groups or packet.signals or packet.affected_count is not None
        ):
            raise ValueError("Inference channel left open")
        targets = oracle(clean, bad)
        if set(targets) != {(cfg["day"], g.state) for g in observed.groups}:
            raise ValueError("Target grain mismatch")
        groups += len(targets)
        fingerprint = digest(bad / FILES["order_items"])
        cases.append(Case(key, group, truth, orders, fingerprint, first, packet))
    if any(
        familiar.intersection(signatures) or len(signatures) != 3
        for signatures in structural.values()
    ):
        raise ValueError("Insufficient distinct variant structures")
    commitment = audit(excluded, cases)
    pairs = schedule(cases, 42)
    if len(pairs) != 120 or Counter(p.key for p in pairs) != Counter({c.key: 3 for c in cases}):
        raise ValueError("Invalid paired schedule")
    return Reservation(
        tuple(cases),
        {
            "status": "pending_human_review",
            "registry_sha256": commitment,
            "manifest_sha256": digest(manifest),
            "source_sha256": {f: digest(source / f) for f in FILES.values()},
            "cases": len(cases),
            "strata": QUOTAS,
            "distinct_orders": sum(len(c.cohort) for c in cases),
            "day_state_groups": groups,
            "pairs_planned": len(pairs),
            "investigator_attempts": 0,
        },
    )
