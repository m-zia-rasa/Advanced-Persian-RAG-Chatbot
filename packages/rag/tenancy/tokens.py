"""Token verification behind one interface (ADR-006).

* ``DevLocalJwtVerifier`` - HS256 with a local secret; development and tests only.
* ``OidcJwtVerifier`` - asymmetric signatures verified with keys published by an identity provider.

Both require ``exp``, ``sub``, ``iss`` and ``aud`` and use an explicit algorithm allow-list, so
``alg: none`` and "sign with the public key as an HMAC secret" attacks are rejected.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx2
import jwt

from rag.tenancy.errors import AuthenticationError

DEV_ISSUER = "rag-dev-local"
DEV_AUDIENCE = "rag-api"
_REQUIRED = ["exp", "iat", "sub", "iss", "aud"]


@dataclass(frozen=True)
class Claims:
    subject: str
    issuer: str
    expires_at: int
    email: str | None = None


class TokenVerifier(Protocol):
    def verify(self, token: str) -> Claims: ...


def _claims(payload: dict[str, Any]) -> Claims:
    return Claims(
        subject=str(payload["sub"]),
        issuer=str(payload["iss"]),
        expires_at=int(payload["exp"]),
        email=payload.get("email"),
    )


class DevLocalJwtVerifier:
    def __init__(self, secret: str) -> None:
        if len(secret) < 32:
            raise ValueError("the dev secret must be at least 32 characters")
        self._secret = secret

    def verify(self, token: str) -> Claims:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=["HS256"],
                audience=DEV_AUDIENCE,
                issuer=DEV_ISSUER,
                options={"require": _REQUIRED},
            )
        except jwt.PyJWTError as exc:
            raise AuthenticationError("invalid token") from exc
        return _claims(payload)


def issue_dev_token(
    secret: str,
    subject: str,
    *,
    ttl_seconds: int = 3600,
    now: int | None = None,
    email: str | None = None,
) -> str:
    """Create a token for the dev_local adapter (development and tests only)."""
    issued = int(time.time()) if now is None else now
    payload: dict[str, Any] = {
        "sub": subject,
        "iss": DEV_ISSUER,
        "aud": DEV_AUDIENCE,
        "iat": issued,
        "exp": issued + ttl_seconds,
    }
    if email:
        payload["email"] = email
    return jwt.encode(payload, secret, algorithm="HS256")


def _keys_by_id(jwk_set: jwt.PyJWKSet) -> dict[str, Any]:
    return {k.key_id: k.key for k in jwk_set.keys if k.key_id is not None}


class JwksSource(Protocol):
    def key_for(self, kid: str | None) -> Any: ...


class StaticJwks:
    """Keys from an in-memory JWKS document (tests, or keys loaded at start-up)."""

    def __init__(self, jwks: dict[str, Any]) -> None:
        self._keys = _keys_by_id(jwt.PyJWKSet.from_dict(jwks))

    def key_for(self, kid: str | None) -> Any:
        if kid is None or kid not in self._keys:
            raise AuthenticationError("unknown signing key")
        return self._keys[kid]


class HttpJwks:
    """Fetches and caches the identity provider's JWKS. Not yet proven against a real provider."""

    def __init__(
        self,
        url: str,
        *,
        client: httpx2.Client | None = None,
        ttl_seconds: int = 3600,
        min_refresh_seconds: int = 30,
        clock: Any = time.monotonic,
    ) -> None:
        self._url = url
        self._client = client or httpx2.Client(timeout=5.0)
        self._ttl = ttl_seconds
        self._min_refresh = min_refresh_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._keys: dict[str, Any] = {}
        self._fetched_at: float | None = None

    def _refresh(self) -> None:
        response = self._client.get(self._url)
        response.raise_for_status()
        self._keys = _keys_by_id(jwt.PyJWKSet.from_dict(response.json()))
        self._fetched_at = self._clock()

    def key_for(self, kid: str | None) -> Any:
        if kid is None:
            raise AuthenticationError("token has no key id")
        with self._lock:
            now = self._clock()
            stale = self._fetched_at is None or now - self._fetched_at > self._ttl
            unknown = kid not in self._keys
            may_refetch = self._fetched_at is None or now - self._fetched_at >= self._min_refresh
            if stale or (unknown and may_refetch):
                try:
                    self._refresh()
                except (httpx2.HTTPError, ValueError, jwt.PyJWTError) as exc:
                    if not self._keys:
                        raise AuthenticationError("signing keys unavailable") from exc
            if kid not in self._keys:
                raise AuthenticationError("unknown signing key")
            return self._keys[kid]


class OidcJwtVerifier:
    ALGORITHMS = ("RS256", "ES256")

    def __init__(
        self, *, issuer: str, audience: str, jwks: JwksSource, leeway_seconds: int = 30
    ) -> None:
        self._issuer = issuer
        self._audience = audience
        self._jwks = jwks
        self._leeway = leeway_seconds

    def verify(self, token: str) -> Claims:
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") not in self.ALGORITHMS:
                raise AuthenticationError("invalid token")
            key = self._jwks.key_for(header.get("kid"))
            payload = jwt.decode(
                token,
                key,
                algorithms=list(self.ALGORITHMS),
                audience=self._audience,
                issuer=self._issuer,
                leeway=self._leeway,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        except AuthenticationError:
            raise
        except jwt.PyJWTError as exc:
            raise AuthenticationError("invalid token") from exc
        return _claims(payload)
