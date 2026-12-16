"""Map verified token claims to a platform user and a tenant context (always server-side)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from rag.core.config import AuthProviderName
from rag.core.enums import Role, TenantStatus, UserStatus
from rag.db.models import Membership, Tenant, User
from rag.tenancy.errors import AccessDenied, AuthenticationError, TenantSelectionRequired
from rag.tenancy.principal import Principal, TenantContext
from rag.tenancy.tokens import Claims


def authenticate(session: Session, claims: Claims, provider: AuthProviderName) -> Principal:
    """Find the active user a token belongs to. Unknown and disabled users look identical."""
    if provider == "dev_local":
        try:
            user_id = uuid.UUID(claims.subject)
        except ValueError as exc:
            raise AuthenticationError("invalid token") from exc
        user = session.get(User, user_id)
    else:
        user = session.scalar(select(User).where(User.auth_subject == claims.subject))
    if user is None or user.status != UserStatus.ACTIVE.value:
        raise AuthenticationError("invalid token")
    return Principal(user_id=user.id, email=user.email, is_platform_admin=user.is_platform_admin)


def resolve_tenant_context(
    session: Session, principal: Principal, selector: str | None = None
) -> TenantContext:
    """Decide the tenant and role of a request.

    ``selector`` (e.g. an ``X-Tenant`` header) can only *choose among the tenants the user belongs
    to*; it never grants access. Unknown tenants and tenants the user is not a member of give the
    same ``AccessDenied``. Platform admins get no implicit tenant access (D-034).
    """
    rows = session.execute(
        select(Tenant.id, Tenant.slug, Membership.role)
        .join(Membership, Membership.tenant_id == Tenant.id)
        .where(
            Membership.user_id == principal.user_id,
            Tenant.status == TenantStatus.ACTIVE.value,
        )
    ).all()
    chosen = [r for r in rows if selector in (r.slug, str(r.id))] if selector else list(rows)
    if not chosen:
        raise AccessDenied("forbidden")
    if len(chosen) > 1:
        raise TenantSelectionRequired("select a tenant")
    row = chosen[0]
    return TenantContext(
        tenant_id=row.id, tenant_slug=row.slug, user_id=principal.user_id, role=Role(row.role)
    )
