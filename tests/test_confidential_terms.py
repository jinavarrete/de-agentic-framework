from pathlib import Path

import pytest

from devtools.confidential_terms import Finding, compile_pattern, load_terms, main, scan_file


@pytest.fixture
def terms_file(tmp_path: Path) -> Path:
    path = tmp_path / ".confidential-terms"
    path.write_text("# fictional names\nacme\n\n  globex  \n", encoding="utf-8")
    return path


def test_load_terms_skips_comments_and_blank_lines(terms_file: Path) -> None:
    assert load_terms(terms_file) == ["acme", "globex"]


def test_compile_pattern_returns_none_without_terms() -> None:
    assert compile_pattern([]) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Built for ACME", ["ACME"]),
        ("see acme-corp and globex_dw", ["acme", "globex"]),
        ("acmetrics is a different word", []),
        ("superacme too", []),
    ],
)
def test_pattern_is_case_insensitive_and_boundary_aware(text: str, expected: list[str]) -> None:
    pattern = compile_pattern(["acme", "globex"])
    assert pattern is not None
    assert [match.group(0) for match in pattern.finditer(text)] == expected


def test_scan_file_reports_path_and_line(tmp_path: Path) -> None:
    pattern = compile_pattern(["acme"])
    assert pattern is not None
    target = tmp_path / "acme_notes.md"
    target.write_text("first line\nworked for Acme\n", encoding="utf-8")

    findings = scan_file(target, pattern)

    assert findings == [Finding(target, 0, "acme"), Finding(target, 2, "Acme")]


def test_scan_file_only_checks_path_of_binary_files(tmp_path: Path) -> None:
    pattern = compile_pattern(["acme"])
    assert pattern is not None
    target = tmp_path / "logo.png"
    target.write_bytes(b"\x89PNG\0acme")

    assert scan_file(target, pattern) == []


def test_main_skips_when_terms_file_is_missing(tmp_path: Path) -> None:
    target = tmp_path / "file.md"
    target.write_text("acme", encoding="utf-8")

    assert main(["--terms-file", str(tmp_path / "missing"), str(target)]) == 0


def test_main_fails_on_findings(
    terms_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clean = tmp_path / "clean.md"
    clean.write_text("Olist orders", encoding="utf-8")
    dirty = tmp_path / "dirty.md"
    dirty.write_text("Olist orders for Globex", encoding="utf-8")

    assert main(["--terms-file", str(terms_file), str(clean)]) == 0
    assert main(["--terms-file", str(terms_file), str(clean), str(dirty)]) == 1
    assert "dirty.md:1: confidential term 'Globex'" in capsys.readouterr().out


def test_main_never_flags_the_denylist_itself(terms_file: Path) -> None:
    assert main(["--terms-file", str(terms_file), str(terms_file)]) == 0
