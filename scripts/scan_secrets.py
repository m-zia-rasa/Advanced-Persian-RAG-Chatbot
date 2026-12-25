"""Fail if tracked files contain what looks like a real secret (run by CI and `tasks.py secrets`).

Looks for well-known key formats and private keys. It is a safety net, not a replacement for care:
keys belong in ``.env`` (ignored by git) or the host's secret store, never in the repository.
"""

from __future__ import annotations

import re
import subprocess  # noqa: S404 - fixed argument list
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
    "Groq API key": re.compile(r"gsk_[0-9A-Za-z]{30,}"),
    "Supabase secret key": re.compile(r"sb_secret_[0-9A-Za-z_-]{10,}"),
    "GitHub token": re.compile(r"gh[pousr]_[0-9A-Za-z]{30,}"),
    "AWS access key id": re.compile(r"AKIA[0-9A-Z]{16}"),
    "JWT": re.compile(r"eyJ[0-9A-Za-z_-]{15,}\.eyJ[0-9A-Za-z_-]{15,}\.[0-9A-Za-z_-]{10,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
}
SKIP_SUFFIXES = {".docx", ".pdf", ".png", ".jpg", ".zip", ".lock"}


def scan_text(name: str, text: str) -> list[str]:
    return [f"{name}: {label}" for label, pattern in PATTERNS.items() if pattern.search(text)]


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(  # noqa: S603
            ["git", "ls-files", "-z"],  # noqa: S607
            cwd=ROOT,
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8", "replace")
        return [ROOT / p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        skip = {".git", ".venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache"}
        return [p for p in ROOT.rglob("*") if p.is_file() and not skip & set(p.parts)]


def main() -> int:
    findings: list[str] = []
    for path in tracked_files():
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        findings += scan_text(str(path.relative_to(ROOT)), text)
    for line in findings:
        print("POSSIBLE SECRET:", line)
    print("OK: secrets" if not findings else f"FAILED: {len(findings)} possible secret(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
