"""Fetch a licensed Olist snapshot with only the standard library."""

import argparse
import csv
import json
import os
from base64 import b64encode
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

from ingestion.sources import FILES, HEADERS

DATASET = "olistbr/brazilian-ecommerce"
LICENSE = "CC BY-NC-SA 4.0"


def download(root: Path, *, public: bool = False) -> None:
    """Validate all nine CSVs before publishing a fresh snapshot."""
    token = os.getenv("KAGGLE_API_TOKEN")
    user, key = os.getenv("KAGGLE_USERNAME"), os.getenv("KAGGLE_KEY")
    if public:
        auth = None
    elif token:
        if len(token.strip()) < 2 or not token.isprintable():
            raise ValueError("Incomplete KAGGLE_API_TOKEN. Copy the full token again.")
        auth = f"Bearer {token}"
    elif user and key:
        auth = "Basic " + b64encode(f"{user}:{key}".encode()).decode()
    else:
        raise ValueError("Set KAGGLE_API_TOKEN or KAGGLE_USERNAME and KAGGLE_KEY")

    root.mkdir(parents=True, exist_ok=True)
    raw = root / "raw"
    if raw.exists():
        raise FileExistsError("Archive the existing data/raw directory before downloading again")
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        for action in ("view", "download"):
            request = Request(f"https://www.kaggle.com/api/v1/datasets/{action}/{DATASET}")
            if auth:
                request.add_unredirected_header("Authorization", auth)
            with urlopen(request, timeout=120) as response:  # noqa: S310 - fixed HTTPS endpoint
                if action == "view":
                    meta = json.load(response)
                    if meta.get("licenseName", meta.get("licenseNameNullable")) != LICENSE:
                        raise ValueError("Unexpected or missing Kaggle license")
                else:
                    with (stage / "dataset.zip").open("wb") as out:
                        copyfileobj(response, out)
        with ZipFile(stage / "dataset.zip") as archive:
            for table, name in FILES.items():
                target = stage / name
                with archive.open(name) as src, target.open("wb") as dst:
                    copyfileobj(src, dst)
                with target.open(encoding="utf-8-sig", newline="") as stream:
                    rows = csv.reader(stream)
                    if next(rows, []) != HEADERS[table] or not next(rows, []):
                        raise ValueError(f"Empty or unexpected CSV: {name}")
        (stage / "dataset.zip").unlink()
        stage.rename(raw)
    print(f"{DATASET} · {LICENSE} · {len(FILES)} CSVs in {raw}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--public", action="store_true", help="Request public files anonymously")
    try:
        download(Path("data"), public=parser.parse_args().public)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
