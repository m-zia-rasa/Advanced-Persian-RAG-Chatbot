"""Helpers for the local Docker stack: .env generation and health checks (testable offline)."""

from __future__ import annotations

import re
import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass

COMPOSE_FILE = "infra/docker-compose.yml"
ENV_FILE = ".env"

Runner = Callable[[list[str]], tuple[int, str]]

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
    user, db, pg_port, vk_port = "rag_admin", "rag", "5432", "6379"
    pg_password, vk_password = token(), token()
    overrides = {
        "POSTGRES_USER": user,
        "POSTGRES_PASSWORD": pg_password,
        "POSTGRES_DB": db,
        "POSTGRES_PORT": pg_port,
        "VALKEY_PASSWORD": vk_password,
        "VALKEY_PORT": vk_port,
        "DATABASE_URL": f"postgresql://{user}:{pg_password}@localhost:{pg_port}/{db}",
        "REDIS_URL": f"redis://:{vk_password}@localhost:{vk_port}/0",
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


def stack_check(run: Runner, env: Mapping[str, str]) -> list[CheckResult]:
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
