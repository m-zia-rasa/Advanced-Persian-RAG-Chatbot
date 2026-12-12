from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = yaml.safe_load((ROOT / "infra" / "docker-compose.yml").read_text(encoding="utf-8"))
SERVICES: dict[str, Any] = COMPOSE["services"]


def test_expected_services_exist() -> None:
    assert set(SERVICES) == {"postgres", "valkey"}


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_images_are_pinned_to_an_exact_tag(name: str) -> None:
    image: str = SERVICES[name]["image"]
    assert ":" in image
    tag = image.rsplit(":", 1)[1]
    assert tag != "latest"
    assert any(ch.isdigit() for ch in tag)


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_every_service_has_a_healthcheck(name: str) -> None:
    hc = SERVICES[name]["healthcheck"]
    assert hc["test"] and hc["retries"] >= 5


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_published_ports_are_bound_to_localhost_only(name: str) -> None:
    for port in SERVICES[name].get("ports", []):
        assert str(port).startswith("127.0.0.1:")


def test_secrets_come_from_environment_not_from_the_file() -> None:
    text = (ROOT / "infra" / "docker-compose.yml").read_text(encoding="utf-8")
    assert "${POSTGRES_PASSWORD:?" in text
    assert "${VALKEY_PASSWORD:?" in text
    pg_env = SERVICES["postgres"]["environment"]
    assert pg_env["POSTGRES_PASSWORD"].startswith("${")


def test_postgres_uses_pgvector_image_and_pg18_data_layout() -> None:
    pg = SERVICES["postgres"]
    assert pg["image"].startswith("pgvector/pgvector:")
    assert pg["image"].endswith("-pg18")
    assert "pgdata:/var/lib/postgresql" in pg["volumes"]


def test_init_script_creates_the_vector_extension() -> None:
    sql = (ROOT / "infra" / "postgres" / "init" / "01-extensions.sql").read_text(encoding="utf-8")
    assert "CREATE EXTENSION IF NOT EXISTS vector" in sql


def test_data_volumes_are_declared() -> None:
    assert {"pgdata", "valkeydata"} <= set(COMPOSE["volumes"])
