"""Independently recompute paired gains, intervals, costs and latency from a private export."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from random import Random
from typing import Any


def percentile(values: list[float], fraction: float) -> float:
    """Linear interpolation between ordered observations."""
    data = sorted(values)
    pos = fraction * (len(values) - 1)
    return data[int(pos)] + (pos - int(pos)) * (data[math.ceil(pos)] - data[int(pos)])


def check(folder: Path) -> dict[str, Any]:
    """Replay numerical checks without importing the experiment or its scorer."""
    report = json.loads((folder / "report.json").read_text(encoding="utf8"))
    rows = [
        json.loads(line)
        for line in (folder / "scores.jsonl").read_text(encoding="utf8").splitlines()
    ]
    if len({(r["key"], r["round"], r["arm"]) for r in rows}) != 240 or len(rows) != 240:
        raise ValueError("Missing or duplicated attempts")
    diffs: dict[str, int] = defaultdict(int)
    strata = {}

    def same(actual: float, expected: float) -> None:
        if abs(actual - expected) > 1e-8:
            raise ValueError("Independent aggregate mismatch")

    for arm in ("rules", "agent"):
        subset = [r for r in rows if r["arm"] == arm]
        times = [r["elapsed"] for r in subset]
        same(len(times), 120)
        summary = report[arm]
        same(summary["seconds"]["p95"], percentile(times, 0.95))
        same(summary["seconds"]["p50"], percentile(times, 0.5))
        avg = sum(times) / 120
        same(summary["seconds"]["mean"], avg)
        same(summary["seconds"]["sd"], math.sqrt(sum((t - avg) ** 2 for t in times) / 119))
        same(summary["usd"], sum(r["input_tokens"] + 5 * r["output_tokens"] for r in subset) / 1e7)
        for label, (hits, total) in summary["strata"].items():
            selected = [r for r in subset if r["stratum"] == label]
            same(len(selected), total)
            same(sum(r["success"] for r in selected), hits)
        for r in subset:
            if r["stratum"] in {"clean", "ambiguous"}:
                continue
            if r["success"] != (r["exact"] and r["supported"] and r["appropriate"]):
                raise ValueError("Inconsistent primary indicator")
            diffs[r["key"]] += int(r["success"]) * (1 if arm == "agent" else -1)
            strata[r["key"]] = r["stratum"]
    same(len(diffs), 24)
    groups: dict[str, list[int]] = defaultdict(list)
    for key in sorted(diffs):
        groups[strata[key]].append(diffs[key])
    rng = Random(42)  # noqa: S311 - reproduce the registered bootstrap
    draws = [
        sum(g[int(rng.random() * len(g))] for g in groups.values() for _ in g) * 100 / 72
        for _ in range(10000)
    ]
    primary = report["primary"]
    same(primary["gain_pp"], sum(diffs.values()) * 100 / 72)
    same(primary["low_pp"], percentile(draws, 0.025))
    same(primary["high_pp"], percentile(draws, 0.975))
    return {"attempts": len(rows), "pairs": len(rows) // 2, "verified": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(check(parser.parse_args().folder))
