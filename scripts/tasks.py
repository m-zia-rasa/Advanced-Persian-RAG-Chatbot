"""Cross-platform task runner (works on Windows, Linux, macOS; no `make` needed).

Usage:  python scripts/tasks.py [lint|format|typecheck|test|check]
Each task runs the tool from the *current* Python environment (``python -m ...``),
so activate your virtual environment first or call ``.venv/Scripts/python`` directly.
"""

from __future__ import annotations

import subprocess  # noqa: S404 - fixed argument lists only, no shell
import sys

PY = sys.executable

TASKS: dict[str, list[list[str]]] = {
    "lint": [[PY, "-m", "ruff", "check", "."], [PY, "-m", "ruff", "format", "--check", "."]],
    "format": [[PY, "-m", "ruff", "check", "--fix", "."], [PY, "-m", "ruff", "format", "."]],
    "typecheck": [[PY, "-m", "mypy"]],
    "test": [[PY, "-m", "pytest"]],
}
TASKS["check"] = TASKS["lint"] + TASKS["typecheck"] + TASKS["test"]


def main(argv: list[str]) -> int:
    name = argv[1] if len(argv) > 1 else "check"
    if name not in TASKS:
        print(f"Unknown task '{name}'. Available: {', '.join(TASKS)}")
        return 2
    for cmd in TASKS[name]:
        print(f"\n$ {' '.join(cmd[1:])}", flush=True)
        if subprocess.run(cmd, check=False).returncode != 0:  # noqa: S603
            print(f"\nFAILED: {name}")
            return 1
    print(f"\nOK: {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
