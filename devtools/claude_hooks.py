"""Claude Code hooks for this repository (wired in ``.claude/settings.json``).

Two hooks, both reading the hook event as JSON on stdin:

``guard-bash`` (PreToolUse, Bash)
    Blocks git commands that would bypass the quality gates or rewrite shared history:
    ``--no-verify`` (and ``commit -n``), overriding ``core.hooksPath``, and forced pushes.
    Pushing and publishing are not blocked here; ``.claude/settings.json`` makes them ask a human.

``format-python`` (PostToolUse, Edit/Write)
    Runs ``ruff format`` and ``ruff check --fix`` on an edited Python file and reports any
    finding that could not be fixed automatically, so the assistant fixes it immediately.

Exit codes follow the Claude Code hook contract: 0 lets the action proceed, 2 blocks it (or, after
the fact, feeds stderr back to the assistant), anything else is a non-blocking hook error. The
guard fails open on malformed input: the git pre-commit hook remains the authoritative gate.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ALLOW = 0
BLOCK = 2
HOOK_ERROR = 1

_SEGMENT_SEPARATORS = re.compile(r"&&|\|\||[;|\n]")
# Global git options that take a separate value: `git -C <path> ...`, `git -c <k=v> ...`.
_GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
_COMMIT_SHORT_FLAGS_WITH_NO_VERIFY = re.compile(r"^-[a-zA-Z]*n[a-zA-Z]*$")
_FORCE_FLAGS = {"--force", "-f", "--force-with-lease", "--force-if-includes"}


def _tokenize(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:  # unbalanced quotes: fall back to a rough split
        return segment.split()


def _git_invocation(tokens: list[str]) -> tuple[list[str], str | None, list[str]] | None:
    """Split ``git [global options] <subcommand> [args]``; ``None`` if not a git call."""
    if not tokens or Path(tokens[0]).name not in {"git", "git.exe"}:
        return None
    global_opts: list[str] = []
    index = 1
    while index < len(tokens) and tokens[index].startswith("-"):
        global_opts.append(tokens[index])
        if tokens[index] in _GIT_OPTIONS_WITH_VALUE and index + 1 < len(tokens):
            global_opts.append(tokens[index + 1])
            index += 1
        index += 1
    if index >= len(tokens):
        return global_opts, None, []
    return global_opts, tokens[index], tokens[index + 1 :]


def check_git_command(command: str) -> str | None:
    """Return why ``command`` must be blocked, or ``None`` if it is allowed."""
    for segment in _SEGMENT_SEPARATORS.split(command):
        invocation = _git_invocation(_tokenize(segment.strip()))
        if invocation is None:
            continue
        global_opts, subcommand, args = invocation

        if any(opt.startswith("core.hooksPath") for opt in global_opts) or (
            subcommand == "config" and any(arg == "core.hooksPath" for arg in args)
        ):
            return "Changing core.hooksPath disables the repository's git hooks."
        if "--no-verify" in args or (
            subcommand == "commit"
            and any(_COMMIT_SHORT_FLAGS_WITH_NO_VERIFY.match(arg) for arg in args)
        ):
            return (
                "Never bypass git hooks (--no-verify). Fix the failing check, or change the rule "
                "in a reviewed commit."
            )
        if subcommand == "push" and (
            _FORCE_FLAGS.intersection(args) or any(arg.startswith("+") for arg in args)
        ):
            return "Forced pushes rewrite shared history; leave them to a human."
    return None


def guard_bash(event: dict[str, Any]) -> int:
    """PreToolUse hook: block dangerous git commands."""
    command = event.get("tool_input", {}).get("command", "")
    reason = check_git_command(command) if isinstance(command, str) else None
    if reason is None:
        return ALLOW
    print(f"Blocked by repository policy: {reason}", file=sys.stderr)
    return BLOCK


def format_python(event: dict[str, Any]) -> int:
    """PostToolUse hook: format and lint the Python file that was just written."""
    file_path = event.get("tool_input", {}).get("file_path", "")
    if not isinstance(file_path, str) or Path(file_path).suffix not in {".py", ".pyi"}:
        return ALLOW
    if not Path(file_path).is_file():
        return ALLOW
    ruff = [sys.executable, "-m", "ruff"]
    subprocess.run([*ruff, "format", "--quiet", file_path], check=False)  # noqa: S603
    lint = subprocess.run(  # noqa: S603
        [*ruff, "check", "--fix", "--quiet", file_path],
        check=False,
        capture_output=True,
        text=True,
    )
    if lint.returncode == 0:
        return ALLOW
    print(f"ruff found issues it could not fix:\n{lint.stdout}{lint.stderr}", file=sys.stderr)
    return BLOCK


_HOOKS = {"guard-bash": guard_bash, "format-python": format_python}


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch to the hook named in ``argv`` with the JSON event read from stdin."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0] not in _HOOKS:
        print(f"usage: python -m devtools.claude_hooks {{{','.join(_HOOKS)}}}", file=sys.stderr)
        return HOOK_ERROR
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"claude_hooks: invalid hook input ({error}); skipped.", file=sys.stderr)
        return HOOK_ERROR
    if not isinstance(event, dict):
        return HOOK_ERROR
    return _HOOKS[args[0]](event)


if __name__ == "__main__":
    raise SystemExit(main())
