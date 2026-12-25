from collections.abc import Callable
from pathlib import Path

import devstack

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")


def counter() -> Callable[[], str]:
    state = {"n": 0}

    def make() -> str:
        state["n"] += 1
        return f"pw{state['n']}-" + "x" * 24

    return make


def test_parse_env_ignores_comments_blank_lines_and_strips_quotes() -> None:
    text = "# comment\n\nA=1\nB = 2\nC='quoted'\nD=\n"
    assert devstack.parse_env(text) == {"A": "1", "C": "quoted", "D": ""}


def test_generate_env_fills_passwords_and_consistent_urls() -> None:
    values = devstack.parse_env(devstack.generate_env(EXAMPLE, token=counter()))
    assert values["POSTGRES_PASSWORD"] != values["VALKEY_PASSWORD"]
    assert len(values["POSTGRES_PASSWORD"]) >= 24
    assert values["POSTGRES_PASSWORD"] in values["DATABASE_URL"]
    assert values["DATABASE_URL"].endswith(
        f"@127.0.0.1:{values['POSTGRES_PORT']}/{values['POSTGRES_DB']}"
    )
    assert values["VALKEY_PASSWORD"] in values["REDIS_URL"]
    assert values["REDIS_URL"].startswith("redis://:")


def test_generate_env_keeps_every_other_line_of_the_example() -> None:
    generated = devstack.parse_env(devstack.generate_env(EXAMPLE, token=counter()))
    example_keys = set(devstack.parse_env(EXAMPLE))
    assert example_keys <= set(generated)
    assert generated["AUTH_PROVIDER"] == "dev_local"
    assert generated["S3_BUCKET"] == ""


def test_real_random_tokens_differ_between_runs() -> None:
    a = devstack.parse_env(devstack.generate_env(EXAMPLE))["POSTGRES_PASSWORD"]
    b = devstack.parse_env(devstack.generate_env(EXAMPLE))["POSTGRES_PASSWORD"]
    assert a != b


def test_env_example_contains_no_secret_values() -> None:
    values = devstack.parse_env(EXAMPLE)
    for key in ("POSTGRES_PASSWORD", "VALKEY_PASSWORD", "DATABASE_URL", "REDIS_URL", "LLM_API_KEY"):
        assert values[key] == ""


def fake_runner(responses: dict[str, tuple[int, str]]) -> devstack.Runner:
    def run(cmd: list[str]) -> tuple[int, str]:
        joined = " ".join(cmd)
        for needle, response in responses.items():
            if needle in joined:
                return response
        return 1, "unexpected command: " + joined

    return run


HEALTHY = {
    "docker info": (0, "29.0.0\n"),
    "pg_isready": (0, "/var/run/postgresql:5432 - accepting connections\n"),
    "SHOW server_version": (0, "18.7\n"),
    "pg_extension": (0, "0.8.7\n"),
    "valkey-cli": (0, "PONG\n"),
}


def test_stack_check_all_pass_when_everything_is_healthy() -> None:
    results = devstack.stack_check(fake_runner(HEALTHY), {"VALKEY_PASSWORD": "pw"})
    assert len(results) == 5
    assert all(r.ok for r in results)


def test_stack_check_stops_early_when_docker_is_not_running() -> None:
    results = devstack.stack_check(fake_runner({"docker info": (1, "cannot connect")}), {})
    assert [r.ok for r in results] == [False]


def test_stack_check_detects_missing_pgvector_and_wrong_postgres_version() -> None:
    broken = {**HEALTHY, "pg_extension": (0, ""), "SHOW server_version": (0, "16.4\n")}
    by_name = {r.name: r for r in devstack.stack_check(fake_runner(broken), {})}
    assert not by_name["pgvector extension installed"].ok
    assert not by_name["postgres major version is 18"].ok
    assert by_name["valkey answers PING"].ok


def test_stack_check_detects_valkey_wrong_answer() -> None:
    bad = {**HEALTHY, "valkey-cli": (0, "NOAUTH Authentication required.\n")}
    by_name = {r.name: r for r in devstack.stack_check(fake_runner(bad), {})}
    assert not by_name["valkey answers PING"].ok


def test_default_host_ports_avoid_the_common_ones() -> None:
    values = devstack.parse_env(devstack.generate_env(EXAMPLE, token=counter()))
    assert values["POSTGRES_PORT"] == devstack.DEFAULT_POSTGRES_PORT == "55432"
    assert values["VALKEY_PORT"] == devstack.DEFAULT_VALKEY_PORT == "56379"
    assert f":{values['POSTGRES_PORT']}/" in values["DATABASE_URL"]
    assert f":{values['VALKEY_PORT']}/" in values["REDIS_URL"]


def test_stack_check_includes_a_host_login_check_when_given() -> None:
    results = devstack.stack_check(
        fake_runner(HEALTHY),
        {"DATABASE_URL": "postgresql://u:p@localhost:55432/rag"},
        host_login=lambda url: (True, "login OK"),
    )
    by_name = {r.name: r for r in results}
    assert by_name["postgres login from this computer (port published)"].ok
    assert len(results) == 6


