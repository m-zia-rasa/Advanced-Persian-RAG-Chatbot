import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
JOB: dict[str, Any] = WORKFLOW["jobs"]["check"]


def steps_text() -> str:
    return "\n".join(str(s) for s in JOB["steps"])


def test_workflow_has_read_only_permissions_and_a_timeout() -> None:
    assert WORKFLOW["permissions"] == {"contents": "read"}
    assert JOB["timeout-minutes"] <= 30


def test_third_party_actions_are_pinned_to_commit_hashes() -> None:
    uses = [s["uses"] for s in JOB["steps"] if "uses" in s]
    assert uses
    for ref in uses:
        assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", ref), ref


def test_service_images_are_pinned_and_match_the_dev_stack() -> None:
    compose = yaml.safe_load((ROOT / "infra" / "docker-compose.yml").read_text(encoding="utf-8"))
    assert JOB["services"]["postgres"]["image"] == compose["services"]["postgres"]["image"]
    assert JOB["services"]["valkey"]["image"] == compose["services"]["valkey"]["image"]


def test_ci_runs_the_same_checks_as_developers_and_uses_the_lock_file() -> None:
    text = steps_text()
    for needed in (
        "tasks.py check",
        "tasks.py licences",
        "tasks.py secrets",
        "constraints/lock-py312-linux.txt",
    ):
        assert needed in text


def test_ci_uses_no_repository_secrets() -> None:
    assert "secrets." not in (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def test_database_url_in_ci_points_at_ipv4_loopback() -> None:
    assert "@127.0.0.1:" in JOB["env"]["DATABASE_URL"]
