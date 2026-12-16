"""Document visibility rules (step 1.5) evaluated by the database under row-level security."""

import pytest
import sqlalchemy as sa

from rag.core.enums import Role
from rag.db.models import Document
from rag.db.rls import tenant_session
from rag.tenancy.acl import document_visibility_filter
from rag.tenancy.principal import TenantContext

from .conftest import World


def visible_titles(world: World, tenant: str, user: str, role: Role) -> set[str]:
    ctx = TenantContext(world.tenant[tenant], world.slug[tenant], world.user[user], role)
    with tenant_session(world.runtime_factory(), ctx.tenant_id) as db:
        return set(db.scalars(sa.select(Document.title).where(document_visibility_filter(ctx))))


def test_end_user_without_group_sees_only_unrestricted_documents(world: World) -> None:
    assert visible_titles(world, "a", "bob", Role.END_USER) == {"سیاست ارسال"}


def test_group_member_sees_the_restricted_document_too(world: World) -> None:
    result = visible_titles(world, "a", "carol", Role.KNOWLEDGE_EDITOR)
    assert result == {"سیاست ارسال", "مالی"}


@pytest.mark.parametrize("role", [Role.TENANT_OWNER, Role.TENANT_ADMIN])
def test_owners_and_admins_see_every_live_document_of_their_tenant(
    world: World, role: Role
) -> None:
    assert visible_titles(world, "a", "alice", role) == {"سیاست ارسال", "مالی"}


def test_deleted_documents_are_never_visible(world: World) -> None:
    for user, role in (("alice", Role.TENANT_OWNER), ("bob", Role.END_USER)):
        assert "حذف‌شده" not in visible_titles(world, "a", user, role)


def test_the_filter_never_returns_another_tenants_documents(world: World) -> None:
    ctx = TenantContext(world.tenant["b"], "shop-b", world.user["dave"], Role.TENANT_ADMIN)
    # Even asking from tenant A's database scope with B's context finds nothing (RLS + filter).
    with tenant_session(world.runtime_factory(), world.tenant["a"]) as db:
        assert list(db.scalars(sa.select(Document.id).where(document_visibility_filter(ctx)))) == []