def test_stack_check_reports_a_failing_host_login() -> None:
    results = devstack.stack_check(
        fake_runner(HEALTHY),
        {"DATABASE_URL": "postgresql://u:p@localhost:5432/rag"},
        host_login=lambda url: (False, "password authentication failed"),
    )
    failed = [r for r in results if not r.ok]
    assert [r.name for r in failed] == ["postgres login from this computer (port published)"]


ENV = {"DATABASE_URL": "postgresql://rag_admin:s3cret-_pw@localhost:5432/rag"}


def diag(
    inside: tuple[int, str],
    host: tuple[bool, str],
    docker: tuple[int, str] = (0, "29.0.0"),
    listening: list[str] | None = None,
) -> devstack.Diagnosis:
    runner = fake_runner({"docker info": docker, "PGPASSWORD": inside})
    return devstack.diagnose_database(runner, ENV, lambda url: host, lambda port: listening or [])


def test_diagnosis_ok_when_both_logins_work() -> None:
    assert diag((0, "1\n"), (True, "login OK")).ok


def test_diagnosis_blames_another_program_when_only_the_host_login_fails() -> None:
    result = diag(
        (0, "1\n"),
        (False, "password authentication failed"),
        listening=["TCP 0.0.0.0:5432 0.0.0.0:0 LISTENING 4321"],
    )
    text = " ".join(result.findings + result.advice)
    assert not result.ok
    assert "another program" in text
    assert "4321" in text
    assert "env-init" in text


def test_diagnosis_blames_the_old_volume_when_the_container_rejects_the_password() -> None:
    result = diag((2, "FATAL: password authentication failed"), (False, "rejected"))
    text = " ".join(result.findings + result.advice)
    assert not result.ok
    assert "volume" in text
    assert "reset" in text


def test_diagnosis_asks_to_start_docker_when_it_is_not_running() -> None:
    result = diag((0, "1"), (False, "x"), docker=(1, "cannot connect to the docker API"))
    assert not result.ok
    assert "Docker Desktop" in " ".join(result.advice)


def test_diagnosis_asks_for_env_init_when_database_url_is_missing() -> None:
    runner = fake_runner({})
    result = devstack.diagnose_database(runner, {}, lambda url: (False, ""), lambda port: [])
    assert not result.ok
    assert "env-init" in " ".join(result.advice)


def test_password_and_port_are_read_from_the_url() -> None:
    url = "postgresql://u:p%40ss@localhost:55432/rag"
    assert devstack.database_password(url) == "p@ss"
    assert devstack.database_port(url) == 55432


def test_generated_urls_use_ipv4_loopback_not_localhost() -> None:
    values = devstack.parse_env(devstack.generate_env(EXAMPLE, token=counter()))
    assert "localhost" not in values["DATABASE_URL"]
    assert "localhost" not in values["REDIS_URL"]


def test_fix_env_hosts_rewrites_only_the_url_lines_and_is_idempotent() -> None:
    old = (
        "DATABASE_URL=postgresql://u:p@localhost:5432/rag\n"
        "REDIS_URL=redis://:p@localhost:6379/0\n"
        "S3_ENDPOINT_URL=http://localhost:9000\n"
    )
    fixed = devstack.fix_env_hosts(old)
    values = devstack.parse_env(fixed)
    assert values["DATABASE_URL"] == "postgresql://u:p@127.0.0.1:5432/rag"
    assert values["REDIS_URL"] == "redis://:p@127.0.0.1:6379/0"
    assert values["S3_ENDPOINT_URL"] == "http://localhost:9000"
    assert devstack.fix_env_hosts(fixed) == fixed


def test_missing_modules_lists_only_what_cannot_be_imported() -> None:
    present = {"sqlalchemy", "alembic"}
    result = devstack.missing_modules(lambda name: name in present)
    assert "fastapi" in result
    assert "sqlalchemy" not in result
    assert devstack.missing_modules(lambda name: True) == []


def test_install_commands_upgrade_pip_first_and_skip_the_cache_on_retries() -> None:
    first = devstack.install_commands("python", 1)
    assert first[0][-3:] == ["install", "--upgrade", "pip"]
    assert first[1][-2:] == ["-e", ".[dev]"]
    retry = devstack.install_commands("python", 2)
    assert all("--no-cache-dir" in cmd for cmd in retry)
    assert all("--no-cache-dir" not in cmd for cmd in first)


def test_backup_command_dumps_the_configured_database_in_custom_format() -> None:
    cmd = devstack.backup_command({"POSTGRES_USER": "u", "POSTGRES_DB": "d"})
    assert cmd[:2] == ["docker", "compose"]
    assert cmd[-6:] == ["pg_dump", "-U", "u", "-d", "d", "-Fc"]
    assert "-T" in cmd  # no pseudo-terminal: binary output must stay clean


def test_restore_command_replaces_content_without_owner_changes() -> None:
    cmd = devstack.restore_command({"POSTGRES_USER": "u", "POSTGRES_DB": "d"})
    assert "pg_restore" in cmd
    assert {"--clean", "--if-exists", "--no-owner"} <= set(cmd)


def test_dump_validation_checks_magic_and_size() -> None:
    assert devstack.is_valid_dump(b"PGDMP\x01\x0f", 5000)
    assert not devstack.is_valid_dump(b"PGDMP\x01", 50)  # too small
    assert not devstack.is_valid_dump(b"<html>", 5000)  # not a dump
