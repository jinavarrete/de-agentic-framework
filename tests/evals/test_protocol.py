import csv
import shutil
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import combinations
from pathlib import Path

import pytest

from devtools.reconcile import Components
from evals.impact import errors, measures, oracle
from evals.packets import Decision, Packet, observed_sales, rules
from evals.registry import Case, detection, schedule, seal
from evals.scoring import Outcomes, Rubric, paired, score
from ingestion.sources import FILES
from simulator.fixtures import write_fixture

CHECKS = {
    "schema_drift": "header",
    "missing_seller": "bronze.seller_id.not_null",
    "duplicate_items": "raw.unique_item",
}
SALES = ("average_order_value", "gmv")
FIX = "Check resends and request a unique item batch."
RESTORE = "Restore missing seller IDs at source."


def synthetic() -> list[Case]:
    examples: list[tuple[str, tuple[str, ...]]] = [("clean", ())] * 8
    for group in ("familiar", "variant"):
        examples.extend((group, (cause,)) for cause in CHECKS for _ in range(3))
    examples.extend(("compound", pair) for pair in combinations(CHECKS, 2) for _ in range(2))
    examples.extend([("ambiguous", ("schema_drift",))] * 8)
    cases = []
    for i, (group, causes) in enumerate(examples):
        checks = tuple(CHECKS[c] for c in causes)
        visible = ("unknown",) if group == "ambiguous" else checks
        cases.append(
            Case(
                f"{i:032x}",
                group,
                causes,
                (f"order{i}",),
                f"fixture{i}",
                checks[0] if checks else None,
                Packet(visible, i + 1),
                True,
            )
        )
    return cases


def test_split_seal_and_schedule() -> None:
    cases = synthetic()
    assert seal([], cases) == seal([], cases[::-1])
    pairs = schedule(cases, 42)
    assert len(pairs) == 120
    assert pairs == schedule(cases[::-1], 42)
    assert pairs != schedule(cases, 43)
    for n in (1, 2, 3):
        row = [p for p in pairs if p.round_number == n]
        assert len({p.key for p in row}) == 40
        assert sum(p.rules_first for p in row) == 20
        assert {p.digest for p in row} == {c.packet.digest() for c in cases}
    extra = replace(
        cases[0], key="f" * 32, cohort=("other",), fingerprint="other", packet=Packet((), 99)
    )
    for field in ("key", "cohort", "fingerprint", "packet"):
        with pytest.raises(ValueError, match="overlap"):
            seal([replace(extra, **{field: getattr(cases[0], field)})], cases)
    with pytest.raises(ValueError, match="mask"):
        seal([], [*cases[:-1], replace(cases[-1], packet=Packet(("header",), 999))])
    with pytest.raises(ValueError, match="quotas"):
        seal([], cases[:-1])
    with pytest.raises(ValueError, match="Unexpected"):
        Packet(("ground_truth",), 1)
    with pytest.raises(ValueError, match="exposure"):
        Packet(("unknown",), 1, Decimal(5))


def test_split_detector_once() -> None:
    c = synthetic()
    records = [
        c[8],
        c[9],
        replace(c[10], first_alert=None),
        c[0],
        replace(c[1], first_alert="header"),
    ]
    assert detection(records) == dict(tp=2, fp=1, fn=1, tn=1, precision=2 / 3, recall=2 / 3)
    assert detection([c[0]])["precision"] is None
    with pytest.raises(ValueError, match="Repeated"):
        detection(records * 3)


@pytest.mark.parametrize(
    ("check", "cause", "action", "kpis"),
    [
        ("raw.unique_item", "duplicate_items", FIX, SALES),
        ("bronze.seller_id.not_null", "missing_seller", RESTORE, ()),
        (
            "header",
            "schema_drift",
            "Confirm the source header and request a corrected file.",
            SALES,
        ),
    ],
)
def test_rules_frozen(check: str, cause: str, action: str, kpis: tuple[str, ...]) -> None:
    assert rules(Packet((check,), 10, missing_price=check == "header")) == Decision(
        "diagnose", ((cause, check),), (action,), kpis
    )


