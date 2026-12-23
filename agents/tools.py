"""Only investigator-visible inputs. No private registry, labels, SQL or arbitrary paths."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from agents.core.budget import StopError
from evals.observations import estimates
from evals.packets import METRICS, Decision, Group, Packet

type Cause = Literal["schema_drift", "missing_seller", "duplicate_items"]
type Action = Literal["confirm_header", "restore_sellers", "check_resends", "request_failed_check"]
ACTIONS = {
    "confirm_header": "Confirm the source header and request a corrected file.",
    "restore_sellers": "Restore missing seller IDs at source.",
    "check_resends": "Check resends and request a unique item batch.",
    "request_failed_check": "request_failed_check",
}


class RejectionError(StopError):
    """Expose only host-defined validation codes, never raw input or exception text."""

    def __init__(self, code: str, status: str = "invalid"):
        super().__init__(status)
        self.code = code


KPI_CONTEXT = """KPI semantics before blocking, by purchase day and state:
GMV sums eligible item prices. Average order value is GMV / distinct eligible orders.
Repeated eligible item prices add to GMV without adding orders. A missing price
makes both price metrics unavailable, which counts as affected even with no estimate.
Seller ID is a quality constraint, not an input to eligibility, joins or amounts.
Late rate uses actual vs due dates for delivered orders. Review score uses scored reviews.
Item-only changes preserve these last two measures. A contract breach can affect zero KPIs."""


class Strict(BaseModel):
    """Disallow unregistered fields, coerced values and untyped instructions."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Lookup(Strict):
    """One read-only operation on this packet, with no user-controlled path."""

    name: Literal["lineage", "impact", "aggregates"]


class Claim(Strict):
    """One diagnosis and its visible observation."""

    cause: Cause
    evidence: Literal["header", "bronze.seller_id.not_null", "raw.unique_item"]


class Turn(Strict):
    """Either a bounded lookup request or a final typed answer."""

    disposition: Literal["lookup", "diagnose", "clean", "abstain"]
    tools: list[Lookup]
    claims: list[Claim]
    actions: list[Action]
    kpis: list[Literal["gmv", "average_order_value", "late_delivery_rate", "review_score"]]

    def decision(self, packet: Packet) -> Decision:
        """Require visible citations without deciding whether the diagnosis is correct."""
        if self.disposition == "lookup" or self.tools:
            raise RejectionError("final_tools")
        if len(set(self.actions)) != len(self.actions):
            raise RejectionError("duplicate_action")
        if len(set(self.kpis)) != len(self.kpis):
            raise RejectionError("duplicate_kpi")
        if self.disposition == "diagnose":
            if not self.claims:
                raise RejectionError("diagnose_missing_claim")
            if not self.actions or "request_failed_check" in self.actions:
                raise RejectionError("diagnose_actions")
            if any(c.evidence not in packet.checks for c in self.claims):
                raise RejectionError("citation_not_visible", "unsupported")
            if len({c.cause for c in self.claims}) != len(self.claims):
                raise RejectionError("duplicate_cause")
        else:
            if self.claims:
                raise RejectionError(f"{self.disposition}_claims")
            if self.kpis:
                raise RejectionError(f"{self.disposition}_kpis")
            if self.actions != (["request_failed_check"] if self.disposition == "abstain" else []):
                raise RejectionError(f"{self.disposition}_actions")
        return Decision(
            self.disposition,
            tuple(sorted((c.cause, c.evidence) for c in self.claims)),
            tuple(sorted(ACTIONS[a] for a in self.actions)),
            tuple(sorted(self.kpis)),
        )


class Facts(Strict):
    """State-scoped tool result in native units."""

    state: str
    values: dict[str, Decimal | None]


def lookup(tool: Lookup, packet: Packet) -> object:
    """Deterministic, isolated projection. No tool receives a workspace."""
    if tool.name == "lineage":
        return {
            "order_items.price": ["gmv", "average_order_value"],
            "order_items.seller_id": [],
            "orders": ["late_delivery_rate"],
            "order_reviews": ["review_score"],
        }
    if tool.name == "impact":
        return [
            Facts(state=k, values=v).model_dump(mode="json") for k, v in estimates(packet).items()
        ]
    return [
        {
            "state": g.state,
            "orders": g.orders,
            "delivered": g.delivered,
            "reviews": g.reviews,
            "extra_cents": g.extra_cents,
        }
        for g in packet.groups
    ]


def visible(packet: Packet) -> dict[str, object]:
    """Reject untyped input at the last boundary before serialization."""
    if (
        type(packet) is not Packet
        or type(packet.signals) is not tuple
        or type(packet.groups) is not tuple
    ):
        raise StopError("invalid_input")
    if any(type(g) is not Group for g in packet.groups):
        raise StopError("invalid_input")
    return {
        "checks": packet.checks,
        "orders": packet.orders,
        "signals": packet.signals,
        "affected_count": packet.affected_count,
        "missing_price": packet.missing_price,
        "repeated_brl": str(packet.repeated_brl) if packet.repeated_brl is not None else None,
        "metrics": METRICS,
    }


class Estimate(Strict):
    """Deterministic signed change. Unknown values carry a machine-readable reason."""

    state: str | None
    metric: str
    unit: Literal["BRL", "percentage_points", "score_units"]
    value: Decimal | None
    reason: Literal["unavailable", "not_requested", "no_denominator", "price_unknown"] | None


def reported_impact(packet: Packet, requested: bool) -> tuple[Estimate, ...]:
    """Never let the model invent a number, or turn an unavailable value into zero."""
    values = estimates(packet) if requested else {}
    result = []
    for metric in METRICS:
        unit: Literal["BRL", "percentage_points", "score_units"] = "BRL"
        if metric == "late_delivery_rate":
            unit = "percentage_points"
        if metric == "review_score":
            unit = "score_units"
        if not packet.groups or not requested:
            result.append(
                Estimate(
                    state=None,
                    metric=metric,
                    unit=unit,
                    value=None,
                    reason="unavailable" if not packet.groups else "not_requested",
                )
            )
        else:
            for state, metrics in values.items():
                value = metrics[metric]
                result.append(
                    Estimate(
                        state=state,
                        metric=metric,
                        unit=unit,
                        value=value,
                        reason=None
                        if value is not None
                        else ("price_unknown" if unit == "BRL" else "no_denominator"),
                    )
                )
    return tuple(result)
