import pytest
from pydantic import SecretStr, ValidationError

from rag.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    get_settings.cache_clear()


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, **kwargs)  # type: ignore[arg-type]


PROD_OK: dict[str, object] = {
    "app_env": "prod",
    "database_url": "postgresql://u:p@db/rag",
    "runtime_database_url": "postgresql://runtime:p@db/rag",
    "redis_url": "redis://cache:6379/0",
    "s3_bucket": "rag-docs",
    "embedding_model_id": "example/model",
    "embedding_model_revision": "abc123",
    "auth_provider": "oidc",
    "auth_jwks_url": "https://issuer.example/jwks",
    "auth_jwt_issuer": "https://issuer.example",
    "auth_jwt_audience": "rag-api",
}


def test_dev_defaults_need_no_environment() -> None:
    s = make()
    assert s.app_env == "dev"
    assert s.auth_provider == "dev_local"
    assert s.database_url is None


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("S3_BUCKET", "bucket-from-env")
    s = make()
    assert s.app_env == "test"
    assert s.s3_bucket == "bucket-from-env"


def test_empty_values_are_treated_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    assert make().database_url is None


def test_invalid_app_env_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make(app_env="production")


def test_prod_requires_complete_configuration() -> None:
    with pytest.raises(ValidationError) as exc:
        make(app_env="prod")
    text = str(exc.value)
    for needed in ("database_url", "redis_url", "s3_bucket", "embedding_model_revision"):
        assert needed in text
    assert "dev_local" in text


def test_prod_rejects_unpinned_model_revision() -> None:
    values = {**PROD_OK, "embedding_model_revision": None}
    with pytest.raises(ValidationError) as exc:
        make(**values)
    assert "embedding_model_revision" in str(exc.value)


def test_prod_oidc_needs_issuer_and_audience() -> None:
    values = {**PROD_OK, "auth_jwt_issuer": None}
    with pytest.raises(ValidationError) as exc:
        make(**values)
    assert "auth_jwt_issuer" in str(exc.value)


def test_complete_prod_configuration_is_accepted() -> None:
    s = make(**PROD_OK)
    assert s.app_env == "prod"
    assert isinstance(s.database_url, SecretStr)


def test_secrets_are_masked_in_repr_and_safe_dump() -> None:
    s = make(**PROD_OK, llm_api_key="sk-very-secret")
    assert "sk-very-secret" not in repr(s)
    assert "postgresql://u:p@db/rag" not in repr(s)
    dumped = s.safe_dump()
    assert dumped["llm_api_key"] == "***"
    assert dumped["database_url"] == "***"
    assert dumped["s3_bucket"] == "rag-docs"
    assert "sk-very-secret" not in str(dumped)


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    assert get_settings() is get_settings()


def test_prod_requires_a_runtime_database_url_different_from_the_owner_url() -> None:
    values = {**PROD_OK, "runtime_database_url": None}
    with pytest.raises(ValidationError) as exc:
        make(**values)
    assert "runtime_database_url" in str(exc.value)
    values = {**PROD_OK, "runtime_database_url": PROD_OK["database_url"]}
    with pytest.raises(ValidationError) as exc:
        make(**values)
    assert "must differ" in str(exc.value)
