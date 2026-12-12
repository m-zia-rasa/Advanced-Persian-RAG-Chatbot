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
        f"@localhost:{values['POSTGRES_PORT']}/{values['POSTGRES_DB']}"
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
