"""Daily publication boundary. Writers must hold the workspace lock."""

import shutil
from pathlib import Path
from uuid import uuid4

from ingestion.sources import FILES


def current(root: Path) -> Path | None:
    """Resolve a single published generation without opening candidate files."""
    try:
        token = (root / "CURRENT").read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return None
    if len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
        raise ValueError("Invalid publication pointer")
    folder = root / "generations" / token
    if not (folder / "warehouse.duckdb").is_file():
        raise FileNotFoundError("Published database unavailable")
    return folder


def prepare(root: Path, base: Path | None, source: Path) -> Path:
    """Copy only retained state and named input files, never evaluator directories."""
    folder = root / "generations" / uuid4().hex
    folder.mkdir(parents=True)
    if base:
        shutil.copyfile(base / "warehouse.duckdb", folder / "warehouse.duckdb")
        for name in ("dlt", "batches"):
            shutil.copytree(base / name, folder / name)
    inputs = folder / "input"
    inputs.mkdir()
    for filename in FILES.values():
        shutil.copyfile(source / filename, inputs / filename)
    return folder


def promote(root: Path, base: Path | None, candidate: Path) -> None:
    """Commit a verified generation with one same-volume replace."""
    if current(root) != base:
        raise RuntimeError("Stale generation")
    pending = candidate / "pending"
    pending.write_text(candidate.name, encoding="ascii")
    pending.replace(root / "CURRENT")
