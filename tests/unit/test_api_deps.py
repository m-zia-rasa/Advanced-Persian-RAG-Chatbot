import pytest
from pydantic import SecretStr

from rag.api.deps import _bearer_token, build_verifier
from rag.core.config import Settings
from rag.tenancy.errors import AuthenticationError
from rag.tenancy.tokens import DevLocalJwtVerifier, OidcJwtVerifier


@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer", "Bearer   ", "bearer"])
def test_missing_or_malformed_authorization_header_is_unauthenticated(header: str | None) -> None:
    with pytest.raises(AuthenticationError):
        _bearer_token(header)


def test_bearer_token_is_extracted_case_insensitively() -> None:
    assert _bearer_token("Bearer abc.def") == "abc.def"
    assert _bearer_token("bearer  abc.def ") == "abc.def"


def settings(**kwargs: object) -> Settings:
    return Settings(_env_file=None, **kwargs)  # type: ignore[arg-type]


def test_dev_verifier_is_built_from_the_dev_secret() -> None:
    verifier = build_verifier(settings(auth_dev_secret=SecretStr("s" * 40)))
    assert isinstance(verifier, DevLocalJwtVerifier)


def test_dev_provider_without_a_secret_fails_clearly() -> None:
    with pytest.raises(RuntimeError, match="AUTH_DEV_SECRET"):
        build_verifier(settings())


def test_oidc_verifier_is_built_from_settings() -> None:
    verifier = build_verifier(
        settings(
            auth_provider="oidc",
            auth_jwks_url="https://idp.example/jwks",
            auth_jwt_issuer="https://idp.example",
            auth_jwt_audience="rag-api",
        )
    )
    assert isinstance(verifier, OidcJwtVerifier)


def test_incomplete_oidc_settings_fail_clearly() -> None:
    with pytest.raises(RuntimeError, match="OIDC"):
        build_verifier(settings(auth_provider="oidc"))
