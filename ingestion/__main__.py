"""Load the downloaded Olist snapshot."""

from pathlib import Path

from ingestion.loader import load_batch
from ingestion.sources import FILES

if __name__ == "__main__":
    root = Path("data")
    load_batch(root, "snapshot", {table: root / "raw" / name for table, name in FILES.items()})
