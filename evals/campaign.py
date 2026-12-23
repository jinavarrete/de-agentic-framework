"""Serial paired campaign with a fixed, private split and one durable attempt log."""

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from typing import Any

from agents.benchmark import LIMIT, RATES
from agents.core.budget import Ledger
from agents.investigator import PROMPT
from agents.tools import Turn
from evals.freeze import verify_frozen
from evals.packets import Group, Packet
from evals.registry import Case, schedule, seal
from evals.reservation import digest
from evals.results import ARMS, KEYS, rubric, summarize

BASE = Path(__file__).resolve().parents[1]
SPEC = BASE / "specs/2026-12-22_v0.3-investigator"
PRIVATE = BASE / "data/v3/final"
WORK = BASE / "data/v03-campaign"
LOCK = SPEC / "campaign-lock.json"


def synthetic() -> list[Case]:
    """Forty invented packets for orchestration, no access to the private registry."""
    layout: list[tuple[str, tuple[str, ...]]] = [("clean", ())] * 8
    for label in ("familiar", "variant"):
        layout.extend((label, (k,)) for k in KEYS for _ in range(3))
    layout.extend(("compound", p) for p in combinations(KEYS, 2) for _ in range(2))
    layout.extend([("ambiguous", ("missing_seller",))] * 8)
    cases = []
    for i, (name, causes) in enumerate(layout, 1):
        checks = tuple(KEYS[k][0] for k in causes)
        missing = "schema_drift" in causes
        cents = None if missing else 500 if "duplicate_items" in causes else 0
        packet = (
            Packet(("unknown",), i)
            if name == "ambiguous"
            else Packet(
                checks,
                i,
                Decimal(5) if cents else None,
                missing,
                groups=(Group("SP", i, i, i, cents),),
            )
        )
        cases.append(
            Case(
                f"{i:032x}",
                name,
                causes,
                (str(i),),
                f"dev-{i}",
                checks[0] if checks else None,
                packet,
                True,
            )
        )
    seal([], cases)
    return cases


def dump(obj: object) -> str:
    """Canonical JSON with stable ordering of sets."""

    def convert(value: Any) -> Any:
        return sorted(value) if isinstance(value, frozenset) else str(value)

    return json.dumps(obj, default=convert, sort_keys=True, separators=(",", ":"))


def manifest(cases: Sequence[Case]) -> dict[str, Any]:
    """Bind the full campaign before inference without publishing case content."""
    paths = [
        SPEC / name for name in ("benchmark-lock.json", "protocol.md", "reservation-evidence.json")
    ]
    paths.extend(
        [
            BASE / "uv.lock",
            BASE / "orchestration/diagnostics.py",
            BASE / "devtools/check_campaign.py",
        ]
    )
    for package in ("evals", "agents"):
        paths.extend((BASE / package).rglob("*.py"))
    return {
        "approved": "Maintainer, 2026-12-23, Haiku 5.5, USD 2.50",
        "rates_nanos_per_token": asdict(RATES),
        "standard_global": True,
        "pricing": "https://platform.claude.com/docs/en/about-claude/pricing",
        "pricing_date": "2026-12-23",
        "limit_nanos": LIMIT,
        "effort": "low",
        "rounds": 3,
        "seed": 42,
        "timeout_seconds": 60,
        "max_calls": 3,
        "max_tools": 4,
        "tolerance": "0.01",
        "resamples": 10000,
        "rule_version": "1",
        "prompt": sha256(PROMPT.encode()).hexdigest(),
        "schema": sha256(dump(Turn.model_json_schema()).encode()).hexdigest(),
        "rubrics": sha256(dump({c.key: asdict(rubric(c)) for c in cases}).encode()).hexdigest(),
        "files": {p.relative_to(BASE).as_posix(): digest(p) for p in paths},
    }


