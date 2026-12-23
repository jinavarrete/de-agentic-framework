"""Verify a reviewed reservation before sealing or loading a private benchmark."""

import json
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

from evals.registry import schedule, seal
from evals.reservation import Reservation, reserve
from evals.review import render


def verified(reservation: Reservation, receipt: Path, review: Path) -> dict[str, str]:
    """Bind approval to the exact source, packets, masks and original detector results."""
    expected = json.loads(receipt.read_text(encoding="utf8"))
    if any(expected.get(k) != v for k, v in reservation.report.items()):
        raise ValueError("Reservation changed since review")
    if render(reservation) != review.read_text(encoding="utf8"):
        raise ValueError("Review page changed")
    approved = [replace(c, reviewed=True) for c in reservation.cases]
    pairs = [asdict(p) for p in schedule(approved, 42)]
    return {
        "registry_sha256": seal([], approved),
        "schedule_sha256": sha256(json.dumps(pairs, sort_keys=True).encode()).hexdigest(),
        "review_sha256": sha256(render(reservation).encode()).hexdigest(),
    }


def verify_frozen(root: Path, source: Path, review: Path, record: Path) -> Reservation:
    """Fail closed on a changed commitment before releasing cases to an evaluator."""
    result = reserve(root, source)
    frozen = json.loads(record.read_text(encoding="utf8"))
    actual = verified(result, record.with_name("reservation-evidence.json"), review)
    if frozen.get("status") != "approved" or frozen.get("commitments") != actual:
        raise ValueError("Benchmark seal mismatch")
    return Reservation(tuple(replace(c, reviewed=True) for c in result.cases), result.report)
