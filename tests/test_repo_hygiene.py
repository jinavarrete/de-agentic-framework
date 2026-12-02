"""Guards for repository invariants: data, credentials and local material never get committed."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


@pytest.mark.parametrize(
    "path",
    [
        "_incoming_skills/some-skill/SKILL.md",
        ".confidential-terms",
        "data/raw/olist_orders_dataset.csv",
        "data/landing/2017-01-05/orders.csv",
        "warehouse.duckdb",
        ".env",
        ".env.local",
        "kaggle.json",
        "dbt_project/target/manifest.json",
    ],
)
def test_path_is_git_ignored(path: str) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", path],
        cwd=REPO_ROOT,
        check=False,
    )
    assert result.returncode == 0, f"{path} must be git-ignored"


def test_env_example_is_not_ignored() -> None:
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", ".env.example"],
        cwd=REPO_ROOT,
        check=False,
    )
    assert result.returncode == 1, ".env.example documents required variables and is committed"
