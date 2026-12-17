import io
from pathlib import Path
from urllib.request import Request
from zipfile import ZipFile

import pytest

from ingestion.download import download
from ingestion.sources import FILES, HEADERS


def test_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "example")
    meta = b'{"licenseName":"unknown"}'
    archive = io.BytesIO()

    def fetch(req: Request, timeout: int) -> io.BytesIO:
        if "/view/" in req.full_url:
            return io.BytesIO(meta)
        return io.BytesIO(archive.getvalue())

    monkeypatch.setattr("ingestion.download.urlopen", fetch)
    with pytest.raises(ValueError, match="license"):
        download(tmp_path)
    meta = b'{"licenseName":"CC BY-NC-SA 4.0"}'
    with ZipFile(archive, "w") as z:
        z.writestr("../escape", "ignored")
        for table, name in FILES.items():
            z.writestr(
                name, ",".join(HEADERS[table]) + "\n" + ",".join(["1"] * len(HEADERS[table]))
            )
    download(tmp_path)
    assert {p.name for p in (tmp_path / "raw").iterdir()} == set(FILES.values())
    assert not (tmp_path / "escape").exists()
    with pytest.raises(FileExistsError):
        download(tmp_path)


def test_public_never_sends_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "x")

    def fetch(req: Request, timeout: int) -> io.BytesIO:
        assert req.get_header("Authorization") is None
        return io.BytesIO(b"{}")

    monkeypatch.setattr("ingestion.download.urlopen", fetch)
    with pytest.raises(ValueError, match="Incomplete"):
        download(tmp_path)
    with pytest.raises(ValueError, match="license"):
        download(tmp_path, public=True)
