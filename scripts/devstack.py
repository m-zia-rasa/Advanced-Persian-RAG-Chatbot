"""Helpers for the local Docker stack: .env generation and health checks (testable offline)."""

from __future__ import annotations

import re
import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

COMPOSE_FILE = "infra/docker-compose.yml"
ENV_FILE = ".env"

Runner = Callable[[list[str]], tuple[int, str]]
HostLogin = Callable[[str], tuple[bool, str]]  # URL -> (login worked, message)
Listeners = Callable[[int], list[str]]  # port -> lines describing programs listening on it

# Docker publishes the ports on IPv4 loopback only. "localhost" resolves to ::1 first on Windows,
# and every connection then waits for an IPv6 timeout (minutes in a test run) - so use the number.
LOOPBACK = "127.0.0.1"

# Uncommon host ports: avoid clashes with a PostgreSQL/Valkey already installed on the computer.
DEFAULT_POSTGRES_PORT = "55432"
DEFAULT_VALKEY_PORT = "56379"

_ASSIGNMENT = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")


def parse_env(text: str) -> dict[str, str]:
    """Parse simple KEY=VALUE lines (comments and blank lines ignored)."""
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _ASSIGNMENT.match(line)
        if match:
            values[match.group(1)] = match.group(2).strip().strip("\"'")
    return values


def generate_env(
    example_text: str, token: Callable[[], str] = lambda: secrets.token_urlsafe(24)
) -> str:
    """Turn ``.env.example`` into a local ``.env`` with fresh random passwords."""
    user, db, pg_port, vk_port = "rag_admin", "rag", DEFAULT_POSTGRES_PORT, DEFAULT_VALKEY_PORT
    pg_password, vk_password = token(), token()
    overrides = {
        "POSTGRES_USER": user,
        "POSTGRES_PASSWORD": pg_password,
        "POSTGRES_DB": db,
        "POSTGRES_PORT": pg_port,
        "VALKEY_PASSWORD": vk_password,
        "VALKEY_PORT": vk_port,
        "AUTH_DEV_SECRET": token() + token(),
        "DATABASE_URL": f"postgresql://{user}:{pg_password}@{LOOPBACK}:{pg_port}/{db}",
        "REDIS_URL": f"redis://:{vk_password}@{LOOPBACK}:{vk_port}/0",
    }
    out: list[str] = []
    for line in example_text.splitlines():
        match = _ASSIGNMENT.match(line)
        if match and match.group(1) in overrides:
            out.append(f"{match.group(1)}={overrides[match.group(1)]}")
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def compose_command() -> list[str]:
    return ["docker", "compose", "--env-file", ENV_FILE, "-f", COMPOSE_FILE]


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


def stack_check(
    run: Runner, env: Mapping[str, str], host_login: HostLogin | None = None
) -> list[CheckResult]:
    """Check Docker, PostgreSQL (+ pgvector) and Valkey. ``run`` returns (exit code, output)."""
    user = env.get("POSTGRES_USER", "rag_admin")
    db = env.get("POSTGRES_DB", "rag")
    password = env.get("VALKEY_PASSWORD", "")
    compose = compose_command()
    results: list[CheckResult] = []

    code, out = run(["docker", "info", "--format", "{{.ServerVersion}}"])
    results.append(CheckResult("docker engine reachable", code == 0, out.strip() or "no output"))
    if code != 0:
        return results

    code, out = run([*compose, "exec", "-T", "postgres", "pg_isready", "-U", user, "-d", db])
    results.append(CheckResult("postgres accepts connections", code == 0, out.strip()))

    sql = "SHOW server_version"
    code, out = run([*compose, "exec", "-T", "postgres", "psql", "-U", user, "-d", db, "-tAc", sql])
    version = out.strip()
    results.append(
        CheckResult("postgres major version is 18", code == 0 and version.startswith("18"), version)
    )

    sql = "SELECT extversion FROM pg_extension WHERE extname='vector'"
    code, out = run([*compose, "exec", "-T", "postgres", "psql", "-U", user, "-d", db, "-tAc", sql])
    ext = out.strip()
    results.append(
        CheckResult("pgvector extension installed", code == 0 and bool(ext), ext or "missing")
    )

    if host_login is not None:
        url = env.get("DATABASE_URL", "")
        ok, message = host_login(url) if url else (False, "DATABASE_URL missing in .env")
        results.append(
            CheckResult("postgres login from this computer (port published)", ok, message)
        )

    cmd = [
        *compose,
        "exec",
        "-T",
        "valkey",
        "valkey-cli",
        "-a",
        password,
        "--no-auth-warning",
        "ping",
    ]
    code, out = run(cmd)
    results.append(
        CheckResult("valkey answers PING", code == 0 and out.strip() == "PONG", out.strip())
    )
    return results


@dataclass(frozen=True)
class Diagnosis:
    ok: bool
    findings: list[str] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


def database_password(url: str) -> str:
    """Password part of a database URL (empty if none)."""
    return unquote(urlsplit(url).password or "")