def dispatch(folder: Path, cases: Sequence[Case], live: bool) -> None:
    """Send only visible packets to an isolated interpreter. Never retry an attempt."""
    lookup = {c.key: c.packet for c in cases}
    if live and (folder != WORK / "live" or json.loads(LOCK.read_text()) != manifest(cases)):
        raise ValueError("Campaign lock mismatch")
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "dispatch").write_text(digest(LOCK) if live else "offline", encoding="utf8")
    args = [sys.executable, "-I", "-m", "agents.benchmark"] + (["--live"] if live else [])
    with subprocess.Popen(  # noqa: S603 - isolated interpreter, fixed module, no shell
        args, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as proc:
        if proc.stdin is None or proc.stdout is None:
            raise RuntimeError("Worker pipes missing")
        try:
            with (folder / "attempts.jsonl").open("x", encoding="utf8") as log:
                for i, pair in enumerate(schedule(cases, 42), 1):
                    packet = lookup[pair.key]
                    payload = dump({**asdict(packet), "scripted": []})
                    for arm in ARMS if pair.rules_first else ARMS[::-1]:
                        proc.stdin.write(arm + " " + payload + "\n")
                        proc.stdin.flush()
                        row = json.loads(proc.stdout.readline())
                        if row["digest"] != pair.digest:
                            raise RuntimeError("Packet mismatch")
                        row.update(key=pair.key, round=pair.round_number, arm=arm)
                        log.write(dump(row) + "\n")
                        log.flush()
                        os.fsync(log.fileno())
                        if row["status"] in {
                            "usage_unknown",
                            "unresolved",
                            "unpriced",
                            "budget",
                            "accounting",
                            "unauthorized",
                            "timeout",
                            "provider_error",
                        }:
                            raise RuntimeError("Stopped for accounting or provider review")
                    if i % 10 == 0:
                        print(f"{i}/120 pairs recorded", flush=True)
        finally:
            proc.stdin.close()
    if proc.returncode:
        raise RuntimeError("Worker failure")


def main() -> None:
    """Default to an offline rehearsal. A live directory cannot be overwritten."""
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument(
        "--mode", choices=["offline", "freeze", "live", "report"], default="offline"
    )
    parser.add_argument("--runs", choices=[3], type=int, default=3)
    args = parser.parse_args()
    live = args.mode != "offline"
    if live:
        cases = verify_frozen(
            PRIVATE,
            BASE / "data/raw",
            BASE / "data/v3/review/index.html",
            SPEC / "benchmark-lock.json",
        ).cases
    else:
        cases = tuple(synthetic())
    if args.mode == "freeze":
        if not (WORK / "offline/report.json").exists():
            raise RuntimeError("Rehearse first")
        from devtools.check_campaign import check

        check(WORK / "offline")
        with LOCK.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(manifest(cases), sort_keys=True, indent=2) + "\n")
        print(digest(LOCK))
        return
    folder = WORK / ("live" if live else "offline")
    if not live and folder.exists():
        from tempfile import mkdtemp

        folder = Path(mkdtemp(dir=WORK, prefix="rehearsal-")) / "offline"
    if args.mode == "live" and not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        raise RuntimeError("No provider credential")
    if args.mode != "report":
        dispatch(folder, cases, live)
    if live and (
        (folder / "dispatch").read_text() != digest(LOCK)
        or manifest(cases) != json.loads(LOCK.read_text())
    ):
        raise RuntimeError("Campaign changed")
    report = summarize(folder, cases, PRIVATE if live else None)
    spent, pending = Ledger(folder / "usage.sqlite", ceiling=LIMIT).totals()
    if pending or spent > LIMIT or spent != round(report["agent"]["usd"] * 1e9):
        raise RuntimeError("Billing reconciliation failed")
    (folder / "report.json").write_text(dump(report) + "\n", encoding="utf8")
    print(folder, report["mode"], report["primary"], flush=True)


if __name__ == "__main__":
    main()
