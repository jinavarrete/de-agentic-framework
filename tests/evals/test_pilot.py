import asyncio
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from agents.core.budget import Ledger, StopError
from agents.pilot import HAIKU, PILOT_LIMIT, examples, pilot


def test_pilot_rehearsal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "CANARY")
    with patch("agents.pilot.AnthropicAdapter") as sdk:
        assert asyncio.run(pilot(False, tmp_path)) == 0
        sdk.assert_not_called()
    out = capsys.readouterr().out
    assert "CANARY" not in out
    header, *rows = [json.loads(line) for line in out.splitlines()]
    assert header["planned_max_usd"] == "0.01968"
    assert len(rows) == len(examples()) == 5
    assert all(row["calls"] == 2 and row["billed_usd"] == "0" for row in rows)
    assert not (tmp_path / "live").exists()


def test_pilot_no_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with patch("agents.pilot.AnthropicAdapter") as sdk:
        assert asyncio.run(pilot(True, tmp_path)) == 2
        sdk.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_pilot_reservations(tmp_path: Path) -> None:
    path = tmp_path / "pilot.db"
    ledger = Ledger(path, ceiling=PILOT_LIMIT)
    amount = HAIKU.cost(8000, 1024)
    assert amount == 1_312_000
    for i in range(15):
        ledger.settle(ledger.reserve(str(i), amount), amount)
    with pytest.raises(StopError, match="budget"):
        Ledger(path, ceiling=PILOT_LIMIT).reserve("restart", amount)
    with pytest.raises(ValueError, match="limit"):
        Ledger(path, ceiling=13_000_000_000)
