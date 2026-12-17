"""Independent snapshot checks from original CSVs, without querying dbt for expectations."""

import csv
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import astuple, dataclass
from decimal import Decimal
from pathlib import Path

import duckdb

from ingestion.sources import FILES


@dataclass
class Components:
    """Additive daily values, in the same order as the documented fact."""

    gmv: Decimal = Decimal(0)
    orders: int = 0
    delivered: int = 0
    late: int = 0
    scores: int = 0
    reviews: int = 0


type Inputs = Path | dict[str, Path]


def rows(raw: Inputs, name: str) -> Iterator[dict[str, str]]:
    """Read quoted CSV records including multiline reviews."""
    for folder in [raw] if isinstance(raw, Path) else raw.values():
        with (folder / FILES[name]).open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.DictReader(stream)


def expected(raw: Inputs) -> dict[tuple[str, str], Components]:
    """Compute R-21 using independent per-order lookups."""
    states = {r["customer_id"]: r["customer_state"] for r in rows(raw, "customers")}
    prices: dict[str, Decimal] = defaultdict(Decimal)
    for item in rows(raw, "order_items"):
        prices[item["order_id"]] += Decimal(item["price"])
    scores: dict[str, dict[str, int]] = defaultdict(dict)
    for review in rows(raw, "order_reviews"):
        if review["review_score"]:
            scores[review["order_id"]][review["review_id"]] = int(review["review_score"])
    totals: dict[tuple[str, str], Components] = defaultdict(Components)
    for order in rows(raw, "orders"):
        key = order["order_id"]
        status = order["order_status"]
        if key not in prices or status in {"unavailable", "canceled"}:
            continue
        group = (order["order_purchase_timestamp"][:10], states[order["customer_id"]])
        part = totals[group]
        part.gmv += prices[key]
        part.orders += 1
        actual = order["order_delivered_customer_date"][:10]
        due = order["order_estimated_delivery_date"][:10]
        if status == "delivered" and actual and due:
            part.delivered += 1
            part.late += int(actual > due)
        part.scores += sum(scores[key].values())
        part.reviews += len(scores[key])
    return totals


def verify(root: Path, batches: dict[str, Path] | None = None) -> None:
    """Check all source counts, base grains and every KPI component."""
    raw = batches or {"snapshot": root / "raw"}
    with duckdb.connect(str(root / "warehouse.duckdb"), read_only=True) as db:
        for name in FILES:
            counts = {key: sum(1 for _ in rows(path, name)) for key, path in raw.items()}
            count = sum(counts.values())
            tables = [f"raw_olist.{name}", f"brz_olist__{name}"]
            if name in {"orders", "order_items"}:
                tables.append(f"fct_{name}")
            for table in tables:
                result = db.execute("select count(*) from query_table(?)", [table]).fetchone()
                if result != (count,):
                    raise ValueError(f"Count mismatch for {table}, expected {count}")
                if not table.startswith("fct_"):
                    audit = db.execute(
                        """
                        select _batch_id, count(*) from query_table(?)
                        where _source_file = ?
                          and _loaded_at is not null and _dlt_load_id is not null
                        group by _batch_id
                        """,
                        [table, FILES[name]],
                    ).fetchall()
                    if dict(audit) != counts:
                        raise ValueError(f"Snapshot audit mismatch for {table}")
            print(name, count)
        remaining = expected(raw)
        groups = len(remaining)
        for day, state, *values in db.execute("""
            select purchase_day, customer_state, gmv, order_count, delivered_orders,
                   late_delivered_orders, review_score_sum, review_count
            from fct_daily_state_kpis
        """).fetchall():
            target = remaining.pop((str(day), state), None)
            if target is None:
                raise ValueError(f"Unexpected group on {day} in {state}")
            for metric, want, got in zip(vars(target), astuple(target), values, strict=True):
                if want != got:
                    raise ValueError(f"{metric} mismatch on {day} in {state}: {want} vs {got}")
        if remaining:
            raise ValueError(f"Missing {len(remaining)} day/state groups")
        print("Matched day/state groups:", groups)


if __name__ == "__main__":
    verify(Path("data"))
