"""Private eligibility checks and paired scheduling, never exposed to investigators."""

import json
import random
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations

from evals.packets import CHECKS, Packet

FAMILIES = ("schema_drift", "missing_seller", "duplicate_items")
QUOTAS = {"clean": 8, "familiar": 9, "variant": 9, "compound": 6, "ambiguous": 8}


@dataclass(frozen=True)
class Case:
    """Evaluator-only metadata. Capture the original first alert before masking."""

    key: str
    stratum: str
    causes: tuple[str, ...]
    cohort: tuple[str, ...]
    fingerprint: str
    first_alert: str | None
    packet: Packet
    reviewed: bool = False


@dataclass(frozen=True)
class Pair:
    """Both methods receive the same immutable packet, in balanced order."""

    key: str
    round_number: int
    rules_first: bool
    digest: str


def audit(development: Sequence[Case], test: Sequence[Case]) -> str:
    """Reject overlapping cohorts, reused observations and broken quotas."""
    seen: set[str] = set()
    orders: set[str] = set()
    for case in (*development, *test):
        if not re.fullmatch("[0-9a-f]{32}", case.key) or not case.cohort or not case.fingerprint:
            raise ValueError("Missing or invalid private identity")
        identities = {case.key, case.fingerprint, case.packet.digest()}
        if seen & identities or orders.intersection(case.cohort):
            raise ValueError("Split overlap")
        seen.update(identities)
        orders.update(case.cohort)
    if Counter(c.stratum for c in test) != QUOTAS:
        raise ValueError("Incorrect quotas")
    for c in test:
        if c.first_alert is not None and c.first_alert not in CHECKS:
            raise ValueError("Invalid detector code")
        if not set(c.causes) <= set(FAMILIES):
            raise ValueError("Unknown cause")
        if len(c.cohort) != len(set(c.cohort)):
            raise ValueError("Repeated order in cohort")
        if c.stratum == "ambiguous":
            if not c.causes or c.packet.checks != ("unknown",):
                raise ValueError("Invalid mask")
        elif c.stratum == "clean":
            if c.causes or c.packet.checks:
                raise ValueError("Invalid control")
        elif len(c.packet.checks) < len(c.causes) or "unknown" in c.packet.checks:
            raise ValueError("Insufficient observations")
    for group in ("familiar", "variant", "compound"):
        counts = Counter(tuple(sorted(c.causes)) for c in test if c.stratum == group)
        size = 2 if group == "compound" else 1
        if counts != {k: 4 - size for k in combinations(sorted(FAMILIES), size)}:
            raise ValueError("Unbalanced families")
    payload = [asdict(c) for c in sorted(test, key=lambda c: c.key)]
    return sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def seal(development: Sequence[Case], test: Sequence[Case]) -> str:
    """Only a human-reviewed registry can be sealed for evaluation."""
    if not all(c.reviewed for c in test):
        raise ValueError("Missing review")
    return audit(development, test)


def schedule(cases: Sequence[Case], seed: int) -> list[Pair]:
    """Shuffle within each round, with equal arm order in even-sized rounds."""
    rng = random.Random(seed)  # noqa: S311 - reproducible experimental design
    result: list[Pair] = []
    for number in range(1, 4):
        shuffled = sorted(cases, key=lambda c: c.key)
        rng.shuffle(shuffled)
        result.extend(
            Pair(c.key, number, i % 2 == 0, c.packet.digest()) for i, c in enumerate(shuffled)
        )
    return result


def detection(cases: Sequence[Case]) -> dict[str, int | float | None]:
    """Measure the original detector once, independently of diagnosis repetitions."""
    if len({c.key for c in cases}) != len(cases):
        raise ValueError("Repeated detector record")
    counts = Counter((bool(c.causes), c.first_alert is not None) for c in cases)
    tp, fp, fn, tn = (
        counts[a, b] for a, b in [(True, True), (False, True), (True, False), (False, False)]
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
    }
