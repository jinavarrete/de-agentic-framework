import io
import json
from pathlib import Path

import pytest

from devtools.claude_hooks import ALLOW, BLOCK, HOOK_ERROR, check_git_command, main


@pytest.mark.parametrize(
    "command",
    [
        'git commit --no-verify -m "wip"',
        'git commit -n -m "wip"',
        'git commit -anm "wip"',
        "git push --no-verify origin feature",
        "uv run pytest && git commit --no-verify",
        "git -C /repo commit --no-verify",
        "git -c core.hooksPath=/dev/null commit -m x",
        "git config core.hooksPath .nohooks",
        "git push --force origin main",
        "git push -f",
        "git push --force-with-lease origin feature",
        "git push origin +main",
    ],
)
def test_blocks_gate_bypass_and_forced_pushes(command: str) -> None:
    assert check_git_command(command) is not None


@pytest.mark.parametrize(
    "command",
    [
        'git commit -m "feat: add simulator"',
        'git commit -am "fix: typo"',
        "git push origin feature/simulator",
        "git status --short",
        'echo "--no-verify is forbidden here"',
        "uv run pytest -n auto",
        "",
    ],
)
def test_allows_regular_commands(command: str) -> None:
    assert check_git_command(command) is None


def _run(hook: str, event: object, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(event)))
    return main([hook])


def test_guard_bash_exit_codes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    blocked = {"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify"}}
    allowed = {"tool_name": "Bash", "tool_input": {"command": "git status"}}

    assert _run("guard-bash", blocked, monkeypatch) == BLOCK
    assert "Blocked by repository policy" in capsys.readouterr().err
    assert _run("guard-bash", allowed, monkeypatch) == ALLOW


def test_format_python_formats_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "module.py"
    target.write_text('"""A module that only needs formatting."""\nx   =  1\n', encoding="utf-8")

    result = _run("format-python", {"tool_input": {"file_path": str(target)}}, monkeypatch)

    assert result == ALLOW
    content = target.read_text(encoding="utf-8")
    assert "x = 1\n" in content
    assert "x   =" not in content


def test_format_python_reports_unfixable_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "module.py"
    target.write_text("print(undefined_name)\n", encoding="utf-8")

    result = _run("format-python", {"tool_input": {"file_path": str(target)}}, monkeypatch)

    assert result == BLOCK
    assert "F821" in capsys.readouterr().err


def test_format_python_ignores_non_python_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "notes.md"
    target.write_text("x   =  1\n", encoding="utf-8")

    assert _run("format-python", {"tool_input": {"file_path": str(target)}}, monkeypatch) == ALLOW
    assert target.read_text(encoding="utf-8") == "x   =  1\n"


def test_main_rejects_unknown_hook_and_bad_input(monkeypatch: pytest.MonkeyPatch) -> None:
    assert main(["unknown"]) == HOOK_ERROR
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert main(["guard-bash"]) == HOOK_ERROR
