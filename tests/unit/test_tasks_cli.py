"""Wiring tests for ``scripts/tasks.py``: every task is registered, documented and really runs."""

from pathlib import Path

import pytest

import tasks  # scripts/ is on the test path (pyproject)

EXPECTED = {
    "setup", "lint", "format", "typecheck", "test", "check", "licences", "secrets", "api",
    "worker", "up", "ps", "logs", "down", "env-init", "env-fix", "stack-check", "db-check",
    "migrate", "db-backup", "db-restore", "reset",
}  # fmt: skip


def test_the_registry_contains_exactly_the_documented_tasks() -> None:
    assert set(tasks.COMMANDS) == EXPECTED
    assert list(tasks.COMMANDS) == tasks.TASK_NAMES


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_every_task_is_mentioned_in_the_usage_text(name: str) -> None:
    assert tasks.__doc__ is not None
    assert name in tasks.__doc__


def test_unknown_task_lists_the_available_ones(capsys: pytest.CaptureFixture[str]) -> None:
    assert tasks.main(["tasks.py", "bogus"]) == 2
    out = capsys.readouterr().out
    for name in ("setup", "db-backup", "db-restore", "migrate"):
        assert name in out


def test_tasks_that_need_packages_are_all_registered() -> None:
    assert set(tasks.COMMANDS) >= tasks.NEEDS_PACKAGES
    assert "setup" not in tasks.NEEDS_PACKAGES  # setup must work on an empty environment


# ---------- preflight ----------
def test_tasks_that_need_packages_stop_with_a_clear_message(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    for name in ("check", "migrate", "api", "db-check"):
        assert tasks.main(["tasks.py", name]) == 1
    out = capsys.readouterr().out
    assert "Missing Python packages" in out
    assert "tasks.py setup" in out
    assert "delete .venv" in out  # the project itself is missing (e.g. folder was moved)


def test_setup_runs_even_when_nothing_is_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    monkeypatch.setattr(tasks, "_run", lambda cmd: calls.append(cmd) or 0)
    assert tasks.main(["tasks.py", "setup"]) == 0
    assert any("--upgrade" in c for c in calls)
    assert any(".[dev]" in c for c in calls)


def test_setup_retries_without_the_pip_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str]) -> int:
        calls.append(cmd)
        return 1 if len(calls) <= 2 else 0  # first attempt fails at the pip upgrade, then recovers

    monkeypatch.setattr(tasks, "_run", fake_run)
    monkeypatch.setattr(tasks.time, "sleep", lambda s: None)
    assert tasks.setup() == 0
    assert "--no-cache-dir" not in calls[0]
    assert "--no-cache-dir" in calls[-1]


def test_setup_gives_up_after_three_attempts(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tasks, "_run", lambda cmd: 1)
    monkeypatch.setattr(tasks.time, "sleep", lambda s: None)
    assert tasks.setup() == 1
    assert "VPN" in capsys.readouterr().out


# ---------- docker stack tasks build the right commands ----------
@pytest.mark.parametrize(
    ("name", "tail"),
    [
        ("up", ["up", "-d", "--wait"]),
        ("down", ["down"]),
        ("ps", ["ps"]),
        ("logs", ["logs", "--tail", "100"]),
    ],
)
def test_stack_tasks_call_docker_compose_with_the_env_file(
    monkeypatch: pytest.MonkeyPatch, name: str, tail: list[str]
) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(tasks, "_run", lambda cmd: calls.append(cmd) or 0)
    assert tasks.main(["tasks.py", name]) == 0
    assert calls[0][:3] == ["docker", "compose", "--env-file"]
    assert calls[0][-len(tail) :] == tail


def test_a_failing_stack_task_shows_the_docker_hint(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tasks, "_run", lambda cmd: 1)
    assert tasks.main(["tasks.py", "up"]) == 1
    assert "open Docker Desktop" in capsys.readouterr().out


