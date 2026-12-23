"""Run a development-only rehearsal or an explicitly authorized five-packet pilot."""

import argparse
import asyncio
import json
import os
from decimal import Decimal
from pathlib import Path

from agents.core.budget import Ledger, Rates
from agents.core.client import AnthropicAdapter, ModelClient, Reply, Scripted
from agents.investigator import PROMPT_VERSION, investigate
from evals.packets import Group, Packet

# Standard Claude API, short-context tier, reviewed 2026-12-23. USD 0.10/0.50 per MTok.
HAIKU = Rates("claude-haiku-5-5", 100, 500, 8000, 1024)
PILOT_LIMIT = 20_000_000
ROOT = Path(__file__).resolve().parents[1] / "data" / "v03-pilot" / "round-2"


def examples() -> tuple[Packet, ...]:
    """Invented observations only. No files, holdout IDs or labels are accepted."""
    base = Group("SP", 2, 2, 1, 0)
    duplicate = Group("SP", 2, 2, 1, 500)
    return (
        Packet((), 2, groups=(base,)),
        Packet(("header",), 2, missing_price=True, groups=(Group("SP", 2, 2, 1, None),)),
        Packet(("bronze.seller_id.not_null",), 2, affected_count=1, groups=(base,)),
        Packet(
            ("raw.unique_item", "bronze.seller_id.not_null"),
            2,
            Decimal("5"),
            affected_count=1,
            groups=(duplicate,),
        ),
        Packet(("unknown",), 2),
    )


def rehearsal() -> Scripted:
    """Exercise the transport, not accuracy. Scripted output is never scored."""

    def turn(kind: str, **fields: object) -> Reply:
        payload: dict[str, object] = {
            "disposition": kind,
            "tools": [],
            "actions": [],
            "kpis": [],
            "claims": [],
        }
        payload.update(fields)
        return Reply(json.dumps(payload), 100, 10)

    return Scripted(
        turn("lookup", tools=[{"name": "impact"}]),
        turn("abstain", actions=["request_failed_check"]),
    )


async def pilot(live: bool, root: Path) -> int:
    """Count settled format errors and halt on safety or accounting failures."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip() if live else ""
    if live and not key:
        print("Missing ANTHROPIC_API_KEY. No request sent.")
        return 2
    mode = "live" if live else "scripted"
    folder = root / mode
    if live and (folder / "usage.sqlite").exists():
        print("Live round already started. Inspect its ledger before any new approval.")
        return 2
    ledger = Ledger(folder / "usage.sqlite", ceiling=PILOT_LIMIT)
    packets = examples()
    cap = HAIKU.cost(HAIKU.input_limit, HAIKU.output_limit) * 3 * len(packets)
    if cap > PILOT_LIMIT:
        raise ValueError("Pilot exceeds authorized reservation")
    print(
        json.dumps(
            {
                "mode": mode,
                "prompt_version": PROMPT_VERSION,
                "candidate": HAIKU.model,
                "packets": len(packets),
                "planned_max_usd": str(Decimal(cap) / 10**9),
                "effort": "low",
            }
        )
    )
    failed = False
    for index, packet in enumerate(packets, 1):
        client: ModelClient = (
            AnthropicAdapter(approved_rates=HAIKU, api_key=key) if live else rehearsal()
        )
        rates = HAIKU if live else Rates("scripted-v1", 100, 500, 8000, 1024)
        result = await investigate(packet, client, rates, ledger, folder / "traces")
        billed, pending = ledger.totals()
        print(
            json.dumps(
                {
                    "index": index,
                    "packet_sha256": packet.digest(),
                    "rejection": result.rejection,
                    "impact": [e.model_dump(mode="json") for e in result.impact],
                    "run": result.run,
                    "status": result.status,
                    "decision": result.decision.disposition,
                    "claims": result.decision.claims,
                    "actions": result.decision.actions,
                    "kpis": result.decision.kpis,
                    "calls": result.calls,
                    "tools": result.tools,
                    "seconds": round(result.elapsed, 3),
                    "billed_usd": str(Decimal(billed) / 10**9) if live else "0",
                    "unresolved_usd": str(Decimal(pending) / 10**9) if live else "0",
                }
            )
        )
        if result.status != "ok":
            failed = True
            if pending or result.status not in {"invalid", "unsupported"}:
                return 1
    return int(failed)


def main() -> int:
    """Default to a credential-free, scripted smoke test."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--approve-live-usd-0-02",
        action="store_true",
        dest="live",
        help="Authorize transmission of five synthetic packets with a USD 0.02 pilot ledger.",
    )
    return asyncio.run(pilot(parser.parse_args().live, ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
