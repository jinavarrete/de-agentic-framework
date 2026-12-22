"""Investigator-visible data only. Never pass a private case to either arm."""

import json
import re
from dataclasses import asdict, dataclass
from decimal import Decimal
from hashlib import sha256
from typing import Literal

from orchestration.diagnostics import diagnose

type Disposition = Literal["clean", "diagnose", "abstain", "failed"]
CHECKS = ("header", "bronze.seller_id.not_null", "raw.unique_item", "unknown")
SIGNALS = frozenset(
    {
        "column_added",
        "column_removed",
        "price_missing",
        "freight_missing",
        "consecutive_nulls",
        "multi_item_nulls",
        "scattered_nulls",
        "whole_order_nulls",
        "partial_order_nulls",
        "multiple_copies",
        "whole_order_repeat",
        "prefix_repeat",
        "scattered_repeats",
    }
)
METRICS = ("gmv", "average_order_value", "late_delivery_rate", "review_score")


@dataclass(frozen=True)
class Group:
    """One state within a single purchase day. No customer or order keys."""

    state: str
    orders: int
    delivered: int
    reviews: int
    extra_cents: int | None

    def __post_init__(self) -> None:
        if not re.fullmatch("[A-Z]{2}", self.state):
            raise ValueError("Invalid state")
        counts = (self.orders, self.delivered, self.reviews)
        if (
            any(type(v) is not int or v < 0 for v in counts)
            or not self.orders > 0
            or self.delivered > self.orders
        ):
            raise ValueError("Invalid denominator")
        if self.extra_cents is not None and (
            type(self.extra_cents) is not int or self.extra_cents < 0
        ):
            raise ValueError("Invalid cents")


@dataclass(frozen=True)
class Packet:
    """One cohort's ordered failures and bounded, sanitized observations."""

    checks: tuple[str, ...]
    orders: int
    repeated_brl: Decimal | None = None
    missing_price: bool = False
    affected_count: int | None = None
    groups: tuple[Group, ...] = ()
    signals: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.orders) is not int or self.orders < 0 or type(self.missing_price) is not bool:
            raise ValueError("Invalid aggregate")
        if (
            type(self.checks) is not tuple
            or any(c not in CHECKS for c in self.checks)
            or len(set(self.checks)) != len(self.checks)
        ):
            raise ValueError("Unexpected check")
        if self.affected_count is not None and (
            type(self.affected_count) is not int
            or self.affected_count < 0
            or not self.checks
            or "unknown" in self.checks
        ):
            raise ValueError("Invalid affected count")
        if self.groups and (
            sum(g.orders for g in self.groups) != self.orders
            or len({g.state for g in self.groups}) != len(self.groups)
        ):
            raise ValueError("Invalid group totals")
        if any(signal not in SIGNALS for signal in self.signals):
            raise ValueError("Unknown signal")
        if "unknown" in self.checks and (self.signals or self.groups):
            raise ValueError("Masked detail")
        if self.missing_price and "header" not in self.checks:
            raise ValueError("Invalid header")
        if self.repeated_brl is not None and (
            "raw.unique_item" not in self.checks
            or type(self.repeated_brl) is not Decimal
            or not self.repeated_brl.is_finite()
            or self.repeated_brl < 0
            or self.missing_price
        ):
            raise ValueError("Invalid exposure")
        if "unknown" in self.checks and self.checks != ("unknown",):
            raise ValueError("Masked checks must be isolated")

    def digest(self) -> str:
        """Bind the complete view, including the order of checks."""
        data = asdict(self)
        if self.repeated_brl is not None:
            data["repeated_brl"] = str(self.repeated_brl.normalize())
        return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Decision:
    """Normalized claims pair each cause with a supporting check code."""

    disposition: Disposition
    claims: tuple[tuple[str, str], ...] = ()
    actions: tuple[str, ...] = ()
    kpis: tuple[str, ...] = ()


def rules(packet: Packet) -> Decision:
    """Normalize the existing v0.2 mapping without consulting the evaluator."""
    if not packet.checks:
        return Decision("clean")
    claims = []
    actions = set()
    kpis = set()
    for check in packet.checks:
        result = diagnose(
            {
                "check": check,
                "asset": "order_items",
                "missing_columns": ["price"] if packet.missing_price else [],
            }
        )
        if result["cause"] == "unknown":
            return Decision("abstain", actions=("request_failed_check",))
        claims.append((str(result["cause"]), check))
        actions.add(str(result["action"]))
        exposed = result["exposed_kpis"]
        if isinstance(exposed, list):
            kpis.update(exposed)
    return Decision("diagnose", tuple(sorted(claims)), tuple(sorted(actions)), tuple(sorted(kpis)))


def observed_sales(packet: Packet) -> tuple[Decimal | None, Decimal | None]:
    """Estimate duplicate exposure only where observable, in BRL and BRL/order."""
    if packet.groups:
        if packet.missing_price or any(g.extra_cents is None for g in packet.groups):
            return None, None
        amount = Decimal(sum(g.extra_cents or 0 for g in packet.groups)) / 100
        return amount, amount / packet.orders
    if packet.missing_price or "unknown" in packet.checks or "header" in packet.checks:
        return None, None
    total = packet.repeated_brl if "raw.unique_item" in packet.checks else Decimal(0)
    return total, total / packet.orders if total is not None and packet.orders else None
