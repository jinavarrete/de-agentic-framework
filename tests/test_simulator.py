import csv
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from ingestion.sources import FILES, HEADERS
from simulator.fixtures import write_fixture
from simulator.replay import replay

START = date(2018, 1, 1)
A, B, C = "2018-01-01", "2018-01-02", "2018-01-03"


def digest(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


def read(folder: Path, table: str) -> list[dict[str, str]]:
    with (folder / FILES[table]).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "raw"
    write_fixture(path, START, 3)
    return path


@pytest.mark.parametrize("scenario", ["clean", "drift", "nulls", "duplicates"])
def test_replay(source: Path, tmp_path: Path, scenario: str) -> None:
    original = digest(source)
    one, two = tmp_path / "one", tmp_path / "two"
    for workspace in (one, two):
        replay(source, workspace, START, 3, 42, scenario)
    assert digest(one) == digest(two)
    assert digest(source) == original
    landing = one / "data/landing"
    truth = one / "data/ground_truth/run"
    manifest = json.loads((truth / "chaos_manifest.json").read_text())
    assert manifest["source_sha256"] == original
    assert sorted(p.name for p in landing.iterdir()) == [A, B, C]
    for day in [A, B, C]:
        folder = landing / day
        assert {p.name for p in folder.iterdir()} == set(FILES.values())
        orders = read(folder, "orders")
        keys = {f"{day}-{i}" for i in range(10)}
        assert {o["order_id"] for o in orders} == keys
        assert {o["customer_id"] for o in read(folder, "customers")} == keys
        for table in ("order_items", "order_reviews", "order_payments"):
            assert {o["order_id"] for o in read(folder, table)} == keys
        if day != B or scenario == "clean":
            assert not (truth / day).exists()
            items = read(folder, "order_items")
            assert len(items) == 10
            assert all(x["seller_id"] == "s" for x in items)
            assert sum(Decimal(x["price"]) for x in items) == 100
    if scenario == "clean":
        assert manifest["incident"] is None
        return
    clean = tmp_path / "baseline"
    replay(source, clean, START, 3, 42, "clean")
    assert digest(truth / B) == digest(clean / "data/landing" / B)
    expected = digest(clean / "data/landing")
    assert {p for p, h in digest(landing).items() if expected[p] != h} == {
        f"{B}/{FILES['order_items']}"
    }
    incident = manifest["incident"]
    assert incident["batch"] == B
    changed = read(landing / B, "order_items")
    if scenario == "drift":
        assert list(changed[0]) == [
            "item_price" if k == "price" else k for k in HEADERS["order_items"]
        ]
        assert incident["affected_count"] == 10
    elif scenario == "nulls":
        assert sum(not i["seller_id"] for i in changed) == incident["affected_count"] == 8
    else:
        assert len(changed) == 11
        assert changed[-1] in changed[:-1]
        assert sum(Decimal(x["price"]) for x in changed) == 110
        assert Decimal(incident["potential_gmv_brl"]) == 10
        assert incident["affected_count"] == 1


def test_selection(source: Path, tmp_path: Path) -> None:
    samples = []
    for seed in [42, 43]:
        dest = tmp_path / str(seed)
        replay(source, dest, START, 3, seed, "nulls", START)
        samples.append(read(dest / "data/landing" / A, "order_items"))
    assert samples[0] != samples[1]


def test_exclude_ineligible(source: Path, tmp_path: Path) -> None:
    path = source / FILES["orders"]
    path.write_text(path.read_text().replace(",delivered,", ",canceled,", 9), encoding="utf8")
    dest = tmp_path / "eligible"
    replay(source, dest, START, 1, 42, "duplicates")
    items = read(dest / "data/landing" / A, "order_items")
    assert items[-1] == items[9]


def test_reject_invalid_windows(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "invalid"
    for days in (0, 4):
        with pytest.raises(ValueError, match=r"positive days|Empty orders"):
            replay(source, dest, START, days, 42, "clean")
        assert not dest.exists()
    with pytest.raises(ValueError, match="incident date"):
        replay(source, dest, START, 1, 42, "nulls", date.fromisoformat(B))
    with pytest.raises(FileExistsError):
        replay(source, source, START, 1, 42, "clean")
    (source / FILES["order_items"]).write_text("bad\n", encoding="utf8")
    with pytest.raises(ValueError, match="header"):
        replay(source, dest, START, 3, 42, "clean")
    assert not dest.exists()


def test_temporary_windows_rename_denial(
    source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    dest = tmp_path / "retry"
    waits: list[int] = []
    rename = Path.rename

    def delayed(path: Path, target: Path) -> Path:
        if target == dest and not waits:

            class DirectoryBusyError(PermissionError):
                winerror = 5

            raise DirectoryBusyError("directory busy")
        return rename(path, target)

    monkeypatch.setattr(Path, "rename", delayed)
    monkeypatch.setattr(time, "sleep", waits.append)
    replay(source, dest, START, 3, 42, "clean")
    assert waits == [1]
    assert (dest / "data/landing" / A).is_dir()
