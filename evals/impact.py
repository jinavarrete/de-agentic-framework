"""Private oracle for signed changes at purchase-day and state grain."""

from collections import defaultdict
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path

from devtools.reconcile import Components, rows
from evals.packets import METRICS

type Value = Decimal | None
type Grain = tuple[str, str]


def measures(c: Components, *, unknown_price: bool = False) -> dict[str, Value]:
    """Compute ratios before rounding, distinguishing missing denominators."""
    return dict(
        zip(
            METRICS,
            (
                None if unknown_price else c.gmv,
                c.gmv / c.orders if c.orders and not unknown_price else None,
                Decimal(100 * c.late) / c.delivered if c.delivered else None,
                Decimal(c.scores) / c.reviews if c.reviews else None,
            ),
            strict=True,
        )
    )


def _source(folder: Path) -> dict[Grain, dict[str, Value]]:
    states = {r["customer_id"]: r["customer_state"] for r in rows(folder, "customers")}
    groups: dict[str, Grain] = {}
    totals: dict[Grain, Components] = defaultdict(Components)
    unknown = set()
    items = set()
    for order in rows(folder, "orders"):
        status = order["order_status"]
        if status in {"canceled", "unavailable"}:
            continue
        groups[order["order_id"]] = (
            order["order_purchase_timestamp"][:10],
            states[order["customer_id"]],
        )
    for item in rows(folder, "order_items"):
        key = item["order_id"]
        if key not in groups:
            continue
        grain = groups[key]
        part = totals[grain]
        items.add(key)
        if item.get("price"):
            part.gmv += Decimal(item["price"])
        else:
            unknown.add(grain)
    for order in rows(folder, "orders"):
        if order["order_id"] not in items:
            continue
        part = totals[groups[order["order_id"]]]
        part.orders += 1
        actual = order["order_delivered_customer_date"][:10]
        due = order["order_estimated_delivery_date"][:10]
        if order["order_status"] == "delivered" and actual and due:
            part.delivered += 1
            part.late += int(actual > due)
    scores = {
        (r["order_id"], r["review_id"]): int(r["review_score"])
        for r in rows(folder, "order_reviews")
        if r["review_score"] and r["order_id"] in items
    }
    for (order_id, _), score in scores.items():
        part = totals[groups[order_id]]
        part.scores += score
        part.reviews += 1
    return {grain: measures(c, unknown_price=grain in unknown) for grain, c in totals.items()}


def oracle(clean: Path, corrupted: Path) -> dict[Grain, dict[str, Value]]:
    """Subtract pristine CSV metrics before any quarantine or deduplication."""
    before, after = _source(clean), _source(corrupted)
    result: dict[Grain, dict[str, Value]] = {}
    for key in sorted(before.keys() | after.keys()):
        result[key] = {}
        for name in METRICS:
            a = after.get(key, {}).get(name)
            b = before.get(key, {}).get(name)
            result[key][name] = None if a is None or b is None else a - b
    return result


def errors(pairs: Sequence[tuple[Value, Value]]) -> dict[str, Value | int]:
    """Score one KPI in native units, passing (oracle, estimate) pairs."""
    valid = sum(a is not None for a, _ in pairs)
    diff = [b - a for a, b in pairs if a is not None and b is not None]
    hits = sum(abs(d) <= Decimal("0.01") for d in diff)
    return {
        "targets": len(pairs),
        "computable": valid,
        "matched": len(diff),
        "availability": Decimal(valid) / len(pairs) if pairs else None,
        "coverage": Decimal(len(diff)) / valid if valid else None,
        "within": Decimal(hits) / valid if valid else None,
        "bias": sum(diff, Decimal()) / len(diff) if diff else None,
        "mae": sum(map(abs, diff), Decimal()) / len(diff) if diff else None,
        "undefined_guesses": sum(a is None and b is not None for a, b in pairs),
    }
