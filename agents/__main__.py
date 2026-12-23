"""Offline worker. Read a sanitized packet and scripted development replies from stdin."""

import asyncio
import json
import sys
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from agents.core.budget import Ledger, Rates
from agents.core.client import Reply, Scripted
from agents.investigator import investigate
from evals.packets import Group, Packet


class Aggregate(BaseModel):
    """Allowlisted aggregate columns for one state."""

    model_config = ConfigDict(extra="forbid", strict=True)
    state: str
    orders: int
    delivered: int
    reviews: int
    extra_cents: int | None


class Envelope(BaseModel):
    """No free-form review, label, private file path or credential fields."""

    model_config = ConfigDict(extra="forbid", strict=True)
    checks: list[str]
    orders: int
    signals: list[str] = []
    missing_price: bool = False
    affected_count: int | None = None
    repeated_brl: Decimal | None = None
    groups: list[Aggregate] = []
    scripted: list[str]

    def packet(self) -> Packet:
        """Validate all observations at the worker boundary."""
        return Packet(
            tuple(self.checks),
            self.orders,
            self.repeated_brl,
            self.missing_price,
            self.affected_count,
            tuple(Group(**g.model_dump()) for g in self.groups),
            tuple(self.signals),
        )


def main() -> int:
    """Run exactly one offline attempt. Never accept a model or a path via stdin."""
    try:
        raw = sys.stdin.buffer.read(65537)
        if len(raw) > 65536:
            raise ValueError("Oversize")
        envelope = Envelope.model_validate_json(raw)
        packet = envelope.packet()
    except (ValidationError, ValueError, TypeError):
        print(json.dumps({"status": "invalid_input"}))
        return 2
    if any(
        module in sys.modules
        for module in ("evals.scoring", "evals.registry", "evals.impact", "evals.reservation")
    ):
        print(json.dumps({"status": "isolation_error"}))
        return 2
    data = Path("data")
    client = Scripted(*(Reply(text, 100, 10) for text in envelope.scripted))
    result = asyncio.run(
        investigate(
            packet,
            client,
            Rates("scripted-v1", 100, 200, 16000, 512),
            Ledger(data / "offline" / "usage.sqlite"),
        )
    )
    output = asdict(result)
    output["impact"] = [item.model_dump(mode="json") for item in result.impact]
    output["mode"] = "scripted"
    print(json.dumps(output))
    return 0 if result.status == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