def database_port(url: str) -> int:
    return urlsplit(url).port or 5432


def diagnose_database(
    run: Runner, env: Mapping[str, str], host_login: HostLogin, listeners: Listeners
) -> Diagnosis:
    """Explain why the application cannot log in to the dev database (plain-language findings)."""
    url = env.get("DATABASE_URL", "")
    if not url:
        return Diagnosis(False, ["DATABASE_URL is missing in .env"], ["Run: tasks.py env-init"])
    user = urlsplit(url).username or env.get("POSTGRES_USER", "rag_admin")
    db = (urlsplit(url).path or "/rag").lstrip("/")
    port = database_port(url)

    code, out = run(["docker", "info", "--format", "{{.ServerVersion}}"])
    if code != 0:
        return Diagnosis(
            False,
            ["Docker is not reachable: " + out.strip()[:200]],
            ["Open Docker Desktop, wait until it is ready, then run: tasks.py up"],
        )

    pw = database_password(url)
    inside_cmd = [*compose_command(), "exec", "-T", "-e", f"PGPASSWORD={pw}", "postgres"]
    inside_cmd += ["psql", "-h", "127.0.0.1", "-U", user, "-d", db, "-tAc", "SELECT 1"]
    code, out = run(inside_cmd)
    inside_ok = code == 0 and out.strip() == "1"
    host_ok, host_message = host_login(url)

    if inside_ok and host_ok:
        return Diagnosis(True, ["Password works inside the container and from this computer."])
    if inside_ok and not host_ok:
        found = listeners(port)
        findings = [
            "The password in .env is correct (it works inside the Docker container).",
            f"But logging in from this computer to port {port} fails: {host_message}",
        ]
        if found:
            findings.append(f"Programs listening on port {port}:")
            findings += ["  " + line for line in found]
        return Diagnosis(
            False,
            findings,
            [
                f"Most likely another program on this computer answers on port {port}.",
                "Fix: stop that program, or use other ports: run tasks.py down, tasks.py reset,",
                "delete .env, run tasks.py env-init (new .env uses ports "
                f"{DEFAULT_POSTGRES_PORT}/{DEFAULT_VALKEY_PORT}), then tasks.py up.",
            ],
        )
    return Diagnosis(
        False,
        [
            "The password in .env is rejected by the database inside the Docker container.",
            "The saved database volume was probably created with a different password.",
        ],
        [
            "Fix (deletes development data only): tasks.py down, tasks.py reset,",
            "delete .env, tasks.py env-init, tasks.py up.",
        ],
    )


def fix_env_hosts(env_text: str) -> str:
    """Replace ``@localhost:`` by ``@127.0.0.1:`` in the URL lines of an existing ``.env``."""
    lines = []
    for line in env_text.splitlines():
        match = _ASSIGNMENT.match(line)
        if match and match.group(1) in {"DATABASE_URL", "REDIS_URL"}:
            line = line.replace("@localhost:", f"@{LOOPBACK}:")
        lines.append(line)
    return "\n".join(lines) + "\n"


REQUIRED_MODULES = (
    "rag",
    "pydantic_settings",
    "sqlalchemy",
    "alembic",
    "psycopg",
    "jwt",
    "fastapi",
    "httpx2",
    "yaml",
)


def missing_modules(is_importable: Callable[[str], bool]) -> list[str]:
    """Names of required third-party modules that cannot be imported."""
    return [name for name in REQUIRED_MODULES if not is_importable(name)]


def install_commands(python: str, attempt: int) -> list[list[str]]:
    """pip commands for ``setup``: upgrade pip, then install; later attempts skip the cache."""
    base = [python, "-m", "pip"]
    no_cache = ["--no-cache-dir"] if attempt > 1 else []
    return [
        [*base, "install", "--upgrade", "pip", *no_cache],
        [*base, "install", "-e", ".[dev]", *no_cache],
    ]


BACKUP_DIR = "backups"
DUMP_MAGIC = b"PGDMP"  # first bytes of a pg_dump custom-format archive


def backup_command(env: Mapping[str, str]) -> list[str]:
    """Command whose standard output is a compressed custom-format dump of the dev database."""
    user = env.get("POSTGRES_USER", "rag_admin")
    db = env.get("POSTGRES_DB", "rag")
    return [*compose_command(), "exec", "-T", "postgres", "pg_dump", "-U", user, "-d", db, "-Fc"]


def restore_command(env: Mapping[str, str]) -> list[str]:
    """Command that reads a custom-format dump on standard input and replaces the database."""
    user = env.get("POSTGRES_USER", "rag_admin")
    db = env.get("POSTGRES_DB", "rag")
    cmd = [*compose_command(), "exec", "-T", "postgres", "pg_restore", "-U", user, "-d", db]
    return [*cmd, "--clean", "--if-exists", "--no-owner"]


def is_valid_dump(head: bytes, size: int) -> bool:
    return size > 100 and head.startswith(DUMP_MAGIC)
