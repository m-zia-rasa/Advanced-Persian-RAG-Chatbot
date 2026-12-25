"""Cross-platform task runner (works on Windows, Linux, macOS; no `make` needed).

Usage:  python scripts/tasks.py <task>
First time / after dependency changes: setup
Code quality: lint | format | typecheck | test | check | licences | secrets
Run locally (needs the stack): api (http://127.0.0.1:8000/health) | worker
Database (needs the stack running): migrate
Local stack (needs Docker Desktop):
  env-init | env-fix | up | stack-check | db-check | db-backup | db-restore
  ps | logs | down | reset
Each task runs tools from the *current* Python environment (``python -m ...``).
"""

from __future__ import annotations

import importlib.util
import subprocess  # noqa: S404 - fixed argument lists only, no shell
import sys
import time
from datetime import datetime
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
QUALITY["licences"] = [[PY, "scripts/licences.py", "--check"]]
QUALITY["secrets"] = [[PY, "scripts/scan_secrets.py"]]
QUALITY["api"] = [[PY, "-m", "uvicorn", "rag.api.app:create_app", "--factory", "--port", "8000"]]
QUALITY["worker"] = [
    [PY, "-m", "celery", "-A", "rag.worker.app", "worker", "-l", "info", "-P", "solo"]
]

STACK: dict[str, list[str]] = {
    "up": ["up", "-d", "--wait"],
    "ps": ["ps"],
    "logs": ["logs", "--tail", "100"],
    "down": ["down"],
}
TASK_NAMES = [
    *QUALITY,
    "env-init",
    "env-fix",
    *STACK,
    "stack-check",
    "db-check",
    "migrate",
    "reset",
]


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


def _host_login(url: str) -> tuple[bool, str]:
    """Try to log in to the database the way the application does (from this computer)."""
    import psycopg

    try:
        with psycopg.connect(url, connect_timeout=5) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        lines = str(exc).strip().splitlines()
        return False, lines[0] if lines else repr(exc)
    return True, "login OK"


def _listeners(port: int) -> list[str]:
    """Programs listening on a TCP port (Windows only; empty list elsewhere)."""
    if sys.platform != "win32":
        return []
    code, out = _capture(["netstat", "-ano", "-p", "tcp"])
    if code != 0:
        return []
    return [
        " ".join(line.split())
        for line in out.splitlines()
        if f":{port} " in line and "LISTENING" in line
    ]


def _load_env() -> dict[str, str] | None:
    env_path = ROOT / devstack.ENV_FILE
    if not env_path.exists():
        print("No .env found. Run: python scripts/tasks.py env-init")
        return None
    return devstack.parse_env(env_path.read_text(encoding="utf-8"))


def db_check() -> int:
    env = _load_env()
    if env is None:
        return 1
    diagnosis = devstack.diagnose_database(_capture, env, _host_login, _listeners)
    for line in diagnosis.findings + diagnosis.advice:
        print(line)
    print("\nOK: db-check" if diagnosis.ok else "\nFAILED: db-check")
    return 0 if diagnosis.ok else 1


def migrate() -> int:
    env = _load_env()
    if env is None:
        return 1
    ok, message = _host_login(env.get("DATABASE_URL", ""))
    if not ok:
        print(f"Cannot log in to the database: {message}\n")
        return db_check()
    code = _run([PY, "-m", "alembic", "upgrade", "head"])
    print(f"\n{'OK' if code == 0 else 'FAILED'}: migrate")
    return code


def setup() -> int:
    """Upgrade pip and install the project; retry (without pip's cache) on network problems."""
    attempts = 3
    for attempt in range(1, attempts + 1):
        if attempt > 1:
            print(f"\nRetrying without pip's download cache (attempt {attempt} of {attempts})...")
            time.sleep(3)
        if all(_run(cmd) == 0 for cmd in devstack.install_commands(PY, attempt)):
            print("\nOK: setup")
            return 0
    print("\nFAILED: setup")
    print("The download from PyPI failed. Check your internet connection, turn the VPN off or on,")
    print("then run this command again. If it still fails, send the last 30 lines of output.")
    return 1


def _preflight() -> bool:
    """Stop early with a clear message when dependencies are not installed."""
    absent = devstack.missing_modules(lambda name: importlib.util.find_spec(name) is not None)
    if absent:
        print(f"Missing Python packages: {', '.join(absent)}")
        print("Run this first:  python scripts/tasks.py setup")
        return False
    return True


