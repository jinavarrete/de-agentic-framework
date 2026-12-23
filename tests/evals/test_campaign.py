import json
from pathlib import Path

import pytest

from agents.benchmark import LIMIT, RATES
from devtools.check_campaign import check
from evals.campaign import dispatch, manifest, synthetic
from evals.results import summarize


def test_campaign_rehearsal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    cases = synthetic()
    folder = tmp_path / "rehearsal"
    dispatch(folder, cases, False)
    report = summarize(folder, cases, None)
    (folder / "report.json").write_text(json.dumps(report, default=str))
    assert report["mode"] == "scripted"
    assert report["rules"]["components"]["success"] == 72
    assert report["agent"]["unnecessary_abstentions"] == 72
    assert report["agent"]["strata"]["ambiguous"] == [24, 24]
    assert report["primary"]["gain_pp"] == -100
    assert check(folder)["pairs"] == 120
    with pytest.raises(FileExistsError):
        dispatch(folder, cases, False)
    attempts = folder / "attempts.jsonl"
    lines = attempts.read_text().splitlines()
    attempts.write_text("\n".join(lines[:-1]))
    with pytest.raises(ValueError, match="Incomplete"):
        summarize(folder, cases, None)


def test_campaign_manifest(tmp_path: Path) -> None:
    cases = synthetic()
    assert RATES.cost(RATES.input_limit, RATES.output_limit) * 360 <= LIMIT
    assert LIMIT == 2_500_000_000
    assert manifest(cases)["prompt"] == manifest(cases)["prompt"]
    with pytest.raises(ValueError, match="lock mismatch"):
        dispatch(tmp_path / "wrong", cases, True)
    assert not (tmp_path / "wrong").exists()
