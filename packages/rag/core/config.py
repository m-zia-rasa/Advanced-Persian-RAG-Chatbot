"""Typed, validated application settings.

Values come from environment variables or a local ``.env`` file (never committed).
Secrets use ``SecretStr`` so they do not appear in ``repr()``, logs or tracebacks.
In ``staging``/``prod`` the settings must be complete and safe, otherwise start-up fails fast.
"""

from functools import lru_cache
from typing import Any, Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["dev", "test", "staging", "prod"]
AuthProviderName = Literal["dev_local", "oidc"]

_PROTECTED_ENVS: frozenset[str] = frozenset({"staging", "prod"})


class Settings(BaseSettings):
    """Environment-driven configuration (names match ``.env.example``)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: AppEnv = "dev"

    # Data stores
    database_url: SecretStr | None = None
    # Restricted login of the running app (rag.db.provision); required in staging/prod.
    runtime_database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    # Object storage: "filesystem" (V1 default); S3-compatible when first needed (D-038)
    object_store_backend: Literal["filesystem"] = "filesystem"
    object_store_path: str = "data/objects"

    # Upload limits (step 3.2)
    max_upload_bytes: int = Field(default=20 * 1024 * 1024, gt=0)
    max_tenant_storage_bytes: int = Field(default=1024**3, gt=0)
    s3_endpoint_url: str | None = None
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    s3_bucket: str | None = None

    # Authentication (adapter chosen in ADR-006)
    auth_provider: AuthProviderName = "dev_local"
    auth_dev_secret: SecretStr | None = None  # HS256 key for the dev_local adapter only
    auth_jwks_url: str | None = None  # OIDC adapter: where the signing keys are published
    auth_jwt_issuer: str | None = None
    auth_jwt_audience: str | None = None

    # Models (provider-neutral; ADR-008). Revisions are pinned, never "latest" (N11).
    llm_provider: str | None = None
    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model: str | None = None
    embedding_model_id: str | None = None
    embedding_model_revision: str | None = None
    reranker_model_id: str | None = None

    @model_validator(mode="after")
    def _require_complete_in_protected_envs(self) -> "Settings":
        if self.app_env not in _PROTECTED_ENVS:
            return self
        problems: list[str] = []
        required = {
            "database_url": self.database_url,
            "runtime_database_url": self.runtime_database_url,
            "redis_url": self.redis_url,
            "s3_bucket": self.s3_bucket,
            "embedding_model_id": self.embedding_model_id,
            "embedding_model_revision": self.embedding_model_revision,
        }
        problems += [
            f"{name} is required in {self.app_env}" for name, value in required.items() if not value
        ]
        if (
            self.database_url
            and self.runtime_database_url
            and self.database_url.get_secret_value() == self.runtime_database_url.get_secret_value()
        ):
            problems.append("runtime_database_url must differ from the owner database_url")
        if self.auth_provider == "dev_local":
            problems.append(f"auth_provider 'dev_local' is not allowed in {self.app_env}")
        elif not (self.auth_jwt_issuer and self.auth_jwt_audience and self.auth_jwks_url):
            problems.append(
                "auth_jwt_issuer, auth_jwt_audience and auth_jwks_url are required for oidc"
            )
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def safe_dump(self) -> dict[str, Any]:
        """Settings as a plain dict with every secret replaced by a marker (safe to log)."""
        out: dict[str, Any] = {}
        for name, value in self.model_dump().items():
            out[name] = "***" if isinstance(value, SecretStr) else value
        for name in type(self).model_fields:
            if isinstance(getattr(self, name), SecretStr):
                out[name] = "***"
        return out


@lru_cache
def get_settings() -> Settings:
    """Process-wide settings instance (cached)."""
    return Settings()
