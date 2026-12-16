"""Role-based permissions for tenant actions (the matrix is data, tested row by row)."""

from enum import StrEnum

from rag.core.enums import Role
from rag.tenancy.errors import AccessDenied
from rag.tenancy.principal import TenantContext


class Action(StrEnum):
    CHAT_ASK = "chat:ask"
    DOCUMENT_READ = "document:read"
    DOCUMENT_UPLOAD = "document:upload"
    DOCUMENT_EDIT = "document:edit"
    DOCUMENT_APPROVE = "document:approve"
    DOCUMENT_DELETE = "document:delete"
    DOCUMENT_ACL_MANAGE = "document:acl_manage"
    GLOSSARY_MANAGE = "glossary:manage"
    GROUP_MANAGE = "group:manage"
    USER_MANAGE = "user:manage"
    AUDIT_READ = "audit:read"
    TENANT_SETTINGS = "tenant:settings"


_END_USER = frozenset({Action.CHAT_ASK, Action.DOCUMENT_READ})
_EDITOR = _END_USER | {
    Action.DOCUMENT_UPLOAD,
    Action.DOCUMENT_EDIT,
    Action.DOCUMENT_APPROVE,
    Action.GLOSSARY_MANAGE,
}
_ADMIN = _EDITOR | {
    Action.DOCUMENT_DELETE,
    Action.DOCUMENT_ACL_MANAGE,
    Action.GROUP_MANAGE,
    Action.USER_MANAGE,
    Action.AUDIT_READ,
}
_OWNER = _ADMIN | {Action.TENANT_SETTINGS}

PERMISSIONS: dict[Role, frozenset[Action]] = {
    Role.END_USER: _END_USER,
    Role.KNOWLEDGE_EDITOR: frozenset(_EDITOR),
    Role.TENANT_ADMIN: frozenset(_ADMIN),
    Role.TENANT_OWNER: frozenset(_OWNER),
}


def can(role: Role, action: Action) -> bool:
    return action in PERMISSIONS[role]


def require(context: TenantContext, action: Action) -> None:
    if not can(context.role, action):
        raise AccessDenied("forbidden")
