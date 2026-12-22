"""Hand-check the offline boundary with invented orders only."""

import csv
import json
import shutil
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from evals.impact import oracle
from evals.observations import REPEAT, SELLER, estimates, observe
from evals.packets import Group, Packet
from evals.registry import Case, audit, seal
from evals.reservation import Reservation
from evals.review import render
from ingestion.sources import FILES
from simulator.fixtures import write_fixture


@pytest.fixture
def sample(tmp_path: Path) -> tuple[Path, Path]:
    clean = tmp_path / "original"
    bad = tmp_path / "changed"
    write_fixture(clean, date(2020, 3, 1), 1)
    shutil.copytree(clean, bad)
    return clean, bad


def read(path: Path) -> list[list[str]]:
    with path.open(newline="") as stream:
        return list(csv.reader(stream))


def write(path: Path, table: list[list[str]]) -> None:
    with path.open("w", newline="") as stream:
        csv.writer(stream).writerows(table)


def test_impact_compound_multiple_states(sample: tuple[Path, Path]) -> None:
    clean, bad = sample
    for folder in (clean, bad):
        customers = folder / FILES["customers"]
        data = read(customers)
        data[1][-1] = "RJ"
        write(customers, data)
    items = bad / FILES["order_items"]
    lines = read(items)
    lines[2][3] = ""
    write(items, [*lines, lines[1], lines[1]])
    packet = observe(bad, REPEAT)
    assert packet.checks == (REPEAT, SELLER)
    assert packet.repeated_brl == 20
    assert estimates(packet) == {state: values for (_, state), values in oracle(clean, bad).items()}
    assert estimates(packet)["RJ"]["average_order_value"] == 20
    assert estimates(packet)["SP"]["gmv"] == 0
    assert observe(bad, None).checks == packet.checks
    assert packet.digest() != observe(clean, None).digest()


def test_impact_missing_price_and_repeat(sample: tuple[Path, Path]) -> None:
    clean, bad = sample
    items = bad / FILES["order_items"]
    lines = read(items)
    lines[0][5] = "other_price"
    write(items, [*lines, lines[1]])
    packet = observe(bad, "header")
    assert packet.checks == ("header", REPEAT)
    assert packet.missing_price
    assert estimates(packet)["SP"] == oracle(clean, bad)["2020-03-01", "SP"]
    assert estimates(packet)["SP"]["gmv"] is None
    assert estimates(packet)["SP"]["review_score"] == 0


def test_impact_absent_denominators() -> None:
    packet = Packet((), 1, groups=(Group("SP", 1, 0, 0, 0),))
    assert estimates(packet)["SP"] == {
        "gmv": 0,
        "average_order_value": 0,
        "late_delivery_rate": None,
        "review_score": None,
    }
    with pytest.raises(ValueError, match="totals"):
        replace(packet, orders=2)
    with pytest.raises(ValueError, match="Masked"):
        replace(packet, checks=("unknown",))


def test_split_no_leak_via_mask_or_review(sample: tuple[Path, Path]) -> None:
    _, bad = sample
    items = bad / FILES["order_items"]
    lines = read(items)
    write(items, [*lines, lines[2]])
    masked = observe(bad, REPEAT, mask=True)
    assert masked == Packet(("unknown",), 10)
    assert not estimates(masked)
    case = Case(
        "a" * 32, "ambiguous", ("duplicate_items",), ("secret",), "fingerprint", REPEAT, masked
    )
    reservation = Reservation((case,), {})
    public = json.dumps(reservation.review()) + render(reservation)
    for value in ("secret", "fingerprint", "ambiguous", "duplicate_items", REPEAT):
        assert value not in public
    with pytest.raises(ValueError, match="Missing review"):
        seal([], [case])
    with pytest.raises(ValueError, match="overlap"):
        audit([case], [case])


def test_split_distinguish_partial_from_whole(sample: tuple[Path, Path]) -> None:
    _, bad = sample
    items = bad / FILES["order_items"]
    lines = read(items)
    second = lines[1].copy()
    second[1] = "2"
    lines[1][3] = ""
    write(items, [*lines, second])
    assert "partial_order_nulls" in observe(bad, SELLER).signals
    second[3] = ""
    write(items, [*lines, second])
    assert "whole_order_nulls" in observe(bad, SELLER).signals


def test_impact_conflicting_price_is_unavailable(sample: tuple[Path, Path]) -> None:
    _, bad = sample
    items = bad / FILES["order_items"]
    lines = read(items)
    extra = lines[1].copy()
    extra[5] = str(Decimal(extra[5]) + 1)
    write(items, [*lines, extra])
    assert estimates(observe(bad, REPEAT))["SP"]["gmv"] is None
