"""Independent read-only probes over a single candidate, without any private labels."""

from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from devtools.reconcile import rows
from evals.packets import METRICS, Group, Packet
from ingestion.sources import HEADERS

SELLER = "bronze.seller_id.not_null"
REPEAT = "raw.unique_item"


def _shape(items: list[dict[str, str]]) -> tuple[str, ...]:
    fields = set(items[0])
    flags = []
    if fields - set(HEADERS["order_items"]):
        flags.append("column_added")
    if set(HEADERS["order_items"]) - fields:
        flags.append("column_removed")
    if "price" not in fields:
        flags.append("price_missing")
    if "freight_value" not in fields:
        flags.append("freight_missing")
    keys = [(r["order_id"], r["order_item_id"]) for r in items]
    sizes = Counter(k for k, _ in dict.fromkeys(keys))
    blank = [i for i, r in enumerate(items) if r.get("seller_id") == ""]
    if blank:
        by_order: dict[str, set[bool]] = defaultdict(set)
        for row in items:
            by_order[row["order_id"]].add(bool(row.get("seller_id")))
        flags.append(
            "partial_order_nulls"
            if any(len(v) > 1 for v in by_order.values())
            else "whole_order_nulls"
        )
        if blank == list(range(blank[0], blank[-1] + 1)):
            flags.append("consecutive_nulls")
        elif all(sizes[keys[i][0]] > 1 for i in blank):
            flags.append("multi_item_nulls")
        else:
            flags.append("scattered_nulls")
    repeats = [key for key, n in Counter(keys).items() if n > 1]
    if repeats:
        if max(Counter(keys).values()) > 2:
            flags.append("multiple_copies")
        elif (
            len(repeats) > 1
            and len({k for k, _ in repeats}) == 1
            and sizes[repeats[0][0]] == len(repeats)
        ):
            flags.append("whole_order_repeat")
        elif repeats == keys[: len(repeats)]:
            flags.append("prefix_repeat")
        else:
            flags.append("scattered_repeats")
    return tuple(flags)


def observe(candidate: Path, first: str | None, *, mask: bool = False) -> Packet:
    """Collect sanitized signals including faults hidden by the production first stop."""
    items = list(rows(candidate, "order_items"))
    if not items:
        raise ValueError("Empty item table")
    states = {r["customer_id"]: r["customer_state"] for r in rows(candidate, "customers")}
    item_orders = {r["order_id"] for r in items}
    orders = {
        r["order_id"]: r
        for r in rows(candidate, "orders")
        if r["order_status"] not in {"canceled", "unavailable"} and r["order_id"] in item_orders
    }
    if mask:
        return Packet(("unknown",), len(orders))
    if len({r["order_purchase_timestamp"][:10] for r in orders.values()}) != 1:
        raise ValueError("Expected one purchase day")
    groups: dict[str, list[str]] = defaultdict(list)
    for key, row in orders.items():
        groups[states[row["customer_id"]]].append(key)
    reviews = Counter(
        k
        for k, _ in {
            (r["order_id"], r["review_id"])
            for r in rows(candidate, "order_reviews")
            if r["review_score"]
        }
    )
    signals = _shape(items)
    missing = "price_missing" in signals
    prices: dict[tuple[str, str], set[Decimal]] = defaultdict(set)
    counts = Counter((r["order_id"], r["order_item_id"]) for r in items)
    for r in items:
        if r.get("price"):
            prices[r["order_id"], r["order_item_id"]].add(Decimal(r["price"]))
    extras: Counter[str] = Counter()
    unknown = set()
    for line, n in counts.items():
        if len(prices[line]) != 1:
            unknown.add(line[0])
        elif n > 1:
            extras[line[0]] += int(next(iter(prices[line])) * 100) * (n - 1)
    summary = []
    for state, keys in sorted(groups.items()):
        delivered = sum(
            1
            for k in keys
            if orders[k]["order_status"] == "delivered"
            and orders[k]["order_delivered_customer_date"]
            and orders[k]["order_estimated_delivery_date"]
        )
        cents = None if unknown.intersection(keys) else sum(extras[k] for k in keys)
        summary.append(Group(state, len(keys), delivered, sum(reviews[k] for k in keys), cents))
    checks = [first] if first else []
    repeats = sum(counts.values()) - len(counts)
    blanks = sum(r.get("seller_id") == "" for r in items)
    for check, failed in (
        ("header", list(items[0]) != HEADERS["order_items"]),
        (REPEAT, repeats > 0),
        (SELLER, blanks > 0),
    ):
        if failed and check not in checks:
            checks.append(check)
    total = Decimal(sum(extras[k] for k in orders)) / 100 if repeats and not unknown else None
    affected = {REPEAT: repeats, SELLER: blanks}.get(checks[0]) if checks else None
    return Packet(tuple(checks), len(orders), total, missing, affected, tuple(summary), signals)


def estimates(packet: Packet) -> dict[str, dict[str, Decimal | None]]:
    """Estimate signed deltas under the three item-only fault families.

    Neither delivery dates nor reviews change for these item-only faults.
    A missing denominator is undefined. Masked packets expose no state targets.
    """
    result = {}
    for g in packet.groups:
        total = (
            Decimal(g.extra_cents) / 100
            if g.extra_cents is not None and not packet.missing_price
            else None
        )
        result[g.state] = dict(
            zip(
                METRICS,
                (
                    total,
                    total / g.orders if total is not None else None,
                    Decimal(0) if g.delivered else None,
                    Decimal(0) if g.reviews else None,
                ),
                strict=True,
            )
        )
    return result
