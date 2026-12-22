"""Private quarantine and separate recovery receipts for daily workspaces."""

import csv
import hashlib
import json
import shutil
import time
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from ingestion.sources import FILES


def hashes(folder: Path) -> dict[str, str]:
    """Fingerprint only the expected delivery files, in stable order."""
    result = {}
    for name in FILES.values():
        with (folder / name).open("rb") as stream:
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def check_source(folder: Path) -> None:
    """Reject private twins even when reached through a directory link."""
    for name in FILES.values():
        path = (folder / name).resolve()
        if any(part.casefold() == "ground_truth" for part in path.parts):
            raise ValueError("Evaluator inputs cannot be used for recovery")


def validate_day(folder: Path, day: date, previous: Path | None) -> None:
    """Prevent wrong-day corrections and partial order deliveries."""

    def orders(path: Path) -> set[str]:
        with (path / FILES["orders"]).open(encoding="utf-8-sig", newline="") as stream:
            keys = set()
            for row in csv.DictReader(stream, strict=True):
                if row["order_purchase_timestamp"][:10] != str(day):
                    raise ValueError("Wrong purchase day in correction")
                keys.add(row["order_id"])
            return keys

    keys = orders(folder)
    if not keys or (previous and not orders(previous) <= keys):
        raise ValueError("Expected a complete corrected partition")
    for table in ("order_items", "order_payments", "order_reviews"):
        with (folder / FILES[table]).open(encoding="utf-8-sig", newline="") as stream:
            if any(row["order_id"] not in keys for row in csv.DictReader(stream, strict=True)):
                raise ValueError("Unexpected order in corrected partition")


def quarantine(folder: Path, source: Path, reason: str) -> None:
    """Keep an independent copy of rejected files. Never move or modify the source."""
    private = folder / "quarantine"
    private.mkdir()
    checksums = {}
    for name in FILES.values():
        if (source / name).is_file():
            shutil.copyfile(source / name, private / name)
            with (private / name).open("rb") as stream:
                checksums[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    (private / "manifest.json").write_text(
        json.dumps({"reason": reason, "sha256": checksums}, sort_keys=True, indent=2) + "\n",
        encoding="utf8",
    )


def previous_input(base: Path | None, day: date) -> Path | None:
    """Resolve the existing input of this date only."""
    if base:
        entry = base / "batches" / f"{day}.path"
        if entry.is_file():
            return Path(entry.read_text(encoding="utf8"))
    return None


def receipt(
    root: Path,
    generation: Path,
    day: date,
    started: float,
    attempts: int,
    unchanged: bool,
    window_end: date | None,
) -> None:
    """Persist operational outcomes outside the investigator's evidence."""
    published = max(p.stem for p in (generation / "batches").glob("*.path"))
    marker = root / "open" / str(day)
    incident = marker.read_text(encoding="ascii") if marker.exists() else None
    now = datetime.now(UTC)
    elapsed = round(time.monotonic() - started, 3)
    since = None
    if incident:
        evidence = json.loads(
            (root / "incidents" / incident / "evidence.json").read_text(encoding="utf8")
        )
        since = round((now - datetime.fromisoformat(evidence["timestamp"])).total_seconds(), 3)
        window_end = window_end or date.fromisoformat(evidence["requested_through"])
    lag = max(0, ((window_end or day) - date.fromisoformat(published)).days)
    report = {
        "batch": str(day),
        "generation": generation.name,
        "attempts": attempts,
        "status": "UNCHANGED" if unchanged else "RECOVERED" if incident else "PUBLISHED",
        "incident": incident,
        "completed_at": now.isoformat(),
        "elapsed_seconds": elapsed,
        "incident_to_publication_seconds": since,
        "published_through": published,
        "lag_days": lag,
        "freshness": "warning" if lag else "current",
    }
    out = root / "receipts"
    out.mkdir(exist_ok=True)
    key = uuid4().hex
    (out / f"{key}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    pending = out / f"{key}.pending"
    pending.write_text(key, encoding="ascii")
    pending.replace(root / "LAST_RECEIPT")
    if incident:
        marker.unlink()
    print(json.dumps(report, sort_keys=True))
