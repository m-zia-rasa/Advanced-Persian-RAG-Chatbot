"""Who is calling (``Principal``) and in which tenant, with which role (``TenantContext``)."""

import uuid
from dataclasses import dataclass

from rag.core.enums import Role


@dataclass(frozen=True)
class Principal:
    user_id: uuid.UUID
    email: str
    is_platform_admin: bool = False


@dataclass(frozen=True)
class TenantContext:
    """Result of server-side tenant resolution. Never built from client-supplied values alone."""

    tenant_id: uuid.UUID
    tenant_slug: str
    user_id: uuid.UUID
    role: Role
