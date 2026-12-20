"""Test that tools that are named in two places have the same version."""

import re
import tomllib
from pathlib import Path

PROJECT = Path(__file__).parent.parent


def test_pre_commit_runs_the_locked_ruff():
    """Otherwise a commit and `make check` can disagree."""
    lock = tomllib.loads((PROJECT / "uv.lock").read_text(encoding="utf-8"))
    (locked,) = [p["version"] for p in lock["package"] if p["name"] == "ruff"]
    hooks = (PROJECT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    match = re.search(r"ruff-pre-commit\n +rev: v(\S+)", hooks)
    assert match is not None
    assert match.group(1) == locked
