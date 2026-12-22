"""Reproducible purchase cohorts and single-fault deliveries for local experiments."""

import csv
import hashlib
import json
import shutil
import time
from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from ingestion.sources import FILES, HEADERS

type Row = dict[str, str]
type Cohort = dict[str, list[Row]]
VERSION = 1
SCENARIOS = ("clean", "drift", "nulls", "duplicates")
RELATED = ("order_items", "order_payments", "order_reviews")
REFERENCE = ("products", "sellers", "geolocation", "product_category_name_translation")


def _read(source: Path, table: str) -> Iterator[Row]:
    with (source / FILES[table]).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != HEADERS[table]:
            raise ValueError(f"Unexpected header in {table}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed record in {table}")
            yield row


def _write(folder: Path, table: str, rows: list[Row]) -> None:
    with (folder / FILES[table]).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _split(source: Path, dates: list[str]) -> dict[str, Cohort]:
    batches: dict[str, Cohort] = {
        day: {key: [] for key in ("orders", "customers", *RELATED)} for day in dates
    }
    orders: dict[str, str] = {}
    customers: dict[str, str] = {}
    for row in _read(source, "orders"):
        day = row["order_purchase_timestamp"][:10]
        if day in batches:
            orders[row["order_id"]] = customers[row["customer_id"]] = day
            batches[day]["orders"].append(row)
    for table in RELATED:
        for row in _read(source, table):
            if purchase_day := orders.get(row["order_id"]):
                batches[purchase_day][table].append(row)
    for row in _read(source, "customers"):
        if purchase_day := customers.get(row["customer_id"]):
            batches[purchase_day]["customers"].append(row)
    for day, batch in batches.items():
        for table, rows in batch.items():
            if not rows:
                raise ValueError(f"Empty {table} for {day}")
    for table in REFERENCE:
        if next(_read(source, table), None) is None:
            raise ValueError(f"Empty {table}")
    return batches


def _inject(batch: Cohort, scenario: str, seed: int) -> dict[str, object]:
    items = batch["order_items"]
    eligible = {
        o["order_id"]
        for o in batch["orders"]
        if o["order_status"] not in {"canceled", "unavailable"}
    }

    def rank(row: Row) -> bytes:
        key = json.dumps([seed, row["order_id"], row["order_item_id"]])
        return hashlib.sha256(key.encode()).digest()

    if len({rank(row) for row in items}) != len(items):
        raise ValueError("Expected unique source item keys")
    evidence: dict[str, object] = {"table": "order_items", "affected_kpis": []}
    if scenario == "drift":
        batch["order_items"] = [
            {("item_price" if k == "price" else k): v for k, v in item.items()} for item in items
        ]
        evidence.update(
            field="price",
            replacement="item_price",
            affected_count=len(items),
            expected_check="header",
            contract_probe="dlt.columns.freeze",
            affected_kpis=["gmv", "average_order_value"],
        )
    elif scenario == "nulls":
        if any(not item["seller_id"] for item in items):
            raise ValueError("Expected populated seller IDs")
        count = (4 * len(items) + 4) // 5
        for row in sorted(items, key=rank)[:count]:
            row["seller_id"] = ""
        evidence.update(
            field="seller_id", affected_count=count, expected_check="bronze.seller_id.not_null"
        )
    else:
        pool = [row for row in items if row["order_id"] in eligible]
        if not pool:
            raise ValueError("No eligible items to duplicate")
        extras = sorted(pool, key=rank)[: (len(pool) + 9) // 10]
        items.extend(extras)
        evidence.update(
            field=["order_id", "order_item_id"],
            affected_count=len(extras),
            expected_check="raw.unique_item",
            affected_kpis=["gmv", "average_order_value"],
            potential_gmv_brl=str(sum(Decimal(row["price"]) for row in extras)),
        )
    return evidence


def _hashes(source: Path) -> dict[str, str]:
    hashes = {}
    for filename in FILES.values():
        with (source / filename).open("rb") as stream:
            hashes[filename] = hashlib.file_digest(stream, "sha256").hexdigest()
    return hashes


def replay(
    source: Path,
    workspace: Path,
    start: date,
    days: int,
    seed: int,
    scenario: str,
    incident_day: date | None = None,
) -> None:
    """Publish a complete simulation to a new workspace, never over an existing run."""
    if workspace.exists():
        raise FileExistsError(f"Choose a new workspace: {workspace}")
    if days < 1 or scenario not in SCENARIOS:
        raise ValueError("Expected positive days and a supported scenario")
    dates = [str(start + timedelta(days=i)) for i in range(days)]
    fault = str(incident_day) if incident_day else dates[min(1, days - 1)]
    if fault not in dates or (scenario == "clean" and incident_day):
        raise ValueError("Choose an incident date inside a non-clean replay")
    hashes = _hashes(source)
    batches = _split(source, dates)
    manifest: dict[str, object] = dict(
        version=VERSION,
        seed=seed,
        start=str(start),
        days=days,
        scenario=scenario,
        source_sha256=hashes,
        incident=None,
    )
    workspace.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=workspace.parent) as tmp:
        staged = Path(tmp) / "run"
        truth = staged / "data" / "ground_truth" / "run"
        truth.mkdir(parents=True)
        for day, batch in batches.items():
            folder = staged / "data" / "landing" / day
            folder.mkdir(parents=True)
            for table in REFERENCE:
                shutil.copyfile(source / FILES[table], folder / FILES[table])
            for table, rows in batch.items():
                _write(folder, table, rows)
            if scenario != "clean" and day == fault:
                shutil.copytree(folder, truth / day)
                manifest["incident"] = {"batch": day, **_inject(batch, scenario, seed)}
                _write(folder, "order_items", batch["order_items"])
        if _hashes(source) != hashes:
            raise ValueError("Source changed during replay")
        (truth / "chaos_manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        # On Windows a newly written file can still be held open briefly.
        # Retry the directory rename only, never regenerate or replace a run.
        for attempt in range(3):
            try:
                staged.rename(workspace)
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) != 5 or workspace.exists() or attempt == 2:
                    raise
                time.sleep(attempt + 1)
