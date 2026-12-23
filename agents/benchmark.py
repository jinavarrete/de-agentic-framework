"""Isolated benchmark worker. Only sanitized packets cross stdin."""

import asyncio
import json
import os
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from agents.__main__ import Envelope
from agents.core.budget import Ledger
from agents.core.client import AnthropicAdapter, ModelClient
from agents.investigator import investigate
from agents.pilot import HAIKU, rehearsal
from agents.tools import reported_impact
from evals.packets import Packet, rules

LIMIT = 2_500_000_000
RATES = replace(HAIKU, input_limit=32_000)


async def attempt(
    packet: Packet, arm: str, live: bool, folder: Path, ledger: Ledger
) -> dict[str, Any]:
    """Create a fresh investigator and record one terminal outcome."""
    start = time.monotonic()
    if arm == "rules":
        result = {
            "decision": asdict(rules(packet)),
            "status": "ok",
            "denied": False,
            "billed_nanos": 0,
            "calls": 0,
            "tools": 0,
            "run": None,
            "rejection": None,
        }
        impact = reported_impact(packet, True)
    elif arm == "agent":
        client: ModelClient = (
            AnthropicAdapter(approved_rates=RATES, api_key=os.environ["ANTHROPIC_API_KEY"].strip())
            if live
            else rehearsal()
        )
        rates = RATES if live else replace(RATES, model="scripted-v1")
        response = await investigate(packet, client, rates, ledger, folder / "traces")
        result = asdict(response)
        impact = response.impact
    else:
        raise ValueError("Unknown arm")
    result["elapsed"] = time.monotonic() - start
    result["impact"] = [item.model_dump(mode="json") for item in impact]
    result["digest"] = packet.digest()
    return result


async def worker() -> None:
    """Only a fixed, one-shot campaign directory can launch a live worker."""
    folder = Path.cwd()
    live = sys.argv[1:] == ["--live"]
    if live and not (folder / "dispatch").is_file():
        raise RuntimeError("No approved dispatch")
    if any(
        name in sys.modules
        for name in ("evals.scoring", "evals.registry", "evals.impact", "evals.reservation")
    ):
        raise RuntimeError("Scorer imported")
    ledger = Ledger(folder / "usage.sqlite", ceiling=LIMIT)
    for line in sys.stdin:
        arm, body = line.split(" ", 1)
        envelope = Envelope.model_validate_json(body)
        if envelope.scripted:
            raise ValueError("Unexpected script")
        result = await attempt(envelope.packet(), arm, live, folder, ledger)
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    asyncio.run(worker())
