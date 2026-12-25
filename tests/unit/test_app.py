import pytest
from fastapi.testclient import TestClient

from rag import __version__
from rag.api.app import REQUEST_ID_HEADER, create_app
from rag.api.health import get_checks
from rag.core.config import Settings

PROD = {
    "app_env": "prod",
    "database_url": "postgresql://u:p@db/rag",
    "runtime_database_url": "postgresql://runtime:p@db/rag",
    "redis_url": "redis://cache:6379/0",
    "s3_bucket": "b",
    "embedding_model_id": "m",
    "embedding_model_revision": "r1",
    "auth_provider": "oidc",
    "auth_jwks_url": "https://idp.example/jwks",
    "auth_jwt_issuer": "https://idp.example",
    "auth_jwt_audience": "rag-api",
}


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Settings(_env_file=None)))


def test_health_is_open_and_reports_the_version(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_ready_is_200_when_every_check_passes(client: TestClient) -> None:
    client.app.dependency_overrides[get_checks] = lambda: {
        "database": lambda: True,
        "queue": lambda: True,
    }  # type: ignore[attr-defined]
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": True, "queue": True}}


def test_ready_is_503_when_a_dependency_is_down_without_leaking_details(client: TestClient) -> None:
    client.app.dependency_overrides[get_checks] = lambda: {
        "database": lambda: False,
        "queue": lambda: True,
    }  # type: ignore[attr-defined]
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "checks": {"database": False, "queue": True},
    }


def test_a_request_id_is_generated_and_returned(client: TestClient) -> None:
    first = client.get("/health").headers[REQUEST_ID_HEADER]
    second = client.get("/health").headers[REQUEST_ID_HEADER]
    assert len(first) == 32
    assert first != second


def test_a_safe_client_request_id_is_kept(client: TestClient) -> None:
    response = client.get("/health", headers={REQUEST_ID_HEADER: "trace-abcdef12"})
    assert response.headers[REQUEST_ID_HEADER] == "trace-abcdef12"


@pytest.mark.parametrize(
    "bad", ["short", "has space in it 123", "x" * 80, "inject\tnewline-1234567"]
)
def test_unsafe_client_request_ids_are_replaced(client: TestClient, bad: str) -> None:
    value = client.get("/health", headers={REQUEST_ID_HEADER: bad}).headers[REQUEST_ID_HEADER]
    assert value != bad
    assert len(value) == 32


def test_security_header_is_set(client: TestClient) -> None:
    assert client.get("/health").headers["X-Content-Type-Options"] == "nosniff"


def test_interactive_docs_exist_only_in_development() -> None:
    dev = TestClient(create_app(Settings(_env_file=None)))
    assert dev.get("/docs").status_code == 200
    prod = TestClient(create_app(Settings(_env_file=None, **PROD)))  # type: ignore[arg-type]
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert prod.get(path).status_code == 404
