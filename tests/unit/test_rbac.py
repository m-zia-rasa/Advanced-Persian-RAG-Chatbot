import uuid

import pytest

from rag.core.enums import Role
from rag.tenancy.errors import AccessDenied
from rag.tenancy.principal import TenantContext
from rag.tenancy.rbac import PERMISSIONS, Action, can, require

A = Action
# Written out by hand (not derived from the implementation) so a change must be deliberate.
EXPECTED: dict[Role, set[Action]] = {
    Role.END_USER: {A.CHAT_ASK, A.DOCUMENT_READ},
    Role.KNOWLEDGE_EDITOR: {
        A.CHAT_ASK,
        A.DOCUMENT_READ,
        A.DOCUMENT_UPLOAD,
        A.DOCUMENT_EDIT,
        A.DOCUMENT_APPROVE,
        A.GLOSSARY_MANAGE,
    },
    Role.TENANT_ADMIN: {
        A.CHAT_ASK,
        A.DOCUMENT_READ,
        A.DOCUMENT_UPLOAD,
        A.DOCUMENT_EDIT,
        A.DOCUMENT_APPROVE,
        A.GLOSSARY_MANAGE,
        A.DOCUMENT_DELETE,
        A.DOCUMENT_ACL_MANAGE,
        A.GROUP_MANAGE,
        A.USER_MANAGE,
        A.AUDIT_READ,
    },
    Role.TENANT_OWNER: set(Action),
}


@pytest.mark.parametrize("role", list(Role))
@pytest.mark.parametrize("action", list(Action))
def test_permission_matrix(role: Role, action: Action) -> None:
    assert can(role, action) is (action in EXPECTED[role])


def test_every_role_is_covered() -> None:
    assert set(PERMISSIONS) == set(Role) == set(EXPECTED)


def test_only_the_owner_can_change_tenant_settings() -> None:
    assert [r for r in Role if can(r, Action.TENANT_SETTINGS)] == [Role.TENANT_OWNER]


def test_require_raises_a_generic_access_denied() -> None:
    ctx = TenantContext(uuid.uuid4(), "shop", uuid.uuid4(), Role.END_USER)
    require(ctx, Action.CHAT_ASK)
    with pytest.raises(AccessDenied, match="^forbidden$"):
        require(ctx, Action.DOCUMENT_DELETE)
