"""Authentication and server-side tenant resolution (step 1.4), under the restricted auth role."""

import uuid

import pytest

from rag.core.enums import Role
from rag.db.rls import auth_session
from rag.tenancy.errors import AccessDenied, AuthenticationError, TenantSelectionRequired
from rag.tenancy.identity import authenticate, resolve_tenant_context
from rag.tenancy.principal import Principal
from rag.tenancy.tokens import Claims

from .conftest import World


def claims(subject: str) -> Claims:
    return Claims(subject=subject, issuer="test", expires_at=4_000_000_000)


def principal(world: World, name: str) -> Principal:
    return Principal(user_id=world.user[name], email=f"{name}@example.com")


# ---------- authenticate ----------
def test_dev_local_subject_is_the_user_id(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        result = authenticate(db, claims(str(world.user["bob"])), "dev_local")
    assert result.user_id == world.user["bob"]
    assert result.email == "bob@example.com"
    assert not result.is_platform_admin


def test_platform_admin_flag_is_reported(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        assert authenticate(db, claims(str(world.user["frank"])), "dev_local").is_platform_admin


def test_oidc_subject_is_matched_through_auth_subject(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        result = authenticate(db, claims("oidc|iris"), "oidc")
    assert result.user_id == world.user["iris"]


@pytest.mark.parametrize(
    ("provider", "subject"),
    [
        ("dev_local", str(uuid.uuid4())),  # unknown user
        ("dev_local", "not-a-uuid"),
        ("oidc", "oidc|nobody"),
        ("oidc", ""),
    ],
)
def test_unknown_subjects_are_rejected(world: World, provider: str, subject: str) -> None:
    with auth_session(world.runtime_factory()) as db, pytest.raises(AuthenticationError):
        authenticate(db, claims(subject), provider)  # type: ignore[arg-type]


def test_disabled_users_are_rejected_like_unknown_ones(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        with pytest.raises(AuthenticationError, match="^invalid token$"):
            authenticate(db, claims(str(world.user["gina"])), "dev_local")


def test_oidc_provider_does_not_accept_a_user_id_as_subject(world: World) -> None:
    with auth_session(world.runtime_factory()) as db, pytest.raises(AuthenticationError):
        authenticate(db, claims(str(world.user["bob"])), "oidc")


# ---------- resolve_tenant_context ----------
def test_single_membership_resolves_without_a_selector(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        ctx = resolve_tenant_context(db, principal(world, "dave"))
    assert (ctx.tenant_id, ctx.role, ctx.tenant_slug) == (
        world.tenant["b"],
        Role.TENANT_ADMIN,
        "shop-b",
    )


def test_several_memberships_require_a_selection(world: World) -> None:
    with auth_session(world.runtime_factory()) as db, pytest.raises(TenantSelectionRequired):
        resolve_tenant_context(db, principal(world, "erin"))


@pytest.mark.parametrize("by", ["slug", "id"])
def test_the_selector_chooses_among_the_users_own_tenants(world: World, by: str) -> None:
    selector = world.slug["b"] if by == "slug" else str(world.tenant["b"])
    with auth_session(world.runtime_factory()) as db:
        ctx = resolve_tenant_context(db, principal(world, "erin"), selector)
    assert ctx.tenant_id == world.tenant["b"]
    assert ctx.role == Role.END_USER


def test_roles_are_per_tenant(world: World) -> None:
    with auth_session(world.runtime_factory()) as db:
        assert resolve_tenant_context(db, principal(world, "alice")).role == Role.TENANT_OWNER
        assert resolve_tenant_context(db, principal(world, "carol")).role == Role.KNOWLEDGE_EDITOR


@pytest.mark.parametrize(
    ("user", "selector_key"),
    [
        ("bob", "b"),  # a tenant the user does not belong to
        ("dave", "a"),
        ("erin", "c"),  # tenant exists but erin is no member
        ("frank", "a"),  # platform admin has no implicit access
        ("frank", None),
        ("hank", "c"),  # member of a suspended tenant
        ("hank", None),
    ],
)
def test_access_is_denied_without_membership_or_for_inactive_tenants(
    world: World, user: str, selector_key: str | None
) -> None:
    selector = world.slug[selector_key] if selector_key else None
    with auth_session(world.runtime_factory()) as db:
        with pytest.raises(AccessDenied, match="^forbidden$"):
            resolve_tenant_context(db, principal(world, user), selector)


def test_unknown_and_foreign_tenants_are_indistinguishable(world: World) -> None:
    messages = []
    for selector in (world.slug["b"], "no-such-tenant", str(uuid.uuid4())):
        with auth_session(world.runtime_factory()) as db:
            with pytest.raises(AccessDenied) as exc:
                resolve_tenant_context(db, principal(world, "bob"), selector)
        messages.append(str(exc.value))
    assert len(set(messages)) == 1
