"""Regression (L-017): an ignore rule silently kept packages/rag/db/models out of git."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIRS = ("packages", "tests", "scripts", "migrations")


def test_no_source_file_is_ignored_by_git() -> None:
    git = shutil.which("git")
    if git is None or not (ROOT / ".git").exists():
        pytest.skip("needs a git checkout")
    files = sorted(
        path.relative_to(ROOT).as_posix()
        for directory in SOURCE_DIRS
        for pattern in ("*.py", "*.json")
        for path in (ROOT / directory).rglob(pattern)
    )
    assert files
    # Bytes and NUL separators: text mode on Windows would add "\r" to each name (L-018).
    done = subprocess.run(  # noqa: S603
        [git, "check-ignore", "--no-index", "--stdin", "-z"],
        cwd=ROOT,
        input=b"".join(name.encode() + b"\0" for name in files),
        capture_output=True,
        check=False,
    )
    ignored = [name.decode() for name in done.stdout.split(b"\0") if name]
    assert done.returncode == 1, f"ignored source files: {ignored} {done.stderr.decode()}"
