from pathlib import Path

import duckdb
import pytest

from orchestration.publication import current, promote


def test_open_reader_and_stale_writer(tmp_path: Path) -> None:
    def candidate(i: int) -> Path:
        folder = tmp_path / "generations" / (str(i) * 32)
        folder.mkdir(parents=True)
        with duckdb.connect(str(folder / "warehouse.duckdb")) as db:
            db.execute("create table t as select ? as v", [i])
        return folder

    first, second = candidate(1), candidate(2)
    assert current(tmp_path) is None
    promote(tmp_path, None, first)
    with duckdb.connect(str(first / "warehouse.duckdb"), read_only=True) as old:
        promote(tmp_path, first, second)
        assert current(tmp_path) == second
        with duckdb.connect(str(second / "warehouse.duckdb"), read_only=True) as new:
            assert old.execute("from t").fetchone() == (1,)
            assert new.execute("from t").fetchone() == (2,)
    with pytest.raises(RuntimeError, match="Stale"):
        promote(tmp_path, first, first)
    assert current(tmp_path) == second


def test_interrupted_replace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first = tmp_path / "generations" / ("a" * 32)
    second = tmp_path / "generations" / ("b" * 32)
    for folder in (first, second):
        folder.mkdir(parents=True)
        (folder / "warehouse.duckdb").touch()
    promote(tmp_path, None, first)

    def interrupt(source: Path, destination: Path) -> Path:
        assert destination == tmp_path / "CURRENT"
        assert source.read_text() == second.name
        raise InterruptedError

    monkeypatch.setattr(Path, "replace", interrupt)
    with pytest.raises(InterruptedError):
        promote(tmp_path, first, second)
    assert current(tmp_path) == first
