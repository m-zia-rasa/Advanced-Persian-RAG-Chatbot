"""FastAPI dependencies: authenticate, resolve the tenant server-side, open a tenant session.

Rule (N3): nothing the client sends (header, query, body, path) is ever used as the tenant of a
database operation. ``X-Tenant`` is only a *selector* among the tenants the user already belongs to.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker

from rag.audit import record_event
from rag.core.config import Settings, get_settings
from rag.db.rls import auth_session, tenant_session
from rag.db.session import get_session_factory as _shared_session_factory
from rag.tenancy.errors import AccessDenied, AuthenticationError
from rag.tenancy.identity import authenticate, resolve_tenant_context
from rag.tenancy.principal import Principal, TenantContext
from rag.tenancy.rbac import Action, require
from rag.tenancy.tokens import DevLocalJwtVerifier, HttpJwks, OidcJwtVerifier, TokenVerifier


def get_session_factory() -> sessionmaker[Session]:
    return _shared_session_factory()


log = logging.getLogger(__name__)


def _audit(factory: sessionmaker[Session], **event: object) -> None:
    """Write an audit event in its own transaction; a failure never changes the response."""
    try:
        with auth_session(factory) as session:
            record_event(session, **event)  # type: ignore[arg-type]
    except Exception:
        log.exception("could not write audit event %s", event.get("action"))


@lru_cache
def get_token_verifier() -> TokenVerifier:
    return build_verifier(get_settings())


def build_verifier(settings: Settings) -> TokenVerifier:
    if settings.auth_provider == "dev_local":
        if settings.app_env in ("staging", "prod"):
            raise RuntimeError("dev_local authentication is not allowed in staging/prod")
        if settings.auth_dev_secret is None:
            raise RuntimeError("AUTH_DEV_SECRET is not configured")
        return DevLocalJwtVerifier(settings.auth_dev_secret.get_secret_value())
    if not (settings.auth_jwks_url and settings.auth_jwt_issuer and settings.auth_jwt_audience):
        raise RuntimeError("OIDC settings are incomplete")
    return OidcJwtVerifier(
        issuer=settings.auth_jwt_issuer,
        audience=settings.auth_jwt_audience,
        jwks=HttpJwks(settings.auth_jwks_url),
    )


def _bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise AuthenticationError("missing credentials")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthenticationError("invalid credentials")
    return token.strip()


def get_principal(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> Principal:
    trace_id = getattr(request.state, "request_id", None)
    try:
        claims = verifier.verify(_bearer_token(authorization))
        with auth_session(factory) as session:
            return authenticate(session, claims, get_settings().auth_provider)
    except AuthenticationError:
        _audit(factory, action="auth.failed", trace_id=trace_id, details={"path": request.url.path})
        raise


def get_tenant_context(
    principal: Annotated[Principal, Depends(get_principal)],
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    request: Request,
    x_tenant: Annotated[str | None, Header()] = None,
) -> TenantContext:
    try:
        with auth_session(factory) as session:
            return resolve_tenant_context(session, principal, x_tenant)
    except AccessDenied:
        _audit(
            factory,
            action="access.denied",
            actor_user_id=principal.user_id,
            trace_id=getattr(request.state, "request_id", None),
            details={"path": request.url.path, "tenant_selector": (x_tenant or "")[:100]},
        )
        raise


def get_tenant_db(
    context: Annotated[TenantContext, Depends(get_tenant_context)],
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    """One transaction, confined to the caller's tenant by row-level security."""
    with tenant_session(factory, context.tenant_id) as session:
        yield session


def requires(action: Action) -> Callable[[TenantContext], TenantContext]:
    def dependency(
        context: Annotated[TenantContext, Depends(get_tenant_context)],
    ) -> TenantContext:
        require(context, action)
        return context

    return dependency
