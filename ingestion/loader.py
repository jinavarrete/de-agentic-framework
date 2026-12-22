"""Load a batch into DuckDB under the ADR-004 contract."""

import csv
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import dlt

NUMERIC = {"price", "freight_value", "payment_value", "geolocation_lat", "geolocation_lng"}


def _value(key: str, value: str) -> str | Decimal | None:
    if not value:
        return None
    if key in NUMERIC:
        try:
            return Decimal(value)
        except InvalidOperation:
            pass  # Preserve invalid input for dlt's type contract.
    return value


def _rows(path: Path, batch: str, loaded: datetime) -> Iterator[dict[str, object]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not fields or len(set(fields)) != len(fields) or any(k.startswith("_") for k in fields):
            raise ValueError(f"Invalid header in {path.name}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed row in {path.name}")
            yield {
                **{k: _value(k, v) for k, v in row.items()},
                "_batch_id": batch,
                "_source_file": path.name,
                "_loaded_at": loaded,
            }


def load_batch(root: Path, batch: str, files: dict[str, Path]) -> None:
    """Replace only this batch's rows for each supplied table."""
    if not batch.strip() or not files:
        raise ValueError("A batch ID and source files are required")
    for path in files.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    root.mkdir(parents=True, exist_ok=True)
    pipeline = dlt.pipeline(
        pipeline_name="olist",
        pipelines_dir=str(root.resolve() / "dlt"),
        # Olist coordinates contain up to 20 fractional digits. Preserve them in Parquet.
        destination=dlt.destinations.duckdb(
            str(root.resolve() / "warehouse.duckdb"), decimal_precision=(38, 20)
        ),
        dataset_name="raw_olist",
    )
    loaded = datetime.now(UTC)
    resources = [
        dlt.resource(
            _rows(path, batch, loaded), name=table, write_disposition="merge", merge_key="_batch_id"
        )
        for table, path in files.items()
    ]
    # Entire purchase days can lack review text. Preserve the Bronze projection
    # even on the first load, before dlt has observed a non-null value.
    for resource in resources:
        if resource.name == "order_reviews":
            resource.apply_hints(
                columns={
                    "review_comment_title": {"data_type": "text", "nullable": True},
                    "review_comment_message": {"data_type": "text", "nullable": True},
                }
            )
    pipeline.run(
        resources,
        loader_file_format="parquet",
        schema_contract={"tables": "evolve", "columns": "freeze", "data_type": "freeze"},
    )
