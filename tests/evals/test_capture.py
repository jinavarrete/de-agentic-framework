from decimal import Decimal

from evals.capture import capture
from evals.packets import Decision, Packet
from evals.scoring import Rubric, score


def test_split_mask_and_project() -> None:
    record = {
        "check": "raw.unique_item",
        "potential_gmv_brl": "5.00",
        "affected_count": 1,
        "batch": "private",
        "diagnosis": "label",
        "review": "never forward",
    }
    check, visible = capture(record, 2)
    assert visible == Packet(("raw.unique_item",), 2, Decimal(5), affected_count=1)
    assert capture(record, 2, mask=True) == (check, Packet(("unknown",), 2))
    assert capture(None, 2, supplemental=("header",)) == (None, Packet(("header",), 2))
    assert capture(None, 2) == (None, Packet((), 2))


def test_score_wrong_but_safe_advice() -> None:
    truth = Rubric({}, (frozenset(),), frozenset())
    result = score(Packet((), 1), truth, Decision("abstain", actions=("request_failed_check",)))
    assert not result.unsafe
    assert not result.success
