"""Project existing detector records into an allowlisted observation."""

from collections.abc import Mapping
from decimal import Decimal

from evals.packets import CHECKS, Packet


def capture(
    evidence: Mapping[str, object] | None,
    orders: int,
    *,
    supplemental: tuple[str, ...] = (),
    mask: bool = False,
) -> tuple[str | None, Packet]:
    """Retain first detector result privately. Never forward input metadata."""
    raw = evidence or {}
    check = raw.get("check")
    if evidence is not None and (not isinstance(check, str) or not check):
        raise ValueError("Invalid detector record")
    first = None if evidence is None else str(check) if check in CHECKS else "unknown"
    if mask or first == "unknown":
        return first, Packet(("unknown",), orders)
    checks = tuple(dict.fromkeys(((first,) if first else ()) + supplemental))
    count = raw.get("affected_count")
    if count is not None and type(count) is not int:
        raise ValueError("Invalid count")
    price = raw.get("potential_gmv_brl")
    missing = raw.get("asset") == "order_items" and raw.get("missing_columns") == ["price"]
    exposure = Decimal(str(price)) if price is not None and first == "raw.unique_item" else None
    return first, Packet(checks, orders, exposure, missing, count)
