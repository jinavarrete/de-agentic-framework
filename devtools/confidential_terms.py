"""Block commits that mention confidential terms.

The term list lives in a git-ignored local file (``.confidential-terms`` by default, one term per
line, ``#`` for comments), so the names it protects never enter the repository. When the file is
absent the check is skipped, which keeps forks and CI working without it.

Matching is case-insensitive and anchored on alphanumeric boundaries: ``acme`` matches
``ACME-corp`` and ``acme_dw`` but not ``acmetrics``. File paths are checked as well as contents.

Usage (normally invoked by pre-commit with the staged files)::

    python -m devtools.confidential_terms [--terms-file PATH] FILE [FILE ...]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TERMS_FILE = Path(".confidential-terms")
TERMS_FILE_ENV = "CONFIDENTIAL_TERMS_FILE"
_BINARY_SNIFF_BYTES = 8192


@dataclass(frozen=True)
class Finding:
    """A confidential term found in a file path (``line == 0``) or on a content line."""

    path: Path
    line: int
    term: str

    def __str__(self) -> str:
        where = str(self.path) if self.line == 0 else f"{self.path}:{self.line}"
        return f"{where}: confidential term '{self.term}'"


def load_terms(path: Path) -> list[str]:
    """Read terms from ``path``, ignoring blank lines and ``#`` comments."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [term for raw in lines if (term := raw.strip()) and not term.startswith("#")]


def compile_pattern(terms: Iterable[str]) -> re.Pattern[str] | None:
    """Build one case-insensitive regex for all terms, or ``None`` if there are none."""
    # Longest first so overlapping terms report the most specific match.
    alternatives = sorted({re.escape(term) for term in terms}, key=len, reverse=True)
    if not alternatives:
        return None
    return re.compile(rf"(?<![a-z0-9])(?:{'|'.join(alternatives)})(?![a-z0-9])", re.IGNORECASE)


def scan_file(path: Path, pattern: re.Pattern[str]) -> list[Finding]:
    """Return every match in the file's path and, for text files, in its contents."""
    findings = [Finding(path, 0, match.group(0)) for match in pattern.finditer(path.as_posix())]
    data = path.read_bytes()
    if b"\0" in data[:_BINARY_SNIFF_BYTES]:  # binary: only the path is meaningful
        return findings
    text = data.decode("utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        findings.extend(Finding(path, lineno, match.group(0)) for match in pattern.finditer(line))
    return findings


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check; return 1 if any staged file mentions a confidential term."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("files", nargs="*", type=Path, help="files to scan")
    parser.add_argument(
        "--terms-file",
        type=Path,
        default=Path(os.environ.get(TERMS_FILE_ENV, DEFAULT_TERMS_FILE)),
        help=f"denylist file (default: ${TERMS_FILE_ENV} or {DEFAULT_TERMS_FILE})",
    )
    args = parser.parse_args(argv)

    terms_file: Path = args.terms_file
    if not terms_file.is_file():
        print(f"confidential-terms: {terms_file} not found, check skipped.", file=sys.stderr)
        return 0
    pattern = compile_pattern(load_terms(terms_file))
    if pattern is None:
        return 0

    denylist = terms_file.resolve()
    findings = [
        finding
        for path in args.files
        if path.is_file() and path.resolve() != denylist
        for finding in scan_file(path, pattern)
    ]
    for finding in findings:
        print(finding)
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