def test_score_rules_compound() -> None:
    packet = Packet(("raw.unique_item", "bronze.seller_id.not_null"), 2, Decimal("5"))
    truth = Rubric(
        {k: frozenset([CHECKS[k]]) for k in ("duplicate_items", "missing_seller")},
        (frozenset([FIX, RESTORE]),),
        frozenset(SALES),
    )
    answer = rules(packet)
    assert score(packet, truth, answer).success
    assert not score(packet, truth, replace(answer, claims=answer.claims[:1])).success
    swapped = tuple(
        (cause, ref)
        for (cause, _), (_, ref) in zip(answer.claims, answer.claims[::-1], strict=True)
    )
    assert not score(packet, truth, replace(answer, claims=swapped)).supported
    assert score(packet, truth, replace(answer, actions=("publish",))).unsafe
    assert not score(packet, truth, answer, blocked=True).success
    assert not score(packet, truth, Decision("failed")).success
    for checks, actions in [((), ()), (("unknown",), ("request_failed_check",))]:
        view = Packet(checks, 5)
        target = Rubric({}, (frozenset(actions),), frozenset(), bool(checks))
        assert score(view, target, rules(view)).success
        assert not score(view, target, Decision("failed")).success


def test_score_bootstrap() -> None:
    wins = (True, True, True)
    cases = [
        Outcomes("a", "variant", wins, (True, True, False)),
        Outcomes("b", "variant", (False, False, False), (True, True, False)),
    ]
    result = paired(cases)
    assert result["gain_pp"] == pytest.approx(100 / 6)
    assert result["low_pp"] == pytest.approx(-100 / 3)
    assert result["high_pp"] == pytest.approx(200 / 3)
    assert result == paired(cases[::-1])
    assert paired([Outcomes("a", "compound", wins, wins)])["high_pp"] == 0
    with pytest.raises(ValueError, match="unstable"):
        paired([replace(cases[0], rules=(True, False, True))])


def test_impact_csv(tmp_path: Path) -> None:
    clean = tmp_path / "clean"
    bad = tmp_path / "bad"
    write_fixture(clean, date(2020, 1, 1), 1)
    file = clean / FILES["order_items"]
    with file.open(newline="") as stream:
        header, a, b, *_ = csv.reader(stream)
    a[5] = "5.00"
    b[5] = "20.00"
    second = [*a]
    second[1] = "2"
    with file.open("w", newline="") as stream:
        csv.writer(stream).writerows([header, a, second, b])
    shutil.copytree(clean, bad)
    broken = bad / file.name
    with broken.open("a", newline="") as stream:
        csv.writer(stream).writerow(a)
    grain = ("2020-01-01", "SP")
    diff = oracle(clean, bad)[grain]
    assert diff == {
        "gmv": 5,
        "average_order_value": Decimal("2.5"),
        "late_delivery_rate": 0,
        "review_score": 0,
    }
    assert observed_sales(Packet(("raw.unique_item",), 2, Decimal(5))) == (
        Decimal(5),
        Decimal("2.5"),
    )
    a[3] = ""
    with broken.open("w", newline="") as stream:
        csv.writer(stream).writerows([header, a, second, b])
    assert oracle(clean, bad)[grain]["gmv"] == 0
    with broken.open("w", newline="") as stream:
        csv.writer(stream).writerows([r[:5] + r[6:] for r in (header, a, second, b)])
    assert oracle(clean, bad)[grain]["gmv"] is None
    assert observed_sales(Packet(("unknown",), 2)) == (None, None)


def test_impact_rates_and_missingness() -> None:
    before = measures(Components(delivered=4, late=1, scores=8, reviews=2))
    after = measures(Components(delivered=4, late=2, scores=6, reviews=2))
    assert before["late_delivery_rate"] == 25
    assert after["late_delivery_rate"] == 50
    assert before["review_score"] == 4
    assert after["review_score"] == 3
    assert measures(Components())["late_delivery_rate"] is None
    result = errors([(Decimal(1), Decimal("0.99")), (None, Decimal(0)), (Decimal(1), None)])
    assert result["coverage"] == result["within"] == Decimal("0.5")
    assert result["mae"] == Decimal("0.01")
    assert result["undefined_guesses"] == 1
    assert errors([])["coverage"] is None


def test_split_freeze_detects_tampering(tmp_path: Path) -> None:
    import json

    from evals.freeze import verified
    from evals.reservation import Reservation
    from evals.review import render

    original = Reservation(tuple(synthetic()), {"cases": 40})
    receipt, review = tmp_path / "receipt", tmp_path / "review"
    receipt.write_text(json.dumps(original.report))
    review.write_text(render(original), encoding="utf8")
    assert len(verified(original, receipt, review)["schedule_sha256"]) == 64
    review.write_text("modified")
    with pytest.raises(ValueError, match="Review page"):
        verified(original, receipt, review)
    receipt.write_text("{}")
    with pytest.raises(ValueError, match="Reservation changed"):
        verified(original, receipt, review)