def env_init() -> int:
    target = ROOT / devstack.ENV_FILE
    if target.exists():
        print(".env already exists - not touched. Delete it yourself if you want new passwords.")
        return 1
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    target.write_text(devstack.generate_env(example), encoding="utf-8")
    print("Created .env with fresh random passwords (it is ignored by git; never share it).")
    return 0


def env_fix() -> int:
    env_path = ROOT / devstack.ENV_FILE
    if not env_path.exists():
        print("No .env found. Run: python scripts/tasks.py env-init")
        return 1
    old = env_path.read_text(encoding="utf-8")
    new = devstack.fix_env_hosts(old)
    if new == old.rstrip("\n") + "\n" and "@localhost:" not in old:
        print(".env already uses 127.0.0.1 - nothing to change.")
        return 0
    env_path.write_text(new, encoding="utf-8")
    print("Updated .env: database/queue URLs now use 127.0.0.1 instead of localhost.")
    return 0


def stack_check() -> int:
    env = _load_env()
    if env is None:
        return 1
    failed = 0
    for result in devstack.stack_check(_capture, env, _host_login):
        print(f"[{'PASS' if result.ok else 'FAIL'}] {result.name}: {result.detail}")
        failed += 0 if result.ok else 1
    print("\nOK: stack-check" if failed == 0 else f"\nFAILED: {failed} check(s)")
    return 0 if failed == 0 else 1


def db_backup() -> int:
    env = _load_env()
    if env is None:
        return 1
    folder = ROOT / devstack.BACKUP_DIR
    folder.mkdir(exist_ok=True)
    target = folder / f"rag-{datetime.now().strftime('%Y%m%d-%H%M%S')}.dump"
    cmd = devstack.backup_command(env)
    print(f"\n$ {' '.join(cmd)} > {target.relative_to(ROOT)}", flush=True)
    with target.open("wb") as out:
        code = subprocess.run(cmd, check=False, cwd=ROOT, stdout=out).returncode  # noqa: S603
    size = target.stat().st_size
    head = target.read_bytes()[:8]
    if code != 0 or not devstack.is_valid_dump(head, size):
        target.unlink(missing_ok=True)
        print("FAILED: db-backup (is the stack running? try: tasks.py up)")
        return 1
    print(f"OK: db-backup -> {target.relative_to(ROOT)} ({size:,} bytes)")
    print("Also copy the object files folder (OBJECT_STORE_PATH, default data/objects).")
    return 0


def db_restore(argv: list[str]) -> int:
    env = _load_env()
    if env is None:
        return 1
    if len(argv) < 3:
        print("Usage: python scripts/tasks.py db-restore backups/<file>.dump")
        return 2
    source = ROOT / argv[2]
    if not source.is_file() or not devstack.is_valid_dump(
        source.read_bytes()[:8], source.stat().st_size
    ):
        print(f"Not a valid dump file: {argv[2]}")
        return 1
    print("This REPLACES the content of the development database with the backup.")
    if input("Type RESTORE to continue: ").strip() != "RESTORE":
        print("Cancelled.")
        return 1
    with source.open("rb") as handle:
        code = subprocess.run(  # noqa: S603
            devstack.restore_command(env), check=False, cwd=ROOT, stdin=handle
        ).returncode
    print(
        "OK: db-restore"
        if code == 0
        else "FINISHED with messages: check them (warnings about roles are normal on a new server)"
    )
    return 0 if code == 0 else 1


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
    if (
        name not in ("setup", "env-init", "env-fix", "licences")
        and name in QUALITY
        and not _preflight()
    ):
        return 1
    if name == "setup":
        return setup()
    if name in QUALITY:
        for cmd in QUALITY[name]:
            if _run(cmd) != 0:
                print(f"\nFAILED: {name}")
                return 1
        print(f"\nOK: {name}")
        return 0
    if name == "env-init":
        return env_init()
    if name == "env-fix":
        return env_fix()
    if name == "stack-check":
        return stack_check()
    if name == "db-check":
        return db_check()
    if name == "migrate":
        return migrate()
    if name == "db-backup":
        return db_backup()
    if name == "db-restore":
        return db_restore(argv)
    if name == "reset":
        return reset()
    code = _run([*devstack.compose_command(), *STACK[name]])
    print(f"\n{'OK' if code == 0 else 'FAILED'}: {name}")
    if code != 0:
        print("Hint: if you saw 'failed to connect to the docker API', open Docker Desktop,")
        print("wait until it is ready, and run the command again.")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
