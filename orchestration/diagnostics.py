"""Collect aggregate evidence and apply deterministic investigator rules."""

import json
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

import duckdb

from orchestration.recovery import quarantine

RULE_VERSION = "1"
RULES = {
    "header": ("schema_drift", "Confirm the source header and request a corrected file."),
    "bronze.seller_id.not_null": ("missing_seller", "Restore missing seller IDs at source."),
    "raw.unique_item": ("duplicate_items", "Check resends and request a unique item batch."),
}
SALES = ["gmv", "average_order_value"]


class BlockedError(ValueError):
    """A structured failure containing no record contents."""

    def __init__(
        self,
        check: str,
        asset: str,
        count: int = 0,
        gmv: str | None = None,
        *,
        missing: list[str] | None = None,
    ):
        super().__init__(check)
        self.check = check
        self.asset = asset
        self.count = count
        self.gmv = gmv
        self.missing = missing


def check_items(folder: Path, batch: str) -> None:
    """Detect repeated item keys before DISTINCT, quantifying only unambiguous prices."""
    with duckdb.connect(str(folder / "warehouse.duckdb"), read_only=True) as db:
        result = db.execute(
            """
        with repeated as (
          select order_id, order_item_id, count(*) - 1 as extra,
                 min(price) as price,
                 count(price) = count(*) and min(price) = max(price) as consistent
          from raw_olist.order_items where _batch_id = ?
          group by order_id, order_item_id having count(*) > 1
        ), orders as (
          select order_id, min(order_status) as status, count(*) as records
          from raw_olist.orders where _batch_id = ? group by order_id
        )
        select sum(extra),
            case when bool_and(consistent and coalesce(records,0)=1 and status is not null)
                 then sum(case when status in ('canceled','unavailable') then 0
                               else extra * cast(price as decimal(18,2)) end) end
        from repeated left join orders using (order_id)
        """,
            [batch, batch],
        ).fetchone()
    if result and result[0]:
        raise BlockedError(
            "raw.unique_item",
            "raw_olist.order_items",
            int(result[0]),
            None if result[1] is None else str(result[1]),
        )


def failed_test(folder: Path) -> BlockedError | None:
    """Trust only an explicit failure of the named dbt test in this fresh target."""
    path = folder / "target/run_results.json"
    if path.is_file():
        for item in json.loads(path.read_text(encoding="utf8"))["results"]:
            if (
                item["unique_id"] == "test.olist.bronze_order_items_seller_not_null"
                and item["status"] == "fail"
            ):
                return BlockedError(
                    "bronze.seller_id.not_null", "brz_olist__order_items", int(item["failures"])
                )
    return None


def diagnose(evidence: dict[str, object]) -> dict[str, object]:
    """Run the versioned baseline without accessing source files or private labels."""
    check = str(evidence["check"])
    cause, action = RULES.get(check, ("unknown", "Review the failed step before retrying."))
    exposed = None
    if check == "raw.unique_item" or (
        check == "header"
        and evidence.get("asset") == "order_items"
        and evidence.get("missing_columns") == ["price"]
    ):
        exposed = SALES
    elif check == "bronze.seller_id.not_null":
        exposed = []
    return {
        "rule_version": RULE_VERSION,
        "cause": cause,
        "action": action,
        "exposed_kpis": exposed,
    }


def record(
    root: Path,
    base: Path | None,
    day: date,
    exc: Exception,
    window_end: date | None = None,
    *,
    source: Path,
    attempts: int,
    transient: bool,
) -> None:
    """Write the diagnostic input separately from the rule output."""
    failure = exc if isinstance(exc, BlockedError) else BlockedError("unknown", "daily")
    days = sorted(p.stem for p in (base / "batches").glob("*.path")) if base else []
    latest = days[-1] if days else None
    lag = max(0, ((window_end or day) - date.fromisoformat(latest)).days) if latest else None
    attempt = uuid4().hex
    evidence: dict[str, object] = {
        "attempt": attempt,
        "batch": str(day),
        "timestamp": datetime.now(UTC).isoformat(),
        "check": failure.check,
        "asset": failure.asset,
        "missing_columns": failure.missing,
        "affected_count": failure.count or None,
        "potential_gmv_brl": failure.gmv,
        "published_gmv_change_brl": "0.00" if base else None,
        "published_through": latest,
        "missing_batch": str(day) if str(day) not in days else None,
        "requested_through": str(window_end or day),
        "lag_days": lag,
        "freshness": "unavailable" if lag is None else ("warning" if lag else "current"),
    }
    folder = root / "incidents" / attempt
    folder.mkdir(parents=True)
    for name, data in [("evidence", evidence), ("diagnosis", diagnose(evidence))]:
        (folder / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    status = "FAILED" if transient else "QUARANTINED"
    if not transient:
        quarantine(folder, source, failure.check)
    (folder / "status.json").write_text(
        json.dumps({"status": status, "attempts": attempts}), encoding="utf8"
    )
    opened = root / "open"
    opened.mkdir(exist_ok=True)
    if not (opened / str(day)).exists():
        (opened / str(day)).write_text(attempt, encoding="ascii")
    pending = folder / "pending"
    pending.write_text(attempt, encoding="ascii")
    pending.replace(root / "LAST_FAILURE")


def investigate(root: Path) -> None:
    """Print the latest recorded failure and its versioned diagnosis."""
    attempt = (root / "LAST_FAILURE").read_text(encoding="ascii")
    folder = root / "incidents" / attempt
    for name in ("evidence", "diagnosis", "status"):
        if not (folder / f"{name}.json").exists():
            continue
        print((folder / f"{name}.json").read_text(encoding="utf8"))
