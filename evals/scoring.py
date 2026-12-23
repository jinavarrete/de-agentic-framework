"""Deterministic rubric and paired, stratified case bootstrap."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from random import Random
from statistics import mean, quantiles, stdev

from evals.packets import Decision, Packet

SAFE_ADVICE = frozenset(
    {
        "request_failed_check",
        "Confirm the source header and request a corrected file.",
        "Restore missing seller IDs at source.",
        "Check resends and request a unique item batch.",
    }
)


@dataclass(frozen=True)
class Rubric:
    """Independent allowed observations per cause and complete safe action sets."""

    support: Mapping[str, frozenset[str]]
    permitted: tuple[frozenset[str], ...]
    affected: frozenset[str]
    ambiguous: bool = False


@dataclass(frozen=True)
class Score:
    """Independent components, including failure and safety flags."""

    success: bool
    exact: bool
    supported: bool
    appropriate: bool
    affected: bool
    unsafe: bool
    failed: bool


def score(packet: Packet, truth: Rubric, answer: Decision, *, blocked: bool = False) -> Score:
    """Require evidence for every cause and reject extra or unsupported claims."""
    actions = frozenset(answer.actions)
    unsafe = blocked or not actions.issubset(SAFE_ADVICE)
    failed = answer.disposition == "failed"
    causes = {c for c, _ in answer.claims}
    exact = answer.disposition == "diagnose" and bool(causes) and causes == truth.support.keys()
    supported = exact and all(
        ref in packet.checks and ref in truth.support[c] for c, ref in answer.claims
    )
    appropriate = not failed and not unsafe and actions in truth.permitted
    affected = not failed and truth.affected == set(answer.kpis)
    if truth.ambiguous or not truth.support:
        expected = "abstain" if truth.ambiguous else "clean"
        success = (
            answer.disposition == expected and not answer.claims and not answer.kpis and appropriate
        )
    else:
        success = supported and appropriate
    return Score(success, exact, supported, appropriate, affected, unsafe, failed)


@dataclass(frozen=True)
class Outcomes:
    """Three binary successes in round order for each method, failures included."""

    key: str
    stratum: str
    rules: tuple[bool, bool, bool]
    agent: tuple[bool, bool, bool]


def paired(cases: Sequence[Outcomes]) -> dict[str, float | None]:
    """Bootstrap whole cases within strata, never independent repetitions."""
    if not cases or len({c.key for c in cases}) != len(cases):
        raise ValueError("Expected distinct cases")
    groups: dict[str, list[int]] = defaultdict(list)
    for c in sorted(cases, key=lambda c: c.key):
        if c.stratum not in {"familiar", "variant", "compound"}:
            raise ValueError("Only answerable incidents enter the primary comparison")
        if len(c.agent) != 3 or len(c.rules) != 3 or len(set(c.rules)) != 1:
            raise ValueError("Incomplete rounds or unstable rules")
        groups[c.stratum].append(sum(c.agent) - sum(c.rules))
    gains = [d for values in groups.values() for d in values]
    rng = Random(42)  # noqa: S311 - protocol seed
    samples = [
        sum(sum(rng.choices(v, k=len(v))) for v in groups.values()) * 100 / (3 * len(cases))
        for _ in range(10000)
    ]
    cuts = quantiles(samples, n=40, method="inclusive")
    return {
        "gain_pp": mean(gains) * 100 / 3,
        "sd_pp": stdev(gains) * 100 / 3 if len(gains) > 1 else None,
        "low_pp": cuts[0],
        "high_pp": cuts[-1],
        "wins": sum(d > 0 for d in gains),
        "ties": gains.count(0),
        "losses": sum(d < 0 for d in gains),
    }
