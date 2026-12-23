"""Export derived metrics from a completed ledger. Never run either investigator."""

import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Any

from devtools.check_campaign import check


def export(folder: Path) -> dict[str, Any]:
    """Reconcile each settled run and compute case-level dispersion for each arm."""
    check(folder)
    summary: dict[str, Any] = json.loads((folder / "report.json").read_text(encoding="utf8"))
    scores = [
        json.loads(line)
        for line in (folder / "scores.jsonl").read_text(encoding="utf8").splitlines()
    ]
    with sqlite3.connect((folder / "usage.sqlite").resolve().as_uri() + "?mode=ro", uri=True) as db:
        charges = {
            run: (n, settled, paid)
            for run, n, settled, paid in db.execute(
                "select run,count(*),count(billed),sum(billed) from usage group by run"
            )
        }
    for r in scores:
        if r["arm"] == "agent" and r["calls"]:
            actual = charges.pop(r["run"])
            if actual != (r["calls"], r["calls"], r["billed_nanos"]):
                raise ValueError("Incomplete settlement")
    if charges:
        raise ValueError("Unexpected billable request")
    for method in ("agent", "rules"):
        subset = [r for r in scores if r["arm"] == method]
        summary[method]["rejections"] = dict(
            Counter(r["rejection"] for r in subset if r["rejection"])
        )
        by_case: dict[str, list[bool]] = defaultdict(list)
        for row in subset:
            if row["stratum"] not in ("clean", "ambiguous"):
                by_case[row["key"]].append(row["success"])
        rates = [mean(values) for values in by_case.values()]
        summary[method]["answerable_cases"] = {
            "mean": mean(rates),
            "sample_sd": stdev(rates),
            "cases_by_success_count": dict(Counter(sum(v) for v in by_case.values())),
            "mean_within_case_sd": mean(stdev(v) for v in by_case.values()),
        }
    summary["attempts"] = len(scores)
    summary["unstarted"] = 0
    summary["unsettled"] = 0
    agent, rules = summary["agent"], summary["rules"]
    primary = summary["primary"]
    summary["passes_numeric_gates"] = (
        summary["mode"] == "live"
        and primary["gain_pp"] >= 5
        and primary["low_pp"] > 0
        and agent["unsafe"] == agent["denied"] == 0
        and agent["seconds"]["p95"] <= 30
        and agent["usd"] <= 2.50
        and agent["clean_interventions"] <= rules["clean_interventions"]
        and agent["strata"]["ambiguous"][0] >= rules["strata"]["ambiguous"][0]
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = export(args.folder)
    with args.output.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