# ---------- env tasks in a scratch project folder ----------
@pytest.fixture
def scratch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / ".env.example").write_text(
        (tasks.ROOT / ".env.example").read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setattr(tasks, "ROOT", tmp_path)
    return tmp_path


def test_env_init_creates_the_file_once_and_never_overwrites(scratch: Path) -> None:
    assert tasks.main(["tasks.py", "env-init"]) == 0
    first = (scratch / ".env").read_text(encoding="utf-8")
    assert "POSTGRES_PASSWORD=" in first
    assert tasks.main(["tasks.py", "env-init"]) == 1
    assert (scratch / ".env").read_text(encoding="utf-8") == first


def test_env_fix_rewrites_localhost_urls_only_when_needed(scratch: Path) -> None:
    (scratch / ".env").write_text(
        "DATABASE_URL=postgresql://u:p@localhost:5432/rag\n", encoding="utf-8"
    )
    assert tasks.main(["tasks.py", "env-fix"]) == 0
    assert "@127.0.0.1:" in (scratch / ".env").read_text(encoding="utf-8")
    assert tasks.main(["tasks.py", "env-fix"]) == 0  # second run: nothing to change


def test_tasks_that_need_a_dotenv_say_so_when_it_is_missing(
    scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in ("env-fix", "db-backup", "db-restore", "db-check", "stack-check"):
        assert tasks.main(["tasks.py", name, "x.dump"]) == 1
    assert "env-init" in capsys.readouterr().out


# ---------- backup and restore wiring ----------
def make_dump(size: int = 400) -> bytes:
    return b"PGDMP" + b"\x00" * size


def test_db_backup_writes_a_validated_dump_file(
    scratch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (scratch / ".env").write_text("POSTGRES_USER=u\nPOSTGRES_DB=d\n", encoding="utf-8")

    def fake_run(cmd: list[str], **kwargs: object) -> object:
        kwargs["stdout"].write(make_dump())  # type: ignore[attr-defined]
        return type("R", (), {"returncode": 0})()

    monkeypatch.setattr(tasks.subprocess, "run", fake_run)
    assert tasks.main(["tasks.py", "db-backup"]) == 0
    dumps = list((scratch / "backups").glob("rag-*.dump"))
    assert len(dumps) == 1
    assert dumps[0].read_bytes().startswith(b"PGDMP")


def test_a_failed_backup_leaves_no_file_behind(
    scratch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (scratch / ".env").write_text("POSTGRES_USER=u\n", encoding="utf-8")

    def fake_run(cmd: list[str], **kwargs: object) -> object:
        kwargs["stdout"].write(b"error text")  # type: ignore[attr-defined]
        return type("R", (), {"returncode": 1})()

    monkeypatch.setattr(tasks.subprocess, "run", fake_run)
    assert tasks.main(["tasks.py", "db-backup"]) == 1
    assert list((scratch / "backups").glob("*")) == []


def test_db_restore_needs_a_valid_file_and_a_typed_confirmation(
    scratch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (scratch / ".env").write_text("POSTGRES_USER=u\n", encoding="utf-8")
    assert tasks.main(["tasks.py", "db-restore"]) == 2  # no file given
    (scratch / "bad.dump").write_bytes(b"not a dump" * 100)
    assert tasks.main(["tasks.py", "db-restore", "bad.dump"]) == 1
    (scratch / "good.dump").write_bytes(make_dump())
    monkeypatch.setattr("builtins.input", lambda prompt: "no")
    assert tasks.main(["tasks.py", "db-restore", "good.dump"]) == 1  # cancelled
    ran: list[list[str]] = []
    monkeypatch.setattr("builtins.input", lambda prompt: "RESTORE")
    monkeypatch.setattr(
        tasks.subprocess,
        "run",
        lambda cmd, **kw: ran.append(cmd) or type("R", (), {"returncode": 0})(),
    )
    assert tasks.main(["tasks.py", "db-restore", "good.dump"]) == 0
    assert "pg_restore" in ran[0]


def test_reset_requires_the_word_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(tasks, "_run", lambda cmd: calls.append(cmd) or 0)
    monkeypatch.setattr("builtins.input", lambda prompt: "yes")
    assert tasks.main(["tasks.py", "reset"]) == 1
    assert calls == []
    monkeypatch.setattr("builtins.input", lambda prompt: "RESET")
    assert tasks.main(["tasks.py", "reset"]) == 0
    assert calls[0][-2:] == ["down", "-v"]
