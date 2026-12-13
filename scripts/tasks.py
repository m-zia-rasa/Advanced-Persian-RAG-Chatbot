"""Cross-platform task runner (works on Windows, Linux, macOS; no `make` needed).

Usage:  python scripts/tasks.py <task>
Code quality: lint | format | typecheck | test | check | licences
Database (needs the stack running): migrate
Local stack (needs Docker Desktop): env-init | up | stack-check | ps | logs | down | reset
Each task runs tools from the *current* Python environment (``python -m ...``).
"""

from __future__ import annotations

import subprocess  # noqa: S404 - fixed argument lists only, no shell
import sys
from pathlib import Path

import devstack

PY = sys.executable
ROOT = Path(__file__).resolve().parent.parent

QUALITY: dict[str, list[list[str]]] = {
    "lint": [[PY, "-m", "ruff", "check", "."], [PY, "-m", "ruff", "format", "--check", "."]],
    "format": [[PY, "-m", "ruff", "check", "--fix", "."], [PY, "-m", "ruff", "format", "."]],
    "typecheck": [[PY, "-m", "mypy"]],
    "test": [[PY, "-m", "pytest"]],
}
QUALITY["check"] = QUALITY["lint"] + QUALITY["typecheck"] + QUALITY["test"]
QUALITY["migrate"] = [[PY, "-m", "alembic", "upgrade", "head"]]
QUALITY["licences"] = [[PY, "scripts/licences.py", "--check"]]

STACK: dict[str, list[str]] = {
    "up": ["up", "-d", "--wait"],
    "ps": ["ps"],
    "logs": ["logs", "--tail", "100"],
    "down": ["down"],
}
TASK_NAMES = [*QUALITY, "env-init", *STACK, "stack-check", "reset"]


def _run(cmd: list[str]) -> int:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, check=False, cwd=ROOT).returncode  # noqa: S603


def _capture(cmd: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(  # noqa: S603
            cmd, check=False, cwd=ROOT, capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    return proc.returncode, (proc.stdout or proc.stderr)


def env_init() -> int:
    target = ROOT / devstack.ENV_FILE
    if target.exists():
        print(".env already exists - not touched. Delete it yourself if you want new passwords.")
        return 1
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    target.write_text(devstack.generate_env(example), encoding="utf-8")
    print("Created .env with fresh random passwords (it is ignored by git; never share it).")
    return 0


def stack_check() -> int:
    env_path = ROOT / devstack.ENV_FILE
    if not env_path.exists():
        print("No .env found. Run: python scripts/tasks.py env-init")
        return 1
    env = devstack.parse_env(env_path.read_text(encoding="utf-8"))
    failed = 0
    for result in devstack.stack_check(_capture, env):
        print(f"[{'PASS' if result.ok else 'FAIL'}] {result.name}: {result.detail}")
        failed += 0 if result.ok else 1
    print("\nOK: stack-check" if failed == 0 else f"\nFAILED: {failed} check(s)")
    return 0 if failed == 0 else 1


def reset() -> int:
    print("This DELETES the local database and queue volumes (development data only).")
    if input("Type RESET to continue: ").strip() != "RESET":
        print("Cancelled.")
        return 1
    return _run([*devstack.compose_command(), "down", "-v"])


def main(argv: list[str]) -> int:
    name = argv[1] if len(argv) > 1 else "check"
    if name not in TASK_NAMES:
        print(f"Unknown task '{name}'. Available: {', '.join(TASK_NAMES)}")
        return 2
    if name in QUALITY:
        for cmd in QUALITY[name]:
            if _run(cmd) != 0:
                print(f"\nFAILED: {name}")
                return 1
        print(f"\nOK: {name}")
        return 0
    if name == "env-init":
        return env_init()
    if name == "stack-check":
        return stack_check()
    if name == "reset":
        return reset()
    code = _run([*devstack.compose_command(), *STACK[name]])
    print(f"\n{'OK' if code == 0 else 'FAILED'}: {name}")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
