import json
import time
from typing import Any

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from rag.tenancy.errors import AuthenticationError
from rag.tenancy.tokens import (
    DEV_AUDIENCE,
    DEV_ISSUER,
    DevLocalJwtVerifier,
    HttpJwks,
    OidcJwtVerifier,
    StaticJwks,
    issue_dev_token,
)

SECRET = "x" * 40
ISSUER = "https://idp.example"
AUDIENCE = "rag-api"


# ---------- dev_local ----------
def test_dev_token_round_trip() -> None:
    token = issue_dev_token(SECRET, "user-1", email="a@example.com")
    claims = DevLocalJwtVerifier(SECRET).verify(token)
    assert claims.subject == "user-1"
    assert claims.issuer == DEV_ISSUER
    assert claims.email == "a@example.com"


def test_dev_secret_must_be_long() -> None:
    with pytest.raises(ValueError, match="32"):
        DevLocalJwtVerifier("short")


@pytest.mark.parametrize(
    "mutation",
    ["expired", "wrong_secret", "wrong_audience", "wrong_issuer", "no_exp", "alg_none", "garbage"],
)
def test_dev_verifier_rejects_bad_tokens(mutation: str) -> None:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": "u",
        "iss": DEV_ISSUER,
        "aud": DEV_AUDIENCE,
        "iat": now,
        "exp": now + 600,
    }
    key = SECRET
    if mutation == "expired":
        payload["exp"] = now - 10
    elif mutation == "wrong_audience":
        payload["aud"] = "other"
    elif mutation == "wrong_issuer":
        payload["iss"] = "other"
    elif mutation == "no_exp":
        del payload["exp"]
    elif mutation == "wrong_secret":
        key = "y" * 40
    if mutation == "alg_none":
        token = jwt.encode(payload, None, algorithm="none")
    elif mutation == "garbage":
        token = "not.a.jwt"
    else:
        token = jwt.encode(payload, key, algorithm="HS256")
    with pytest.raises(AuthenticationError):
        DevLocalJwtVerifier(SECRET).verify(token)


# ---------- OIDC ----------
@pytest.fixture(scope="module")
def rsa_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwks_for(key: rsa.RSAPrivateKey, kid: str = "k1") -> dict[str, Any]:
    jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update({"kid": kid, "alg": "RS256", "use": "sig"})
    return {"keys": [jwk]}


def oidc_token(key: rsa.RSAPrivateKey, **overrides: Any) -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": "subject-1",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 600,
    }
    payload.update(overrides)
    return jwt.encode(payload, key, algorithm="RS256", headers={"kid": "k1"})


def verifier(key: rsa.RSAPrivateKey) -> OidcJwtVerifier:
    return OidcJwtVerifier(issuer=ISSUER, audience=AUDIENCE, jwks=StaticJwks(jwks_for(key)))


def test_oidc_accepts_a_valid_token(rsa_key: rsa.RSAPrivateKey) -> None:
    assert verifier(rsa_key).verify(oidc_token(rsa_key)).subject == "subject-1"


@pytest.mark.parametrize(
    "overrides",
    [{"iss": "https://evil.example"}, {"aud": "other"}, {"exp": int(time.time()) - 3600}],
)
def test_oidc_rejects_wrong_issuer_audience_or_expired(
    rsa_key: rsa.RSAPrivateKey, overrides: dict[str, Any]
) -> None:
    with pytest.raises(AuthenticationError):
        verifier(rsa_key).verify(oidc_token(rsa_key, **overrides))


def test_oidc_rejects_a_token_signed_by_another_key(rsa_key: rsa.RSAPrivateKey) -> None:
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(AuthenticationError):
        verifier(rsa_key).verify(oidc_token(other))


def test_oidc_rejects_unknown_key_id(rsa_key: rsa.RSAPrivateKey) -> None:
    token = jwt.encode(
        {"sub": "s", "iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 60},
        rsa_key,
        algorithm="RS256",
        headers={"kid": "unknown"},
    )
    with pytest.raises(AuthenticationError):
        verifier(rsa_key).verify(token)


def test_oidc_rejects_algorithm_confusion_hs256_with_the_public_key_as_secret(
    rsa_key: rsa.RSAPrivateKey,
) -> None:
    public_jwk = RSAAlgorithm.to_jwk(rsa_key.public_key())
    forged = jwt.encode(
        {"sub": "s", "iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 60},
        "k" * 40 + str(public_jwk),
        algorithm="HS256",
        headers={"kid": "k1"},
    )
    with pytest.raises(AuthenticationError):
        verifier(rsa_key).verify(forged)


def test_oidc_rejects_alg_none(rsa_key: rsa.RSAPrivateKey) -> None:
    token = jwt.encode(
        {"sub": "s", "iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 60},
        None,
        algorithm="none",
        headers={"kid": "k1"},
    )
    with pytest.raises(AuthenticationError):
        verifier(rsa_key).verify(token)


def test_oidc_requires_subject_and_expiry(rsa_key: rsa.RSAPrivateKey) -> None:
    now = int(time.time())
    for payload in (
        {"iss": ISSUER, "aud": AUDIENCE, "exp": now + 60},  # no sub
        {"sub": "s", "iss": ISSUER, "aud": AUDIENCE},  # no exp
    ):
        token = jwt.encode(payload, rsa_key, algorithm="RS256", headers={"kid": "k1"})
        with pytest.raises(AuthenticationError):
            verifier(rsa_key).verify(token)


# ---------- HttpJwks (fetch + cache logic with a fake transport, no network) ----------
def test_http_jwks_fetches_once_and_caches(rsa_key: rsa.RSAPrivateKey) -> None:
    calls = {"n": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls["n"] += 1
        return httpx2.Response(200, json=jwks_for(rsa_key))

    source = HttpJwks(
        "https://idp.example/jwks", client=httpx2.Client(transport=httpx2.MockTransport(handler))
    )
    first = source.key_for("k1")
    assert source.key_for("k1") is first
    assert calls["n"] == 1


def test_http_jwks_refreshes_for_an_unknown_kid_but_not_in_a_loop(
    rsa_key: rsa.RSAPrivateKey,
) -> None:
    calls = {"n": 0}
    clock = {"t": 1000.0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls["n"] += 1
        return httpx2.Response(200, json=jwks_for(rsa_key))

    source = HttpJwks(
        "https://idp.example/jwks",
        client=httpx2.Client(transport=httpx2.MockTransport(handler)),
        clock=lambda: clock["t"],
    )
    source.key_for("k1")
    with pytest.raises(AuthenticationError):
        source.key_for("nope")  # within 30 s of the last fetch: no refetch
    assert calls["n"] == 1
    clock["t"] += 31
    with pytest.raises(AuthenticationError):
        source.key_for("nope")  # allowed to refetch once, still unknown
    assert calls["n"] == 2


def test_http_jwks_fails_closed_when_the_provider_is_down() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500)

    source = HttpJwks(
        "https://idp.example/jwks", client=httpx2.Client(transport=httpx2.MockTransport(handler))
    )
    with pytest.raises(AuthenticationError):
        source.key_for("k1")
